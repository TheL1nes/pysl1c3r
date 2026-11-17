import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import sysconfig
import tarfile
import tempfile
import tomllib
import urllib.error
import urllib.request
from importlib.machinery import EXTENSION_SUFFIXES
from pathlib import Path, PurePosixPath
from typing import Literal
from zipfile import ZipFile

__all__ = [
    "BACKENDS",
    "Backend",
    "main",
    "native_revision",
    "pack_native",
    "validate_uvtools_directory",
]

ROOT = Path(__file__).resolve().parents[1]
type Backend = Literal["prusa", "orca", "dragonfruit", "uvtools"]
BACKENDS: tuple[Backend, ...] = ("prusa", "orca", "dragonfruit", "uvtools")
BINDINGS: dict[Backend, str] = {
    "prusa": "prusa_slicer/prusa",
    "orca": "orca_slicer/orca",
    "dragonfruit": "dragonfruit/bindings",
    "uvtools": "uvtools/uvtools_probe",
}
LICENSES: dict[Backend, str] = {
    "prusa": "pysl1c3r/licenses/prusa-LICENSE",
    "orca": "pysl1c3r/licenses/orca-LICENSE",
    "dragonfruit": "pysl1c3r/licenses/dragonfruit/LICENSE",
    "uvtools": "pysl1c3r/engines/uvtools/licenses/UVtools-LICENSE",
}
INPUTS: dict[Backend, tuple[str, ...]] = {
    "prusa": (
        "src/native/api.hpp",
        "src/native/bindings.cpp",
        "src/native/fdm",
        "src/native/sla",
        "src/native/core",
        "src/native/licenses/prusa",
        "scripts/linux_native_notices.py",
        "scripts/macos_native_notices.py",
        "scripts/check_macos_shared_links.sh",
        "scripts/check_native_source.py",
        ":(exclude)src/native/core/orca*",
        ":(exclude)src/native/core/nanosvg.cpp",
    ),
    "orca": (
        "src/native/api.hpp",
        "src/native/bindings.cpp",
        "src/native/fdm",
        "src/native/core",
        "src/native/deps",
        "src/native/licenses/orca",
        "scripts/linux_native_notices.py",
        "scripts/macos_native_notices.py",
        "scripts/check_macos_shared_links.sh",
        "scripts/check_native_source.py",
        ":(exclude)src/native/core/prusa*.patch",
    ),
    "dragonfruit": (
        "LICENSE",
        "src/native/dragonfruit",
        "scripts/rust_native_notices.py",
        "rust-toolchain.toml",
        "scripts/linux_native_notices.py",
        "scripts/macos_native_notices.py",
    ),
    "uvtools": (
        "src/native/uvtools",
        ":(exclude)src/native/uvtools/prototype/aot_bindings.cpp",
        "scripts/uvtools/build_bundle.sh",
        "scripts/uvtools/build_prototype.sh",
        "scripts/uvtools/dotnet-version.txt",
        "scripts/uvtools/source-revision.txt",
        "scripts/uvtools/build_native.sh",
        "scripts/uvtools/copy_licenses.py",
    ),
}


def native_revision(root: Path, backend: Backend) -> str:
    files = (
        subprocess.check_output(
            [
                "git",
                "-c",
                f"safe.directory={root}",
                "ls-files",
                "--cached",
                "--others",
                "--exclude-standard",
                "-z",
                "--",
                "CMakeLists.txt",
                "scripts/build_wheel.sh",
                "scripts/install_build_dependencies.sh",
                "scripts/native_artifacts.py",
                "src/native/core/install_dependencies.cmake.in",
                *INPUTS[backend],
            ],
            cwd=root,
        )
        .decode()
        .split("\0")
    )
    digest = hashlib.sha256()
    for name in sorted(set(files) - {""}):
        if not (root / name).is_file():
            continue
        digest.update(name.encode() + b"\0")
        digest.update(hashlib.sha256((root / name).read_bytes()).digest())
    metadata = tomllib.loads((root / "pyproject.toml").read_text())
    digest.update(json.dumps(metadata["build-system"], sort_keys=True).encode())
    target = sysconfig.get_platform().replace("-", "_")
    if sys.platform == "darwin":
        deployment = os.environ.get("MACOSX_DEPLOYMENT_TARGET") or (
            platform.mac_ver()[0].split(".")[0] + ".0"
        )
        parts = deployment.split(".")
        if not 1 <= len(parts) <= 3 or not all(
            part.isascii() and part.isdigit() for part in parts
        ):
            raise ValueError(f"Invalid macOS deployment target: {deployment}")
        normalized = [str(int(part)) for part in parts]
        if len(normalized) == 1:
            normalized.append("0")
        while len(normalized) > 2 and normalized[-1] == "0":
            normalized.pop()
        target += "_" + platform.mac_ver()[0].split(".")[0]
        target += "_target_" + "_".join(normalized)
    return f"cp{sys.version_info.major}{sys.version_info.minor}-{target}-{digest.hexdigest()}"


