import argparse
import hashlib
import os
import platform
import re
import subprocess
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from scripts.backend_releases import Backend, BackendRelease
from scripts.prepare_backend_update import prepare_backend_update
from scripts.update_upstream_hashes import ROOT

__all__ = ["refresh_backend"]


def native_build_path(backend: Backend, build: Path) -> Path:
    package = "package"
    if platform.system() == "Darwin":
        package += f"-{sys.version_info.major}.{sys.version_info.minor}"
    return build / package / backend


def prusa_profiles_digest(revision: str) -> bytes:
    url = (
        "https://raw.githubusercontent.com/prusa3d/PrusaSlicer/"
        f"{revision}/resources/profiles/PrusaResearch.ini"
    )
    digest = hashlib.sha256()
    with urlopen(url, timeout=120) as response:
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
    return digest.digest()


def refresh_orca_profiles(
    root: Path, source: Path, build: Path, environment: dict[str, str]
) -> None:
    version = tomllib.loads((root / "pyproject.toml").read_text())["project"][
        "version"
    ]
    if not isinstance(version, str) or not re.fullmatch(
        r"\d+\.\d+\.\d+", version
    ):
        raise ValueError("Orca profiles require a published project version")
    tool = native_build_path("orca", build)
    pybind_dir = subprocess.check_output(
        [sys.executable, "-m", "pybind11", "--cmakedir"], text=True
    ).strip()
    subprocess.run(
        [
            "cmake",
            "-S",
            "src/native/core",
            "-B",
            str(tool),
            "-DSLICER_ENGINE_BUILD_PROFILE_RESOLVER=ON",
            "-UPython_INCLUDE_DIR",
            f"-DPython_EXECUTABLE={sys.executable}",
            f"-Dpybind11_DIR={pybind_dir}",
        ],
        cwd=root,
        env=environment,
        stdout=sys.stderr,
        check=True,
    )
    subprocess.run(
        [
            "cmake",
            "--build",
            str(tool),
            "--target",
            "orca_profile_resolver",
            "--parallel",
            "1",
        ],
        cwd=root,
        env=environment,
        stdout=sys.stderr,
        check=True,
    )
    subprocess.run(
        [
            "uv",
            "run",
            "--no-project",
            "--with",
            f"pysl1c3r=={version}",
            "python",
            "scripts/orcaslicer/update_profile_data.py",
            str(source),
            str(tool / "orca_profile_resolver"),
        ],
        cwd=root,
        env=environment,
        stdout=sys.stderr,
        check=True,
    )


def verify_published_version(root: Path) -> str:
    version = tomllib.loads((root / "pyproject.toml").read_text())["project"][
        "version"
    ]
    if not isinstance(version, str) or not re.fullmatch(
        r"\d+\.\d+\.\d+", version
    ):
        raise ValueError("Backend updates require a stable project version")
    with urlopen(
        f"https://pypi.org/pypi/pysl1c3r/{version}/json", timeout=30
    ) as response:
        if response.status != 200:
            raise ValueError("The current project version is not published")
    return version


def finish_renovate(
    root: Path,
    release: BackendRelease,
    environment: dict[str, str],
    versions_snapshot: bytes | None,
    previous_version: str,
) -> None:
    versions_path = root / "scripts/backend_versions.txt"
    if versions_path.read_bytes() != versions_snapshot:
        raise ValueError("Backend versions changed during regeneration")
    subprocess.run(
        ["uv", "version", "--no-sync", "--bump", "patch"],
        cwd=root,
        env=environment,
        stdout=sys.stderr,
        check=True,
    )
    major, minor, patch = (int(part) for part in previous_version.split("."))
    version = tomllib.loads((root / "pyproject.toml").read_text())["project"][
        "version"
    ]
    if version != f"{major}.{minor}.{patch + 1}":
        raise ValueError("Project version was not increased by one patch")
    lines = versions_path.read_text().splitlines()
    versions_path.write_text(
        "\n".join(
            f"{release.backend} {line.split()[1]} {release.version} {release.version}"
            if line.startswith(f"{release.backend} ")
            else line
            for line in lines
        )
        + "\n"
    )


