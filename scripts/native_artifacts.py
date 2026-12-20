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
from pathlib import Path
from typing import Literal
from zipfile import ZipFile

__all__ = [
    "BACKENDS",
    "Backend",
    "Target",
    "main",
    "native_artifact_exists",
    "native_revision",
    "pack_native",
]

ROOT = Path(__file__).resolve().parents[1]
type Backend = Literal["prusa", "orca", "dragonfruit"]
type Target = Literal["host", "windows"]
BACKENDS: tuple[Backend, ...] = ("prusa", "orca", "dragonfruit")
BINDINGS: dict[Backend, str] = {
    "prusa": "prusa_slicer/prusa",
    "orca": "orca_slicer/orca",
    "dragonfruit": "dragonfruit/bindings",
}
INPUTS: dict[Backend, tuple[str, ...]] = {
    "prusa": (
        "src/native/api.hpp",
        "src/native/bindings.cpp",
        "src/native/fdm",
        "src/native/sla",
        "src/native/core",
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
        ":(exclude)src/native/core/prusa*.patch",
    ),
    "dragonfruit": ("src/native/dragonfruit", "rust-toolchain.toml"),
}


WINDOWS_INPUTS: dict[Backend, tuple[str, ...]] = {
    "prusa": (
        "scripts/windows/build_native.sh",
        "scripts/windows/python_versions.sh",
        "scripts/windows/build_dependencies.sh",
        "src/native/windows/toolchain.cmake",
        "src/native/windows/install_dependencies.cmake.in",
        "src/native/windows/dependencies.patch",
        "src/native/windows/boost-log-winsock.patch",
    ),
    "orca": (
        "scripts/windows/build_native.sh",
        "scripts/windows/python_versions.sh",
        "scripts/windows/build_dependencies.sh",
        "src/native/windows/toolchain.cmake",
        "src/native/windows/install_dependencies.cmake.in",
        "src/native/windows/dependencies.patch",
        "src/native/windows/boost-log-winsock.patch",
        "src/native/windows/orca-dependencies.patch",
        "src/native/windows/windows-dll-prefix.cmake",
    ),
    "dragonfruit": (
        "scripts/windows/build_native.sh",
        "scripts/windows/python_versions.sh",
        "src/native/windows/toolchain.cmake",
    ),
}


def native_revision(
    root: Path, backend: Backend, target: Target = "host"
) -> str:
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
                *(
                    ["scripts/build_macos_dependencies.sh"]
                    if sys.platform == "darwin"
                    and target == "host"
                    and backend != "dragonfruit"
                    else []
                ),
                "scripts/install_build_dependencies.sh",
                "scripts/native_artifacts.py",
                "src/native/core/install_dependencies.cmake.in",
                *INPUTS[backend],
                *(WINDOWS_INPUTS[backend] if target == "windows" else ()),
            ],
            cwd=root,
        )
        .decode()
        .split("\0")
    )
    digest = hashlib.sha256()
    for name in sorted(set(files) - {""}):
        digest.update(name.encode() + b"\0")
        digest.update(hashlib.sha256((root / name).read_bytes()).digest())
    metadata = tomllib.loads((root / "pyproject.toml").read_text())
    digest.update(json.dumps(metadata["build-system"], sort_keys=True).encode())
    platform_name = (
        "win_amd64"
        if target == "windows"
        else sysconfig.get_platform().replace("-", "_")
    )
    if target == "host" and sys.platform == "darwin":
        platform_name += "_" + os.environ.get(
            "MACOSX_DEPLOYMENT_TARGET",
            platform.mac_ver()[0].split(".")[0] + ".0",
        )
    return f"cp{sys.version_info.major}{sys.version_info.minor}-{platform_name}-{digest.hexdigest()}"