def is_native_file(name: str, backend: Backend) -> bool:
    if ".." in PurePosixPath(name).parts:
        return False
    if backend == "uvtools":
        path = PurePosixPath(name)
        prefix = PurePosixPath("pysl1c3r/engines/uvtools")
        if not path.is_relative_to(prefix):
            return False
        relative = path.relative_to(prefix)
        if len(relative.parts) == 1:
            return path.suffix in {".dll", ".so", ".dylib", ".json"} or (
                path.name.startswith(
                    ("libicudata.so.", "libicuuc.so.", "libicui18n.so.")
                )
            )
        return relative.parts[0] in {
            "dotnet",
            "runtimes",
            "licenses",
            ".dylibs",
        }
    folder = BINDINGS[backend].split("/")[0]
    license_file = (
        name == f"pysl1c3r/licenses/{backend}-LICENSE"
        or name.startswith(f"pysl1c3r/licenses/{backend}/")
    )
    return license_file or (
        name.startswith(
            (f"pysl1c3r/engines/{folder}/", "pysl1c3r/engines/lib/")
        )
        and (".so" in Path(name).suffixes or name.endswith(".dylib"))
    )


def validate_uvtools_files(names: list[str]) -> None:
    prefix = "pysl1c3r/engines/uvtools/"
    required = (
        "uvtools_probe.so",
        "Probe.dll",
        "Probe.deps.json",
        "Probe.runtimeconfig.json",
        "UVtools.Core.dll",
        "Emgu.CV.dll",
    )
    if (
        any(prefix + name not in names for name in required)
        or not any(
            name.startswith(prefix + "dotnet/host/fxr/")
            and PurePosixPath(name).name
            in {"libhostfxr.so", "libhostfxr.dylib"}
            for name in names
        )
        or not any(
            name.startswith(prefix + "dotnet/shared/Microsoft.NETCore.App/")
            and name.endswith("/System.Private.CoreLib.dll")
            for name in names
        )
        or not any(
            name.startswith(prefix + "dotnet/shared/Microsoft.NETCore.App/")
            and PurePosixPath(name).name
            in {"libcoreclr.so", "libcoreclr.dylib"}
            for name in names
        )
        or not any(
            PurePosixPath(name).name in {"libcvextern.so", "libcvextern.dylib"}
            for name in names
        )
    ):
        raise ValueError("Artifact is missing UVTools runtime files")
    if any(name.endswith("/libcvextern.so") for name in names) and (
        any(
            prefix + f"libicu{name}.so.72.1.0.3" not in names
            for name in ("data", "uc", "i18n")
        )
        or not any(
            name.startswith(
                prefix
                + "licenses/nuget/Microsoft.ICU.ICU4C.Runtime.linux-x64-72.1.0.3/"
            )
            for name in names
        )
    ):
        raise ValueError("Artifact is missing bundled ICU libraries or license")


def validate_uvtools_directory(directory: Path) -> None:
    names = [
        "pysl1c3r/engines/uvtools/" + path.relative_to(directory).as_posix()
        for path in directory.rglob("*")
        if path.is_file()
    ]
    validate_uvtools_files(names)
    if LICENSES["uvtools"] not in names:
        raise ValueError("Artifact is missing uvtools license")


