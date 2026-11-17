import argparse
import re
import shutil
from pathlib import Path
from typing import Literal
from xml.etree import ElementTree

from pydantic import BaseModel, Field

__all__ = ["copy_licenses"]


class Package(BaseModel):
    kind: Literal["package", "project"] = Field(alias="type")
    path: str | None = None


class Assets(BaseModel):
    libraries: dict[str, Package]
    package_folders: dict[str, dict[str, str]] = Field(alias="packageFolders")


def copy_package_notices(directory: Path, destination: Path) -> list[str]:
    copied: list[str] = []
    for source in sorted(directory.iterdir()):
        name = source.name.casefold().replace("-", "").replace("_", "")
        if source.is_file() and name.startswith(
            ("license", "licence", "copying", "notice", "thirdpartynotice")
        ):
            if not source.resolve().is_relative_to(directory.resolve()):
                raise ValueError(f"Unsafe NuGet notice: {source}")
            destination.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination / source.name)
            copied.append(f"{destination.name}/{source.name}")
    return copied


def copy_fallback_notices(
    name: str, version: str, destination: Path
) -> list[str]:
    fallback = (
        Path(__file__).resolve().parents[2]
        / "src/native/uvtools/notices"
        / f"{name}-{version}"
    )
    if not fallback.is_dir():
        return []
    notices = copy_package_notices(fallback, destination)
    shutil.copyfile(fallback / "PROVENANCE.md", destination / "PROVENANCE.md")
    return notices


def copy_package_license(
    identity: str, package: Package, folders: list[Path], output: Path
) -> str:
    name, version = identity.rsplit("/", 1)
    if not all(
        re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.+_-]*", value)
        for value in (name, version)
    ):
        raise ValueError(f"Invalid NuGet package identifier: {identity}")
    if package.path is None:
        raise ValueError(f"Missing NuGet package path: {identity}")
    package_path = Path(package.path)
    if package_path.is_absolute() or ".." in package_path.parts:
        raise ValueError(f"Unsafe NuGet package path: {identity}")
    folders = [root / package_path for root in folders]
    directory = next((folder for folder in folders if folder.is_dir()), None)
    if directory is None:
        raise FileNotFoundError(f"Missing NuGet package: {identity}")
    nuspec = next(directory.glob("*.nuspec"), None)
    if nuspec is None:
        raise FileNotFoundError(f"Missing NuGet metadata: {identity}")
    metadata = ElementTree.parse(nuspec).getroot().find("{*}metadata")
    if metadata is None:
        raise ValueError(f"Invalid NuGet metadata: {identity}")
    destination = output / f"{name}-{version}"
    notices = copy_package_notices(directory, destination)
    license_element = metadata.find("{*}license")
    license_url = metadata.findtext("{*}licenseUrl", default="").strip()
    declared = "no license expression or file declared"
    if license_element is not None and license_element.text:
        declared = license_element.text.strip()
        if license_element.get("type") == "file":
            source = (directory / declared).resolve()
            if (
                not source.is_relative_to(directory.resolve())
                or not source.is_file()
            ):
                raise ValueError(f"Missing or unsafe license file: {identity}")
            relative_license = source.relative_to(directory.resolve())
            target = destination / relative_license
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            filename = f"{destination.name}/{relative_license.as_posix()}"
            notices = [notice for notice in notices if notice != filename]
            declared = f"file: {filename}"
        else:
            declared = f"expression: {declared}"
    else:
        notices.extend(copy_fallback_notices(name, version, destination))
    return (
        f"- {identity}: {declared}"
        + (f"; {license_url}" if license_url else "")
        + (f"; files: {', '.join(notices)}" if notices else "")
    )


def copy_licenses(assets_file: Path, output: Path) -> None:
    assets = Assets.model_validate_json(assets_file.read_bytes())
    output.mkdir(parents=True, exist_ok=True)
    lines = [
        "# UVTools NuGet dependencies",
        "",
        "Package metadata from the build's NuGet restore; this list includes build-only and other-platform packages.",
        "License expressions and links are package declarations, not a completed license audit.",
        "",
    ]
    folders = [Path(root) for root in assets.package_folders]
    for identity, package in sorted(assets.libraries.items()):
        if package.kind == "package":
            lines.append(
                copy_package_license(identity, package, folders, output)
            )
    (output / "NUGet-NOTICES.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("assets", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    copy_licenses(args.assets, args.output)
