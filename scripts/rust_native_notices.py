import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import TypedDict

__all__ = ["copy_notices", "main"]


class CargoPackage(TypedDict):
    name: str
    version: str
    source: str | None
    manifest_path: str
    license: str | None
    license_file: str | None
    repository: str | None
    authors: list[str]


class CargoMetadata(TypedDict):
    packages: list[CargoPackage]


class NoticeEntry(TypedDict):
    name: str
    version: str
    license: str | None
    repository: str | None
    authors: list[str]
    files: list[str]
    source: str


def copy_notices(metadata: CargoMetadata, fallback: Path, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    entries: list[NoticeEntry] = []
    seen_packages: set[tuple[str, str]] = set()
    for package in sorted(
        metadata["packages"], key=lambda item: (item["name"], item["version"])
    ):
        if package["source"] is None:
            continue
        name = package["name"]
        version = package["version"]
        if (name, version) in seen_packages:
            raise ValueError(
                f"Duplicate crate name and version: {name} {version}"
            )
        seen_packages.add((name, version))
        package_dir = Path(package["manifest_path"]).parent
        files = {
            path
            for pattern in ("LICENSE*", "LICENCE*", "COPYING*", "NOTICE*")
            for path in package_dir.glob(pattern)
            if path.is_file()
        }
        if package["license_file"]:
            path = package_dir / package["license_file"]
            if not path.is_file():
                raise ValueError(
                    f"Missing declared license file for {name} {version}"
                )
            files.add(path)
        source = "crate"
        if (
            not files
            and package["source"]
            == "registry+https://github.com/rust-lang/crates.io-index"
        ):
            source = "pinned upstream"
            files = {
                path
                for path in (fallback / f"{name}-{version}").glob("*")
                if path.is_file()
            }
        if not files:
            raise ValueError(f"Missing license files for {name} {version}")
        target = output / f"{name}-{version}"
        target.mkdir(parents=True, exist_ok=True)
        seen: set[str] = set()
        for path in sorted(files):
            if path.name in seen:
                raise ValueError(
                    f"Duplicate license file for {name} {version}: {path.name}"
                )
            seen.add(path.name)
            shutil.copyfile(path, target / path.name)
        shutil.copyfile(package_dir / "Cargo.toml", target / "Cargo.toml")
        entries.append(
            NoticeEntry(
                name=name,
                version=version,
                license=package["license"],
                repository=package["repository"],
                authors=package["authors"],
                files=sorted(path.name for path in files),
                source=source,
            )
        )
    (output / "crates.json").write_text(
        json.dumps(entries, indent=2, ensure_ascii=False) + "\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("cargo")
    parser.add_argument("rustc")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("fallback", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    target = os.environ.get("CARGO_BUILD_TARGET")
    if not target:
        version = subprocess.check_output([args.rustc, "-vV"], text=True)
        target = next(
            line.removeprefix("host: ")
            for line in version.splitlines()
            if line.startswith("host: ")
        )
    metadata: CargoMetadata = json.loads(
        subprocess.check_output(
            [
                args.cargo,
                "metadata",
                "--format-version",
                "1",
                "--locked",
                "--offline",
                "--filter-platform",
                target,
                "--manifest-path",
                str(args.manifest),
            ],
            text=True,
        )
    )
    copy_notices(metadata, args.fallback, args.output)


if __name__ == "__main__":
    main()