def is_native_file(
    name: str, backend: Backend, target: Target = "host"
) -> bool:
    folder = BINDINGS[backend].split("/")[0]
    license_file = name.startswith(f"pysl1c3r/licenses/{backend}/") or (
        name == f"pysl1c3r/licenses/{backend}-LICENSE"
    )
    return license_file or (
        name.startswith(
            (f"pysl1c3r/engines/{folder}/", "pysl1c3r/engines/lib/")
        )
        and (
            name.endswith((".pyd", ".dll"))
            if target == "windows"
            else ".so" in Path(name).suffixes or name.endswith(".dylib")
        )
    )


def pack_native(
    wheel: Path, output: Path, backend: Backend, target: Target = "host"
) -> None:
    with ZipFile(wheel) as source:
        names = [
            entry.filename
            for entry in source.infolist()
            if not entry.is_dir()
            and is_native_file(entry.filename, backend, target)
        ]
        binding = BINDINGS[backend]
        if not any(
            f"pysl1c3r/engines/{binding}{suffix}" in names
            for suffix in (
                (".pyd",) if target == "windows" else EXTENSION_SUFFIXES
            )
        ):
            raise ValueError(f"Wheel is missing native binding: {binding}")
        with tarfile.open(output, "w:gz") as archive:
            for name in names:
                member = tarfile.TarInfo(name)
                member.size = source.getinfo(name).file_size
                member.mode = 0o644
                with source.open(name) as data:
                    archive.addfile(member, data)


def download_native(
    request: urllib.request.Request,
    output: Path,
    backend: Backend,
    target: Target = "host",
) -> None:
    with urllib.request.urlopen(request, timeout=120) as response:
        with tarfile.open(fileobj=response, mode="r|gz") as archive:
            for member in archive:
                if not member.isfile() or not is_native_file(
                    member.name, backend, target
                ):
                    raise ValueError(
                        f"Unexpected native artifact member: {member.name}"
                    )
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


def artifact_request(
    backend: Backend, data: bytes | None = None, target: Target = "host"
) -> urllib.request.Request:
    revision = native_revision(ROOT, backend, target)
    url = (
        f"{os.environ['CI_API_V4_URL']}/projects/{os.environ['CI_PROJECT_ID']}"
        f"/packages/generic/slicer-engine-native-{backend}/{revision}/native.tar.gz"
    )
    return urllib.request.Request(
        url,
        data=data,
        headers={"JOB-TOKEN": os.environ["CI_JOB_TOKEN"]},
        method="PUT" if data is not None else "GET",
    )


def native_artifact_exists(backend: Backend, target: Target = "host") -> bool:
    try:
        request = artifact_request(backend, target=target)
        request.method = "HEAD"
        with urllib.request.urlopen(request, timeout=120):
            return True
    except Exception as error:
        if isinstance(error, urllib.error.HTTPError) and error.code == 404:
            return False
        sys.stderr.write(f"Cannot check native artifacts: {error}\n")
        raise SystemExit(2) from error


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action", choices=("key", "exists", "pack", "download", "upload")
    )
    parser.add_argument("backend", choices=(*BACKENDS, "all"))
    parser.add_argument("path", type=Path, nargs="?")
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--target", choices=("host", "windows"), default="host")
    args = parser.parse_args()
    backends: tuple[Backend, ...] = tuple(
        backend for backend in BACKENDS if args.backend in ("all", backend)
    )
    if args.action == "key":
        sys.stdout.writelines(
            f"{backend} {native_revision(ROOT, backend, args.target)}\n"
            for backend in backends
        )
        return
    if args.action == "exists":
        raise SystemExit(
            not all(
                native_artifact_exists(backend, args.target)
                for backend in backends
            )
        )
    if args.path is None or (args.action == "pack" and args.output is None):
        parser.error("path is required; pack also requires an output archive")
    if args.action in ("pack", "upload") and len(backends) != 1:
        parser.error("pack and upload require one backend")
    if args.action == "pack":
        pack_native(args.path, args.output, backends[0], args.target)
        return
    if args.action == "upload":
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / "native.tar.gz"
            pack_native(args.path, archive, backends[0], args.target)
            request = artifact_request(
                backends[0], archive.read_bytes(), args.target
            )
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
                    artifact_request(backend, target=args.target),
                    Path(directory),
                    backend,
                    args.target,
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