def regenerate_schema(
    backend: Backend, root: Path, build: Path, environment: dict[str, str]
) -> None:
    if backend == "dragonfruit":
        source = root / "src/native/dragonfruit"
        engine = "dragonfruit"
        options: list[str] = []
    else:
        source = build / f"{backend}-source"
        engine = "prusaslicer" if backend == "prusa" else "orcaslicer"
        options = [
            "--build-dir",
            str(native_build_path(backend, build)),
            "--input-only",
        ]
    output = (
        root
        / "src/pysl1c3r/schemas/engines"
        / (
            {
                "prusa": "prusa_slicer",
                "orca": "orca_slicer",
                "dragonfruit": "dragonfruit",
            }[backend]
        )
    )
    subprocess.run(
        [
            sys.executable,
            str(root / "scripts" / engine / "generate_schemas"),
            "--source",
            str(source),
            "--output",
            str(output),
            *options,
        ],
        cwd=root,
        env=environment,
        stdout=sys.stderr,
        check=True,
    )
    if backend in ("orca", "prusa"):
        subprocess.run(
            [
                sys.executable,
                "scripts/printer_catalog.py",
                backend,
                str(source),
            ],
            cwd=root,
            env=environment,
            stdout=sys.stderr,
            check=True,
        )
    if backend == "orca":
        refresh_orca_profiles(root, source, build, environment)


def refresh_backend(
    backend: Backend, root: Path = ROOT, *, renovate: bool = False
) -> BackendRelease:
    previous_version = verify_published_version(root) if renovate else None
    release = prepare_backend_update(backend, root, renovate=renovate)
    if release.status == "current":
        if renovate:
            raise ValueError("Backend revision is already current")
        return release
    versions_path = root / "scripts/backend_versions.txt"
    versions_snapshot = versions_path.read_bytes() if renovate else None
    if backend == "prusa" and prusa_profiles_digest(
        release.current_revision
    ) != prusa_profiles_digest(release.latest_revision):
        raise ValueError("Prusa profiles changed and require review")

    environment = os.environ.copy()
    environment["SLICER_ENGINE_BACKEND"] = backend
    environment["UV_PYTHON"] = (
        f"{sys.version_info.major}.{sys.version_info.minor}"
    )
    for name in (
        "SLICER_ENGINE_NATIVE_DIRECTORY",
        "SLICER_ENGINE_PRUSA_SOURCE",
        "SLICER_ENGINE_ORCA_SOURCE",
    ):
        environment.pop(name, None)
    build = (
        root / "build/backend-updates" / f"{backend}-{release.latest_revision}"
    )
    if backend == "orca":
        prusa_revision = (
            (root / "src/native/core/prusa-revision.txt").read_text().strip()
        )
        build = build.with_name(f"{build.name}-{prusa_revision}")
    environment["SLICER_ENGINE_BUILD_DIRECTORY"] = str(build)
    if backend == "dragonfruit":
        subprocess.run(
            [
                "cargo",
                "update",
                "--workspace",
                "--manifest-path",
                "src/native/dragonfruit/Cargo.toml",
            ],
            cwd=root,
            env=environment,
            stdout=sys.stderr,
            check=True,
        )
    with TemporaryDirectory(prefix="pysl1c3r-backend-wheel-") as temporary:
        command = ["bash", "scripts/build_wheel.sh", temporary]
        if renovate:
            # Renovate aborts commands after 10 MiB on either output stream.
            command = [
                "bash",
                "-o",
                "pipefail",
                "-c",
                '"$@" 2>&1 | tail -c 65536',
                "build",
                *command,
            ]
        subprocess.run(
            command,
            cwd=root,
            env=environment,
            stdout=sys.stderr,
            check=True,
        )

    regenerate_schema(backend, root, build, environment)
    if renovate:
        if previous_version is None:
            raise ValueError("Missing previous project version")
        finish_renovate(
            root, release, environment, versions_snapshot, previous_version
        )
    return release


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Build and refresh an updated backend."
    )
    parser.add_argument("backend", choices=("prusa", "orca", "dragonfruit"))
    parser.add_argument("--renovate", action="store_true")
    args = parser.parse_args()
    result = refresh_backend(args.backend, renovate=args.renovate)
    sys.stdout.write(result.model_dump_json(indent=2) + "\n")
