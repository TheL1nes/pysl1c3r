import json
import sys
from configparser import ConfigParser
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

__all__ = ["pack_catalog"]


def pack_catalog(engine: str, source: Path, destination: Path) -> None:
    profiles = source / "resources/profiles"
    extension = ".json" if engine == "orca" else ".ini"
    paths = sorted(
        path for path in profiles.iterdir() if path.suffix == extension
    )
    index: dict[str, dict[str, str]] = {}
    with ZipFile(destination, "w", compression=ZIP_DEFLATED) as archive:
        for path in paths:
            vendor = path.stem
            data = {}
            if engine == "orca":
                manifest = json.loads(path.read_text(encoding="utf-8-sig"))
                for kind in ("machine", "filament", "process"):
                    for entry in manifest.get(f"{kind}_list", []):
                        file = profiles / vendor / entry["sub_path"]
                        profile = json.loads(
                            file.read_text(encoding="utf-8-sig")
                        )
                        name = entry["name"]
                        data[f"{kind}:{name}"] = profile
                        if profile["instantiation"] == "true":
                            index.setdefault(kind, {})[name] = vendor
            else:
                config = ConfigParser(
                    interpolation=None, strict=False, delimiters=("=",)
                )
                config.optionxform = lambda optionstr: optionstr
                config.read(path, encoding="utf-8-sig")
                for section in config.sections():
                    kind, _, name = section.partition(":")
                    if kind not in (
                        "printer",
                        "print",
                        "filament",
                        "sla_print",
                        "sla_material",
                    ):
                        continue
                    data[section] = dict(config[section])
                    if not name.startswith("*"):
                        if kind == "printer" and "SLA" in vendor:
                            kind = "sla_printer"
                        index.setdefault(kind, {})[name] = vendor
            archive.writestr(
                ZipInfo(vendor),
                json.dumps(data, ensure_ascii=False),
                ZIP_DEFLATED,
            )
        archive.writestr(
            ZipInfo("index"),
            json.dumps(index, ensure_ascii=False),
            ZIP_DEFLATED,
        )


if __name__ == "__main__":
    backend, root = sys.argv[1:]
    pack_catalog(
        backend, Path(root), Path(f"src/pysl1c3r/resources/{backend}.zip")
    )
