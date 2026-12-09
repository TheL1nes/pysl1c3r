import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal, TypeAliasType, get_args

from pydantic import BaseModel, ConfigDict, TypeAdapter

from pysl1c3r.core.types.orca_slicer.bbl import (
    OrcaSlcierBBLFilamentProfileType,
    OrcaSlicerBBLPrinterProfileType,
    OrcaSlicerBBLProcessProfileType,
)
from pysl1c3r.core.types.orca_slicer.elegoo import (
    OrcaSlicerElegooFilamentProfileType,
    OrcaSlicerElegooPrinterProfileType,
    OrcaSlicerElegooProcessProfileType,
)
from pysl1c3r.core.types.orca_slicer.prusa import (
    OrcaSlicerPrusaFilemantProfileType,
    OrcaSlicerPrusaPrinterProfileType,
    OrcaSlicerPrusaProcessProfileType,
)
from pysl1c3r.core.utils.orca_slicer import generate_inherits_system_file

__all__: list[str] = []

type Kind = Literal["machine", "filament", "process"]
type Vendor = Literal["BBL", "Elegoo", "Prusa"]
type ProfileData = dict[str, str | list[str]]

ROOT = Path(__file__).resolve().parents[2]
SYSTEM = ROOT / "src/pysl1c3r/resources/orca_slicer_datadir/system"
PROFILES: dict[Vendor, dict[Kind, TypeAliasType]] = {
    "BBL": {
        "machine": OrcaSlicerBBLPrinterProfileType,
        "filament": OrcaSlcierBBLFilamentProfileType,
        "process": OrcaSlicerBBLProcessProfileType,
    },
    "Elegoo": {
        "machine": OrcaSlicerElegooPrinterProfileType,
        "filament": OrcaSlicerElegooFilamentProfileType,
        "process": OrcaSlicerElegooProcessProfileType,
    },
    "Prusa": {
        "machine": OrcaSlicerPrusaPrinterProfileType,
        "filament": OrcaSlicerPrusaFilemantProfileType,
        "process": OrcaSlicerPrusaProcessProfileType,
    },
}
METADATA = {
    "name",
    "type",
    "instantiation",
    "setting_id",
    "filament_id",
    "inherits",
}
PROFILE = TypeAdapter(ProfileData)
NAMES = TypeAdapter(tuple[str, ...])


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    sub_path: str


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    url: str | None = None
    version: str
    force_update: str
    description: str
    machine_model_list: list[Entry]
    process_list: list[Entry]
    filament_list: list[Entry]
    machine_list: list[Entry]


def write_json(path: Path, data: ProfileData | Manifest) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, Manifest):
        content = data.model_dump_json(indent=4, exclude_none=True)
    else:
        content = json.dumps(data, indent=4, ensure_ascii=False)
    path.write_text(content + "\n")


def entries(manifest: Manifest, kind: Kind) -> list[Entry]:
    if kind == "machine":
        return manifest.machine_list
    if kind == "filament":
        return manifest.filament_list
    return manifest.process_list


def verify_source(source: Path, resolver: Path) -> None:
    expected_revision = (
        (ROOT / "src/native/core/orca-revision.txt").read_text().strip()
    )
    revision = subprocess.check_output(
        ["git", "-C", str(source), "rev-parse", "HEAD"], text=True
    ).strip()
    if revision != expected_revision:
        raise ValueError(
            f"Expected Orca revision {expected_revision}, got {revision}"
        )
    resolver_revision = subprocess.check_output(
        [str(resolver), "--version"], text=True
    ).strip()
    if resolver_revision != expected_revision:
        raise ValueError(
            f"Resolver revision does not match: {resolver_revision}"
        )
    subprocess.run(
        [
            "git",
            "-C",
            str(source),
            "diff",
            "--exit-code",
            "HEAD",
            "--",
            "resources/profiles",
        ],
        check=True,
    )


def update_kind(
    vendor: Vendor,
    kind: Kind,
    local: Manifest,
    original: Manifest,
    upstream: Path,
    stage: Path,
    process: subprocess.Popen[str],
) -> None:
    if process.stdin is None or process.stdout is None:
        raise RuntimeError("Could not open profile resolver streams")
    local_entries = entries(local, kind)
    local_paths = {entry.name: entry.sub_path for entry in local_entries}
    upstream_paths = {
        entry.name: Path(entry.sub_path) for entry in entries(original, kind)
    }
    supported = NAMES.validate_python(
        get_args(PROFILES[vendor][kind].__value__)
    )
    missing = set(supported) - local_paths.keys()
    if missing:
        raise ValueError(f"Missing {vendor} {kind} profiles: {sorted(missing)}")
    names = [name for name in supported if name in upstream_paths]
    if not names:
        raise ValueError(f"No matching {vendor} {kind} profiles")
    base_name = f"Orca 2.5 {vendor} {kind} base"
    base_values: ProfileData | None = None
    for name in names:
        source_path = upstream / vendor / upstream_paths[name]
        process.stdin.write(
            json.dumps({"kind": kind, "path": str(source_path)}) + "\n"
        )
        process.stdin.flush()
        line = process.stdout.readline()
        if not line:
            raise RuntimeError(f"Could not resolve {source_path}")
        resolved = PROFILE.validate_json(line)
        source_data = PROFILE.validate_python(
            generate_inherits_system_file(
                upstream / vendor, upstream_paths[name], upstream_paths
            )
        )
        values = {
            key: value for key, value in resolved.items() if key not in METADATA
        }
        if base_values is None:
            base_values = values
            write_json(
                stage / vendor / kind / f"{base_name}.json",
                {
                    "name": base_name,
                    "type": kind,
                    "instantiation": "false",
                    **values,
                },
            )
        if values.keys() != base_values.keys():
            raise ValueError(f"Unexpected fields in {source_path}")
        profile = {
            key: value
            for key, value in source_data.items()
            if key in METADATA and key != "inherits"
        }
        profile.update(
            {
                key: value
                for key, value in values.items()
                if value != base_values[key]
            }
        )
        profile["inherits"] = base_name
        write_json(stage / vendor / local_paths[name], profile)
    if base_name not in local_paths:
        local_entries.append(
            Entry(name=base_name, sub_path=f"{kind}/{base_name}.json")
        )


def update_profiles(source: Path, resolver: Path, system: Path) -> None:
    verify_source(source, resolver)
    upstream = source / "resources/profiles"
    with TemporaryDirectory(prefix="orca-profiles-") as temporary:
        stage = Path(temporary)
        with subprocess.Popen(
            [str(resolver)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
        ) as process:
            if process.stdin is None or process.stdout is None:
                raise RuntimeError("Could not open profile resolver streams")
            try:
                for vendor, kinds in PROFILES.items():
                    local = Manifest.model_validate_json(
                        (system / f"{vendor}.json").read_text()
                    )
                    original = Manifest.model_validate_json(
                        (upstream / f"{vendor}.json").read_text()
                    )
                    for kind in kinds:
                        update_kind(
                            vendor,
                            kind,
                            local,
                            original,
                            upstream,
                            stage,
                            process,
                        )
                    write_json(stage / f"{vendor}.json", local)
            finally:
                process.stdin.close()
            if process.wait() != 0:
                raise RuntimeError("Profile resolver failed")
        for path in stage.rglob("*.json"):
            destination = system / path.relative_to(stage)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: update_profile_data.py ORCA_SOURCE RESOLVER")
    update_profiles(Path(sys.argv[1]), Path(sys.argv[2]), SYSTEM)
