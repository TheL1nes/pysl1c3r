import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

__all__ = ["copy_notices", "main", "packages_for_library"]


def packages_for_library(library: Path) -> list[str]:
    with library.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").digest()
    result = subprocess.run(
        ["dpkg-query", "-S", f"*/{library.name}"],
        capture_output=True,
        text=True,
        check=False,
    )
    matches: set[str] = set()
    for line in result.stdout.splitlines():
        if ": " not in line:
            continue
        package, filename = line.rsplit(": ", 1)
        candidate = Path(filename)
        if not candidate.is_file():
            continue
        with candidate.open("rb") as source:
            if hashlib.file_digest(source, "sha256").digest() == digest:
                matches.update(
                    item.strip().split(":", 1)[0] for item in package.split(",")
                )
    if not matches:
        raise ValueError(f"No installed package found for {library.name}")
    return sorted(matches)


def copy_notices(libraries: Path, output: Path) -> None:
    packages = {
        library.name: packages_for_library(library)
        for library in sorted(libraries.iterdir() if libraries.exists() else [])
        if library.is_file() and not library.is_symlink()
    }
    output.mkdir(parents=True, exist_ok=True)
    for package in sorted(
        {item for items in packages.values() for item in items}
    ):
        copyright_file = Path("/usr/share/doc") / package / "copyright"
        if not copyright_file.is_file():
            raise ValueError(f"No copyright file found for {package}")
        destination = output / package
        destination.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(copyright_file, destination / "copyright")
    if packages:
        shutil.copytree(
            "/usr/share/common-licenses",
            output / "common-licenses",
            dirs_exist_ok=True,
        )
    (output / "libraries.json").write_text(
        json.dumps(packages, indent=2, sort_keys=True) + "\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("libraries", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    copy_notices(args.libraries, args.output)


if __name__ == "__main__":
    main()
