import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

__all__ = ["copy_notices", "main"]


def copy_notices(libraries: Path, output: Path) -> None:
    result = subprocess.run(
        [
            "uvx",
            "--from",
            "delocate>=0.13,<1",
            "delocate-listdeps",
            str(libraries),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    dependencies = [Path(line) for line in result.stdout.splitlines() if line]
    cellar = (
        Path(subprocess.check_output(["brew", "--prefix"], text=True).strip())
        / "Cellar"
    )
    packages: dict[str, str] = {}
    library_paths: dict[str, Path] = {}
    for library in dependencies:
        resolved = library.resolve(strict=True)
        if (
            library.name in library_paths
            and library_paths[library.name] != resolved
        ):
            raise ValueError(f"Conflicting libraries: {library.name}")
        library_paths[library.name] = resolved
        try:
            relative = resolved.relative_to(cellar.resolve(strict=True))
        except ValueError as error:
            external_notices = os.environ.get("SLICER_ENGINE_MACOS_NOTICES")
            if not external_notices:
                raise ValueError(
                    f"Not a Homebrew library: {resolved}"
                ) from error
            directory = Path(external_notices) / library.name
            notices = sorted(
                path
                for pattern in ("LICENSE*", "LICENCE*", "COPYING*", "NOTICE*")
                for path in directory.glob(pattern)
                if path.is_file()
            )
            if not notices:
                raise ValueError(
                    f"No license files found for {resolved}"
                ) from error
            for notice in notices:
                destination = output / "external" / library.name / notice.name
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(notice, destination)
            packages[library.name] = f"external/{library.name}"
            continue
        if len(relative.parts) < 3:
            raise ValueError(f"Invalid Homebrew library path: {resolved}")
        formula, version = relative.parts[:2]
        package = cellar / formula / version
        candidates = [package, package / "share" / "doc" / formula]
        notices = sorted(
            {
                path
                for directory in candidates
                for pattern in ("LICENSE*", "LICENCE*", "COPYING*", "NOTICE*")
                for path in directory.glob(pattern)
                if path.is_file()
            }
        )
        if not notices:
            raise ValueError(f"No license files found for {formula} {version}")
        for notice in notices:
            destination = (
                output / formula / version / notice.relative_to(package)
            )
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(notice, destination)
        package_id = f"{formula}/{version}"
        packages[library.name] = package_id
    output.mkdir(parents=True, exist_ok=True)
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
