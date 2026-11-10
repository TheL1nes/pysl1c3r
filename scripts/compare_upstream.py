import argparse
import configparser
import hashlib
import re
import shlex
import struct
import subprocess
import sys
from pathlib import Path
from typing import Literal
from zipfile import ZipFile

from pydantic import BaseModel, Field

from slicer_engine import OrcaSlicer, PrusaSlicer, PrusaSlicerSLA
from slicer_engine.engines.orca_slicer.slice_files import (
    generate_orca_slicer_slice_files,
)
from slicer_engine.engines.prusa_slicer.fdm.slicer import PSFDMSlicer
from slicer_engine.engines.prusa_slicer.sla.slicer import PSSLASlicer
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
)
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
    SupportOptions,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions

__all__ = ["Comparison", "ReferenceEstimate", "main"]

Engine = Literal["prusa-fdm", "prusa-sla", "orca"]


class ReferenceEstimate(BaseModel):
    material_g: float = Field(ge=0)
    material_ml: float = Field(ge=0)
    time_s: float = Field(ge=0)


class OrcaBed(BaseModel):
    printable_area: list[str]


class Comparison(BaseModel):
    engine: Engine
    supports: bool
    model: Path
    model_sha256: str
    executable: Path
    executable_sha256: str
    profile_sha256: list[str]
    scene: Path
    scene_sha256: str
    command: list[str]
    native: PrintEstimate
    reference: ReferenceEstimate
    mass_delta_g: float
    volume_delta_ml: float
    time_delta_s: float
    mass_tolerance_g: float
    volume_tolerance_ml: float
    time_tolerance_s: float
    passed: bool


def ini(text: str) -> configparser.SectionProxy:
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = lambda optionstr: optionstr
    parser.read_string("[profile]\n" + text)
    return parser["profile"]


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def bed_center(points: list[str]) -> tuple[float, float]:
    coordinates = [tuple(map(float, point.split("x"))) for point in points]
    return (
        (
            min(point[0] for point in coordinates)
            + max(point[0] for point in coordinates)
        )
        / 2,
        (
            min(point[1] for point in coordinates)
            + max(point[1] for point in coordinates)
        )
        / 2,
    )


def center_stl(model: Path, output: Path, shift: tuple[float, float]) -> None:
    data = bytearray(model.read_bytes())
    if (
        len(data) >= 84
        and len(data) == 84 + 50 * struct.unpack_from("<I", data, 80)[0]
    ):
        for offset in range(84, len(data), 50):
            for vertex in range(3):
                position = offset + 12 + vertex * 12
                x, y = struct.unpack_from("<ff", data, position)
                struct.pack_into(
                    "<ff", data, position, x + shift[0], y + shift[1]
                )
        output.write_bytes(data)
    else:
        lines = []
        for line in data.decode("ascii").splitlines():
            words = line.split()
            if words and words[0] == "vertex":
                words[1] = str(float(words[1]) + shift[0])
                words[2] = str(float(words[2]) + shift[1])
                line = " ".join(words)
            lines.append(line)
        output.write_text("\n".join(lines) + "\n")


def read_reference(path: Path, engine: Engine) -> ReferenceEstimate:
    if engine == "prusa-sla":
        with ZipFile(path) as archive:
            statistics = ini(archive.read("config.ini").decode())
            settings = ini(archive.read("prusaslicer.ini").decode())
        volume = float(statistics["usedMaterial"])
        return ReferenceEstimate(
            material_g=volume * float(settings["material_density"]),
            material_ml=volume,
            time_s=float(statistics["printTime"]),
        )
    text = path.read_text()
    mass = re.findall(r"^; filament used \[g\] = (.+)$", text, re.MULTILINE)
    volume = re.findall(r"^; filament used \[cm3\] = (.+)$", text, re.MULTILINE)
    times = re.findall(
        r"(?:estimated printing time \(normal mode\) = |total estimated time: )([^\n;]+)",
        text,
    )
    if not mass or not volume or not times:
        raise ValueError(f"Missing reference statistics in {path}")
    return ReferenceEstimate(
        material_g=sum(float(value) for value in mass[-1].split(",")),
        material_ml=sum(float(value) for value in volume[-1].split(",")),
        time_s=sum(
            float(value) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[unit]
            for value, unit in re.findall(r"([\d.]+)([dhms])", times[-1])
        ),
    )