def pack_native(wheel: Path, output: Path, backend: Backend) -> None:
    with ZipFile(wheel) as source:
        names = [
            entry.filename
            for entry in source.infolist()
            if not entry.is_dir() and is_native_file(entry.filename, backend)
        ]
        binding = BINDINGS[backend]
        if not any(
            f"pysl1c3r/engines/{binding}{suffix}" in names
            for suffix in EXTENSION_SUFFIXES
        ):
            raise ValueError(f"Wheel is missing native binding: {binding}")
        if backend == "uvtools":
            validate_uvtools_files(names)
        if LICENSES[backend] not in names:
            raise ValueError(f"Artifact is missing {backend} license")
        with tarfile.open(output, "w:gz") as archive:
            for name in names:
                member = tarfile.TarInfo(name)
                member.size = source.getinfo(name).file_size
                member.mode = (
                    source.getinfo(name).external_attr >> 16
                ) & 0o777 or 0o644
                with source.open(name) as data:
                    archive.addfile(member, data)


def download_native(
    request: urllib.request.Request, output: Path, backend: Backend
) -> None:
    names: list[str] = []
    with urllib.request.urlopen(request, timeout=120) as response:
        with tarfile.open(fileobj=response, mode="r|gz") as archive:
            for member in archive:
                if not member.isfile() or not is_native_file(
                    member.name, backend
                ):
                    raise ValueError(
                        f"Unexpected native artifact member: {member.name}"
                    )
                names.append(member.name)
                member = tarfile.data_filter(member, str(output))
                if member is None:
                    continue
                destination = output / member.name
                if destination.exists():
                    data = archive.extractfile(member)
                    assert data is not None
                    with destination.open("rb") as existing, data:
                        incoming = hashlib.sha256()
                        while chunk := data.read(1024 * 1024):
                            incoming.update(chunk)
                        if (
                            hashlib.file_digest(existing, "sha256").digest()
                            != incoming.digest()
                        ):
                            raise ValueError(
                                f"Conflicting native library: {member.name}. Rebuild backends with the same dependencies."
                            )
                else:
                    archive.extract(member, output, filter="data")
    binding = BINDINGS[backend]
    if not any(
        f"pysl1c3r/engines/{binding}{suffix}" in names
        for suffix in EXTENSION_SUFFIXES
    ):
        raise ValueError(f"Artifact is missing native binding: {binding}")
    if backend == "uvtools":
        validate_uvtools_files(names)
    if LICENSES[backend] not in names:
        raise ValueError(f"Artifact is missing {backend} license")


def artifact_request(
    backend: Backend, data: bytes | None = None
) -> urllib.request.Request:
    revision = native_revision(ROOT, backend)
    url = (
        f"{os.environ['CI_API_V4_URL']}/projects/{os.environ['CI_PROJECT_ID']}"
        f"/packages/generic/pysl1c3r-native-{backend}/{revision}/native.tar.gz"
    )
    return urllib.request.Request(
        url,
        data=data,
        headers={"JOB-TOKEN": os.environ["CI_JOB_TOKEN"]},
        method="PUT" if data is not None else "GET",
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("key", "pack", "download", "upload"))
    parser.add_argument("backend", choices=(*BACKENDS, "all"))
    parser.add_argument("path", type=Path, nargs="?")
    parser.add_argument("output", type=Path, nargs="?")
    args = parser.parse_args()
    backends: tuple[Backend, ...] = tuple(
        backend for backend in BACKENDS if args.backend in ("all", backend)
    )
    if args.action == "key":
        for backend in backends:
            sys.stdout.write(f"{backend} {native_revision(ROOT, backend)}\n")
        return
    if args.path is None or (args.action == "pack" and args.output is None):
        parser.error("path is required; pack also requires an output archive")
    if args.action in ("pack", "upload") and len(backends) != 1:
        parser.error("pack and upload require one backend")
    if args.action == "pack":
        pack_native(args.path, args.output, backends[0])
        return
    if args.action == "upload":
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "native.tar.gz"
            pack_native(args.path, archive, backends[0])
            request = artifact_request(backends[0], archive.read_bytes())
            with urllib.request.urlopen(request, timeout=120) as response:
                sys.stdout.write(
                    f"Published native artifact {backends[0]}: HTTP {response.status}\n"
                )
        return
    args.path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.path.parent) as directory:
        for backend in backends:
            try:
                download_native(
                    artifact_request(backend), Path(directory), backend
                )
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    raise SystemExit(
                        f"Native artifact for {backend} is missing. Run its native-build matrix job, then retry test."
                    ) from error
                raise
        Path(directory).replace(args.path)


if __name__ == "__main__":
    main()