def compare(
    engine: Engine,
    executable: Path,
    prefix: list[str],
    model: Path,
    directory: Path,
    supports: bool,
    timeout: float,
) -> Comparison:
    directory.mkdir(parents=True, exist_ok=True)
    command = [*prefix, str(executable)]
    profile_hashes: list[str] = []
    scene = model
    if engine == "orca":
        orca = OrcaSlicer(
            slicer_settings=OrcaSlicerBBLSlicerSettings(threads=2)
        )
        orca_settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(
                support=SupportOptions(
                    enable_support=supports, support_type="normal(auto)"
                )
            )
        )
        with generate_orca_slicer_slice_files(
            orca.slicer.resolve_settings(orca_settings)
        ) as paths:
            profiles = []
            for index, source in enumerate(paths):
                if source is None:
                    raise ValueError(
                        "Comparison requires complete Orca profiles"
                    )
                path = directory / f"profile-{index}.json"
                path.write_bytes(source.read_bytes())
                profiles.append(path)
                profile_hashes.append(digest(path))
        bed = OrcaBed.model_validate_json(profiles[0].read_text())
        center = bed_center(bed.printable_area)
        geometry = orca.info(model)[0]
        scene = directory / "scene.stl"
        center_stl(
            model,
            scene,
            (
                center[0] - (geometry.min_x + geometry.max_x) / 2,
                center[1] - (geometry.min_y + geometry.max_y) / 2,
            ),
        )
        native = orca.estimate(scene, settings=orca_settings)
        command.extend(
            [
                "--load-settings",
                ";".join(map(str, profiles[:2])),
                "--load-filaments",
                ";".join(map(str, profiles[2:])),
                "--slice",
                "0",
                "--outputdir",
                str(directory),
                "--arrange=0",
                "--orient=0",
                "--allow-rotations=0",
            ]
        )
        output = directory / "plate_1.gcode"
    else:
        if engine == "prusa-fdm":
            prusa = PrusaSlicer(slicer_settings=PSFDMSlicerSettings(threads=2))
            assert isinstance(prusa.slicer, PSFDMSlicer)
            fdm_settings = PSFDMSliceSettings(
                output=directory,
                options=PrintOptions(
                    binary_gcode=False,
                    support_material=supports,
                    support_material_auto=supports,
                ),
            )
            native = prusa.estimate(model, settings=fdm_settings)
            profiles, _ = prusa.slicer.configuration(fdm_settings)
            command.extend(
                [
                    "--export-gcode",
                    "--no-binary-gcode",
                    f"--support-material={int(supports)}",
                    f"--support-material-auto={int(supports)}",
                ]
            )
            output = directory / "reference.gcode"
        else:
            sla = PrusaSlicerSLA(slicer_settings=PSSLASlicerSettings(threads=2))
            sla_settings = PSSLASliceSettings(
                output=directory,
                options=PrintOptions(
                    sla_archive_format="SL1",
                    display_pixels_x=256,
                    display_pixels_y=256,
                    supports_enable=supports,
                    pad_enable=supports,
                ),
            )
            native = sla.estimate(model, settings=sla_settings)
            assert isinstance(sla.slicer, PSSLASlicer)
            profiles, _ = sla.slicer.configuration(sla_settings)
            command.extend(
                [
                    "--export-sla",
                    "--sla-archive-format",
                    "SL1",
                    "--display-pixels-x",
                    "256",
                    "--display-pixels-y",
                    "256",
                    f"--supports-enable={int(supports)}",
                    f"--pad-enable={int(supports)}",
                ]
            )
            output = directory / "reference.sl1"
        profile_hashes = [digest(path) for path in profiles]
        # Upstream normalizes each --load separately and dereferences nozzle_diameter
        # in partial print profiles. Merge the same profiles before its single load.
        combined: dict[str, str] = {}
        for path in profiles:
            combined.update(ini(path.read_text()))
        profile = directory / "combined.ini"
        profile.write_text(
            "\n".join(f"{key} = {value}" for key, value in combined.items())
            + "\n"
        )
        center = bed_center(combined["bed_shape"].split(","))
        command.extend(
            [
                "--dont-arrange",
                "--center",
                ",".join(map(str, center)),
                "--load",
                str(profile),
                "--threads",
                "2",
                "--output",
                str(output),
            ]
        )
    command.append(str(scene))
    output.unlink(missing_ok=True)
    completed = subprocess.run(
        command, capture_output=True, text=True, timeout=timeout, check=False
    )
    (directory / "reference.log").write_text(
        completed.stdout + completed.stderr
    )
    completed.check_returncode()
    reference = read_reference(output, engine)
    if native.material_ml is None:
        raise ValueError("The bundled estimator must provide volume")
    mass_tolerance = 0.0051 if engine != "prusa-sla" else 0.00001
    volume_tolerance = 0.0051 if engine != "prusa-sla" else 0.00001
    time_tolerance = 1.01 if engine != "prusa-sla" else 0.00001
    mass_delta = native.material_g - reference.material_g
    volume_delta = native.material_ml - reference.material_ml
    time_delta = native.estimated_print_time.total_seconds() - reference.time_s
    result = Comparison(
        engine=engine,
        supports=supports,
        model=model,
        model_sha256=digest(model),
        executable=executable,
        executable_sha256=digest(executable),
        profile_sha256=profile_hashes,
        scene=scene,
        scene_sha256=digest(scene),
        command=command,
        native=native,
        reference=reference,
        mass_delta_g=mass_delta,
        volume_delta_ml=volume_delta,
        time_delta_s=time_delta,
        mass_tolerance_g=mass_tolerance,
        volume_tolerance_ml=volume_tolerance,
        time_tolerance_s=time_tolerance,
        passed=abs(mass_delta) <= mass_tolerance
        and abs(volume_delta) <= volume_tolerance
        and abs(time_delta) <= time_tolerance,
    )
    (directory / "comparison.json").write_text(
        result.model_dump_json(indent=2) + "\n"
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare STL estimates with full reference exports using default profiles."
    )
    parser.add_argument(
        "models", type=Path, nargs="+", help="Existing STL files"
    )
    parser.add_argument(
        "--engine", choices=("prusa-fdm", "prusa-sla", "orca"), required=True
    )
    parser.add_argument("--executable", type=Path, required=True)
    parser.add_argument("--command-prefix", default="")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--supports", action="store_true")
    parser.add_argument("--timeout", type=float, default=300)
    args = parser.parse_args()
    if any(model.suffix.lower() != ".stl" for model in args.models):
        parser.error("The comparison scene preparation supports STL files")
    failures = 0
    for index, model in enumerate(args.models):
        result = compare(
            args.engine,
            args.executable.resolve(strict=True),
            shlex.split(args.command_prefix),
            model.resolve(strict=True),
            args.output.resolve() / str(index),
            args.supports,
            args.timeout,
        )
        sys.stdout.write(result.model_dump_json() + "\n")
        sys.stdout.flush()
        failures += not result.passed
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
