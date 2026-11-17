import os
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from importlib.machinery import EXTENSION_SUFFIXES
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import pytest

from scripts.native_artifacts import (
    BACKENDS,
    ROOT,
    Backend,
    download_native,
    native_revision,
    pack_native,
)

__all__: list[str] = []

BINARY_PATHS: dict[Backend, str] = {
    "prusa": f"pysl1c3r/engines/prusa_slicer/prusa{EXTENSION_SUFFIXES[0]}",
    "orca": f"pysl1c3r/engines/orca_slicer/orca{EXTENSION_SUFFIXES[0]}",
    "dragonfruit": "pysl1c3r/engines/dragonfruit/bindings.so",
    "uvtools": "pysl1c3r/engines/uvtools/uvtools_probe.so",
}
LICENSE_PATHS: dict[Backend, str] = {
    "prusa": "pysl1c3r/licenses/prusa-LICENSE",
    "orca": "pysl1c3r/licenses/orca-LICENSE",
    "dragonfruit": "pysl1c3r/licenses/dragonfruit/LICENSE",
    "uvtools": "pysl1c3r/engines/uvtools/licenses/UVtools-LICENSE",
}


@pytest.fixture
def native_wheel(tmp_path: Path) -> Path:
    wheel = tmp_path / "pysl1c3r.whl"
    with ZipFile(wheel, "w") as archive:
        for backend in BACKENDS:
            archive.writestr(BINARY_PATHS[backend], backend.encode())
            archive.writestr(LICENSE_PATHS[backend], b"license")
            archive.writestr(
                str(
                    Path(BINARY_PATHS[backend]).parent
                    / ".dylibs/libprivate.dylib"
                ),
                backend.encode(),
            )
        archive.writestr("pysl1c3r/engines/lib/libexample.so.1", b"dependency")
        archive.writestr(
            "pysl1c3r/licenses/prusa/heatshrink/LICENSE", b"heatshrink"
        )
        archive.writestr("pysl1c3r/licenses/orca/mcut/LICENSE.txt", b"mcut")
        for backend in ("prusa", "orca", "dragonfruit"):
            archive.writestr(
                f"pysl1c3r/licenses/{backend}/system-linux/libtbb12/copyright",
                b"tbb notice",
            )
            archive.writestr(
                f"pysl1c3r/licenses/{backend}/system-macos/xz/5.8.4/COPYING",
                b"xz notice",
            )
        archive.writestr(
            "pysl1c3r/licenses/orca/../../injected.txt", b"invalid"
        )
        archive.writestr(
            "pysl1c3r/licenses/prusa/../../injected.txt", b"invalid"
        )
        archive.writestr(
            "pysl1c3r/licenses/dragonfruit/../../injected.txt", b"invalid"
        )
        archive.writestr("pysl1c3r/licenses/", b"")
        archive.writestr("pysl1c3r/licenses/LICENSE", b"old project license")
        archive.writestr(
            "pysl1c3r/engines/prusa_slicer/wrapper.py", "old Python"
        )
        archive.writestr("pysl1c3r/engines/prusa_slicer/prusa.pyi", "old types")
        for name in (
            "Probe.dll",
            "Probe.deps.json",
            "Probe.runtimeconfig.json",
            "UVtools.Core.dll",
            "Emgu.CV.dll",
            "libicudata.so.72.1.0.3",
            "libicuuc.so.72.1.0.3",
            "libicui18n.so.72.1.0.3",
            ".dylibs/libssl.so.3",
            "dotnet/host/fxr/10.0.15/libhostfxr.so",
            "dotnet/shared/Microsoft.NETCore.App/10.0.15/System.Private.CoreLib.dll",
            "dotnet/shared/Microsoft.NETCore.App/10.0.15/libcoreclr.so",
            "runtimes/linux-x64/native/libcvextern.so",
        ):
            archive.writestr("pysl1c3r/engines/uvtools/" + name, b"runtime")
        executable = ZipInfo(
            "pysl1c3r/engines/uvtools/dotnet/shared/Microsoft.NETCore.App/10.0.15/createdump"
        )
        executable.external_attr = 0o100755 << 16
        archive.writestr(executable, b"executable")
        archive.writestr(
            "pysl1c3r/engines/uvtools/licenses/nuget/NUGet-NOTICES.md",
            b"notices",
        )
        archive.writestr(
            "pysl1c3r/engines/uvtools/licenses/nuget/"
            "Microsoft.ICU.ICU4C.Runtime.linux-x64-72.1.0.3/LICENSE",
            b"ICU license",
        )
        archive.writestr("pysl1c3r/engines/uvtools/__init__.py", b"old Python")
        archive.writestr(
            "pysl1c3r/engines/uvtools/../../injected.so", b"invalid"
        )
    return wheel


@pytest.fixture
def native_repository(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nversion = "0.6.0"\n[build-system]\nrequires = ["pybind11>=3"]\n'
    )
    return tmp_path


@pytest.mark.parametrize(
    ("relative_path", "affected"),
    [
        ("src/native/core/prusa.patch", {"prusa"}),
        ("src/native/core/prusa-debug-ply.patch", {"prusa"}),
        ("src/native/core/prusa-branching-random.patch", {"prusa"}),
        ("src/native/core/CMakeLists.txt", {"prusa", "orca"}),
        ("src/native/core/orca.patch", {"orca"}),
        ("src/native/core/orca-revision.txt", {"orca"}),
        ("src/native/core/macos-shared-deps.patch", {"prusa", "orca"}),
        ("scripts/linux_native_notices.py", {"prusa", "orca", "dragonfruit"}),
        ("scripts/macos_native_notices.py", {"prusa", "orca", "dragonfruit"}),
        ("scripts/check_macos_shared_links.sh", {"prusa", "orca"}),
        ("src/native/licenses/orca/mcut/LICENSE.txt", {"orca"}),
        ("src/native/licenses/prusa/heatshrink/LICENSE", {"prusa"}),
        ("src/native/core/prusa-revision.txt", {"prusa", "orca"}),
        ("src/native/api.hpp", {"prusa", "orca"}),
        ("LICENSE", {"dragonfruit"}),
        ("src/native/dragonfruit/bindings.rs", {"dragonfruit"}),
        ("src/native/dragonfruit/Cargo.toml", {"dragonfruit"}),
        ("rust-toolchain.toml", {"dragonfruit"}),
        ("src/native/uvtools/prototype/Probe.cs", {"uvtools"}),
        ("src/native/uvtools/ctb-stored-settings.patch", {"uvtools"}),
        ("src/native/uvtools/notices/KdTree-1.4.1/LICENSE", {"uvtools"}),
        ("src/native/uvtools/prototype/aot_bindings.cpp", set()),
        ("scripts/uvtools/dotnet-version.txt", {"uvtools"}),
        ("scripts/uvtools/source-revision.txt", {"uvtools"}),
        ("scripts/uvtools/build_native.sh", {"uvtools"}),
        ("scripts/uvtools/copy_licenses.py", {"uvtools"}),
        ("src/module.py", set()),
        (".gitlab-ci.yml", set()),
    ],
)
def test_native_revision_tracks_only_affected_backends(
    native_repository: Path, relative_path: str, affected: set[Backend]
):
    source = native_repository / relative_path
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text("original source")
    previous = {
        backend: native_revision(native_repository, backend)
        for backend in BACKENDS
    }
    source.write_text("changed source")
    assert {
        backend
        for backend in BACKENDS
        if native_revision(native_repository, backend) != previous[backend]
    } == affected


def test_python_release_reuses_bindings_but_build_requirements_invalidate_them(
    native_repository: Path,
):
    project = native_repository / "pyproject.toml"
    metadata = project.read_text()
    previous = {
        backend: native_revision(native_repository, backend)
        for backend in BACKENDS
    }
    project.write_text(metadata.replace("0.6.0", "0.6.1"))
    assert {
        backend: native_revision(native_repository, backend)
        for backend in BACKENDS
    } == previous
    project.write_text(metadata.replace("pybind11>=3", "pybind11>=4"))
    assert all(
        native_revision(native_repository, backend) != previous[backend]
        for backend in BACKENDS
    )


@pytest.mark.parametrize("backend", ["prusa", "orca", "dragonfruit"])
def test_native_archive_contains_only_selected_backend(
    native_wheel: Path, tmp_path: Path, backend: Backend
):
    output = tmp_path / "native.tar.gz"
    pack_native(native_wheel, output, backend)
    expected = {
        BINARY_PATHS[backend]: backend.encode(),
        LICENSE_PATHS[backend]: b"license",
        str(
            Path(BINARY_PATHS[backend]).parent / ".dylibs/libprivate.dylib"
        ): backend.encode(),
        "pysl1c3r/engines/lib/libexample.so.1": b"dependency",
    }
    if backend == "prusa":
        expected["pysl1c3r/licenses/prusa/heatshrink/LICENSE"] = b"heatshrink"
    if backend == "orca":
        expected["pysl1c3r/licenses/orca/mcut/LICENSE.txt"] = b"mcut"
    expected[f"pysl1c3r/licenses/{backend}/system-linux/libtbb12/copyright"] = (
        b"tbb notice"
    )
    expected[f"pysl1c3r/licenses/{backend}/system-macos/xz/5.8.4/COPYING"] = (
        b"xz notice"
    )
    with tarfile.open(output) as archive:
        assert set(archive.getnames()) == set(expected)
        for member in archive:
            data = archive.extractfile(member)
            assert data is not None
            assert data.read() == expected[member.name]
    with ZipFile(native_wheel, "w") as archive:
        archive.writestr(
            "pysl1c3r/engines/lib/libexample.so.1", b"partial build"
        )
    with pytest.raises(ValueError, match="missing native binding"):
        pack_native(native_wheel, output, backend)


@pytest.mark.parametrize("backend", BACKENDS)
def test_native_artifact_requires_backend_license(
    native_wheel: Path, tmp_path: Path, monkeypatch, backend: Backend
):
    incomplete_wheel = tmp_path / "without-license.whl"
    with (
        ZipFile(native_wheel) as source,
        ZipFile(incomplete_wheel, "w") as target,
    ):
        for item in source.infolist():
            if item.filename != LICENSE_PATHS[backend]:
                target.writestr(item, source.read(item))
    with pytest.raises(ValueError, match=f"missing {backend} license"):
        pack_native(incomplete_wheel, tmp_path / "incomplete.tar.gz", backend)

    complete = tmp_path / "complete.tar.gz"
    incomplete = tmp_path / "incomplete.tar.gz"
    pack_native(native_wheel, complete, backend)
    with (
        tarfile.open(complete) as source,
        tarfile.open(incomplete, "w:gz") as target,
    ):
        for member in source:
            if member.name != LICENSE_PATHS[backend]:
                target.addfile(member, source.extractfile(member))
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: BytesIO(incomplete.read_bytes()),
    )
    with pytest.raises(ValueError, match=f"missing {backend} license"):
        download_native(
            urllib.request.Request("http://localhost/native"),
            tmp_path / "downloaded",
            backend,
        )


def test_native_archive_rejects_old_package_layout(tmp_path: Path):
    wheel = tmp_path / "old.whl"
    with ZipFile(wheel, "w") as archive:
        archive.writestr(
            f"slicer_engine/engines/orca_slicer/orca{EXTENSION_SUFFIXES[0]}",
            b"old binding",
        )
        archive.writestr("slicer_engine/licenses/orca-LICENSE", b"license")
    with pytest.raises(ValueError, match="missing native binding"):
        pack_native(wheel, tmp_path / "native.tar.gz", "orca")


@pytest.mark.parametrize("backend", ["prusa", "orca", "dragonfruit"])
def test_download_rejects_missing_binding_and_escaped_paths(
    tmp_path: Path, monkeypatch, backend: Backend
):
    artifact = tmp_path / "native.tar.gz"
    request = urllib.request.Request("http://localhost/native")
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: BytesIO(artifact.read_bytes()),
    )
    with tarfile.open(artifact, "w:gz") as archive:
        member = tarfile.TarInfo("pysl1c3r/engines/lib/libexample.so")
        member.size = 1
        archive.addfile(member, BytesIO(b"x"))
    with pytest.raises(ValueError, match="missing native binding"):
        download_native(request, tmp_path / "missing", backend)

    with tarfile.open(artifact, "w:gz") as archive:
        member = tarfile.TarInfo(
            str(Path(BINARY_PATHS[backend]).parent) + "/../../injected.so"
        )
        member.size = 1
        archive.addfile(member, BytesIO(b"x"))
    with pytest.raises(ValueError, match="Unexpected native artifact member"):
        download_native(request, tmp_path / "escaped", backend)
    assert not (tmp_path / "escaped/pysl1c3r/injected.so").exists()


def test_native_archives_merge_shared_libraries_without_overwriting_conflicts(
    native_wheel: Path, tmp_path: Path, monkeypatch
):
    archives = {}
    for backend in ("prusa", "orca"):
        output = tmp_path / f"{backend}.tar.gz"
        pack_native(native_wheel, output, backend)
        archives[f"http://localhost/{backend}"] = output.read_bytes()
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: BytesIO(archives[request.full_url]),
    )
    destination = tmp_path / "combined"
    destination.mkdir()
    download_native(
        urllib.request.Request("http://localhost/prusa"), destination, "prusa"
    )
    download_native(
        urllib.request.Request("http://localhost/orca"), destination, "orca"
    )
    assert (destination / BINARY_PATHS["prusa"]).read_bytes() == b"prusa"
    assert (destination / BINARY_PATHS["orca"]).read_bytes() == b"orca"
    for backend in ("prusa", "orca"):
        assert (
            destination
            / Path(BINARY_PATHS[backend]).parent
            / ".dylibs/libprivate.dylib"
        ).read_bytes() == backend.encode()
    conflicting = tmp_path / "different.whl"
    with ZipFile(native_wheel) as original, ZipFile(conflicting, "w") as wheel:
        for entry in original.infolist():
            data = (
                b"incompatible dependency"
                if entry.filename == "pysl1c3r/engines/lib/libexample.so.1"
                else original.read(entry)
            )
            wheel.writestr(entry, data)
    pack_native(conflicting, tmp_path / "orca.tar.gz", "orca")
    archives["http://localhost/orca"] = (tmp_path / "orca.tar.gz").read_bytes()
    with pytest.raises(ValueError, match="Conflicting native library"):
        download_native(
            urllib.request.Request("http://localhost/orca"), destination, "orca"
        )
    assert (
        destination / "pysl1c3r/engines/lib/libexample.so.1"
    ).read_bytes() == b"dependency"


def test_uvtools_artifact_contains_runtime_but_not_python_files(
    native_wheel: Path, tmp_path: Path, monkeypatch
):
    output = tmp_path / "uvtools.tar.gz"
    pack_native(native_wheel, output, "uvtools")
    with tarfile.open(output) as archive:
        names = archive.getnames()
        assert BINARY_PATHS["uvtools"] in names
        assert LICENSE_PATHS["uvtools"] in names
        assert "pysl1c3r/engines/uvtools/.dylibs/libssl.so.3" in names
        assert all(
            f"pysl1c3r/engines/uvtools/libicu{name}.so.72.1.0.3" in names
            for name in ("data", "uc", "i18n")
        )
        assert (
            "pysl1c3r/engines/uvtools/licenses/nuget/NUGet-NOTICES.md" in names
        )
        assert any(name.endswith("/libhostfxr.so") for name in names)
        assert any(
            name.endswith("/System.Private.CoreLib.dll") for name in names
        )
        assert (
            next(
                member
                for member in archive
                if member.name.endswith("/createdump")
            ).mode
            == 0o755
        )
        assert not any(name.endswith(".py") or ".." in name for name in names)
        assert not any(
            name.startswith("pysl1c3r/engines/prusa_slicer/") for name in names
        )
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: BytesIO(output.read_bytes()),
    )
    destination = tmp_path / "combined"
    destination.mkdir()
    download_native(
        urllib.request.Request("http://localhost/uvtools"),
        destination,
        "uvtools",
    )
    assert (destination / BINARY_PATHS["uvtools"]).read_bytes() == b"uvtools"
    for missing in (
        "libicudata.so.72.1.0.3",
        "Microsoft.ICU.ICU4C.Runtime.linux-x64-72.1.0.3/LICENSE",
    ):
        without_icu = tmp_path / "without-icu.whl"
        with (
            ZipFile(native_wheel) as source,
            ZipFile(without_icu, "w") as target,
        ):
            for item in source.infolist():
                if not item.filename.endswith(missing):
                    target.writestr(item, source.read(item))
        with pytest.raises(ValueError, match="missing bundled ICU"):
            pack_native(without_icu, tmp_path / "without-icu.tar.gz", "uvtools")
    incomplete = tmp_path / "incomplete.whl"
    with ZipFile(incomplete, "w") as wheel:
        wheel.writestr(BINARY_PATHS["uvtools"], b"uvtools")
    with pytest.raises(ValueError, match="missing UVTools runtime"):
        pack_native(incomplete, tmp_path / "incomplete.tar.gz", "uvtools")
    with tarfile.open(tmp_path / "incomplete.tar.gz", "w:gz") as archive:
        member = tarfile.TarInfo(BINARY_PATHS["uvtools"])
        member.size = 1
        archive.addfile(member, BytesIO(b"x"))
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda request, timeout: BytesIO(
            (tmp_path / "incomplete.tar.gz").read_bytes()
        ),
    )
    with pytest.raises(ValueError, match="missing UVTools runtime"):
        download_native(
            urllib.request.Request("http://localhost/incomplete"),
            tmp_path / "partial",
            "uvtools",
        )


@pytest.mark.skipif(
    shutil.which("cmake") is None, reason="CMake is not installed"
)
def test_full_native_package_requires_uvtools(tmp_path: Path) -> None:
    native = tmp_path / "native"
    for backend in ("prusa", "orca", "dragonfruit"):
        path = native / BINARY_PATHS[backend]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
        if backend != "dragonfruit":
            license_file = native / LICENSE_PATHS[backend]
            license_file.parent.mkdir(parents=True, exist_ok=True)
            license_file.touch()

    def configure(name: str, *options: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                "cmake",
                "-S",
                str(ROOT),
                "-B",
                str(tmp_path / name),
                f"-DSLICER_ENGINE_NATIVE_DIRECTORY={native}",
                f"-DPython_EXECUTABLE={sys.executable}",
                *options,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    incomplete = configure("incomplete")
    assert incomplete.returncode != 0
    assert "missing UVTools runtime files" in incomplete.stderr
    partial = configure("partial", "-DSLICER_ENGINE_BACKENDS=prusa")
    assert partial.returncode == 0, partial.stderr
    prusa_license = native / LICENSE_PATHS["prusa"]
    prusa_license.unlink()
    missing_prusa_license = configure(
        "missing-prusa-license", "-DSLICER_ENGINE_BACKENDS=prusa"
    )
    assert missing_prusa_license.returncode != 0
    assert "Missing prusa license" in missing_prusa_license.stderr
    prusa_license.touch()

    uvtools = native / "pysl1c3r/engines/uvtools"
    uvtools.mkdir(parents=True)
    for name in (
        "uvtools_probe.so",
        "Probe.dll",
        "Probe.deps.json",
        "Probe.runtimeconfig.json",
        "UVtools.Core.dll",
        "Emgu.CV.dll",
    ):
        (uvtools / name).touch()
    (uvtools / "dotnet/host/fxr").mkdir(parents=True)
    (uvtools / "dotnet/shared/Microsoft.NETCore.App").mkdir(parents=True)
    empty_runtime = configure("empty-runtime")
    assert empty_runtime.returncode != 0
    assert "missing UVTools runtime files" in empty_runtime.stderr
    for name in (
        "dotnet/host/fxr/10.0.15/libhostfxr.dylib",
        "dotnet/shared/Microsoft.NETCore.App/10.0.15/System.Private.CoreLib.dll",
        "dotnet/shared/Microsoft.NETCore.App/10.0.15/libcoreclr.dylib",
        "runtimes/osx-arm64/native/libcvextern.dylib",
    ):
        file = uvtools / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()
    missing_license = configure("missing-license")
    assert missing_license.returncode != 0
    assert "missing uvtools license" in missing_license.stderr
    license_file = uvtools / "licenses/UVtools-LICENSE"
    license_file.parent.mkdir(parents=True, exist_ok=True)
    license_file.touch()
    missing_notices = configure("missing-notices")
    assert missing_notices.returncode != 0
    assert "Missing Dragonfruit crate notices" in missing_notices.stderr
    notices = native / "pysl1c3r/licenses/dragonfruit/crates"
    notices.mkdir(parents=True)
    (notices / "crates.json").write_text("[]")
    missing_native_license = configure("missing-native-license")
    assert missing_native_license.returncode != 0
    assert "Missing dragonfruit license" in missing_native_license.stderr
    (native / LICENSE_PATHS["dragonfruit"]).touch()
    complete = configure("complete")
    assert complete.returncode == 0, complete.stderr


def test_macos_native_revision_distinguishes_deployment_targets(
    native_repository: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setattr("scripts.native_artifacts.sys.platform", "darwin")
    monkeypatch.setattr(
        "scripts.native_artifacts.platform.mac_ver",
        lambda: ("27.0", ("", "", ""), "arm64"),
    )
    monkeypatch.setattr(
        "scripts.native_artifacts.sysconfig.get_platform",
        lambda: "macosx-11.0-arm64",
    )
    monkeypatch.delenv("MACOSX_DEPLOYMENT_TARGET", raising=False)
    default = native_revision(native_repository, "orca")
    monkeypatch.setenv("MACOSX_DEPLOYMENT_TARGET", "27.0")
    assert native_revision(native_repository, "orca") == default
    monkeypatch.setenv("MACOSX_DEPLOYMENT_TARGET", "26.0")
    older = native_revision(native_repository, "orca")
    assert older != default
    monkeypatch.setenv("MACOSX_DEPLOYMENT_TARGET", "26")
    assert native_revision(native_repository, "orca") == older
    monkeypatch.setenv("MACOSX_DEPLOYMENT_TARGET", "26.0.0")
    assert native_revision(native_repository, "orca") == older
    monkeypatch.setattr(
        "scripts.native_artifacts.platform.mac_ver",
        lambda: ("26.0", ("", "", ""), "arm64"),
    )
    assert native_revision(native_repository, "orca") != older
    monkeypatch.setenv("MACOSX_DEPLOYMENT_TARGET", "../invalid")
    with pytest.raises(ValueError, match="Invalid macOS deployment target"):
        native_revision(native_repository, "orca")


@pytest.mark.skipif(sys.platform != "darwin", reason="Requires macOS tools")
def test_prebuilt_wheel_rejects_newer_macos_library(tmp_path: Path) -> None:
    major = int(
        subprocess.check_output(
            ["sw_vers", "-productVersion"], text=True
        ).split(".")[0]
    )
    arch = subprocess.check_output(["uname", "-m"], text=True).strip()
    binary = tmp_path / "sample.so"
    subprocess.run(
        [
            "clang",
            "-dynamiclib",
            f"-mmacosx-version-min={major}.0",
            "-x",
            "c",
            "-",
            "-o",
            str(binary),
        ],
        input="int sample(void) { return 1; }\n",
        text=True,
        check=True,
    )
    older = f"{major - 1}.0"
    tag = f"cp312-cp312-macosx_{major - 1}_0_{arch}"
    wheel = tmp_path / f"probe-1.0-{tag}.whl"
    with ZipFile(wheel, "w") as archive:
        archive.write(binary, "probe/sample.so")
        archive.writestr(
            "probe-1.0.dist-info/WHEEL",
            f"Wheel-Version: 1.0\nRoot-Is-Purelib: false\nTag: {tag}\n",
        )
        archive.writestr(
            "probe-1.0.dist-info/METADATA",
            "Metadata-Version: 2.1\nName: probe\nVersion: 1.0\n",
        )
        archive.writestr("probe-1.0.dist-info/RECORD", "")

    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    fake_uv = fake_bin / "uv"
    fake_uv.write_text(
        '#!/bin/bash\nset -eu\nkind="$2"\n'
        'while [[ "$1" != --out-dir ]]; do shift; done\n'
        'mkdir -p "$2"\n'
        'if [[ "$kind" == --wheel ]]; then cp "$TEST_WHEEL" "$2/"; '
        'else touch "$2/probe-1.0.tar.gz"; fi\n'
    )
    fake_uv.chmod(0o755)
    native = tmp_path / "native"
    native.mkdir()
    env = os.environ.copy()
    env.pop("SLICER_ENGINE_UVTOOLS_BUNDLE", None)
    env.update(
        PATH=f"{fake_bin}{os.pathsep}{env['PATH']}",
        TEST_WHEEL=str(wheel),
        SLICER_ENGINE_BACKEND="dragonfruit",
        SLICER_ENGINE_NATIVE_DIRECTORY=str(native),
    )
    output = tmp_path / "output"
    script = ROOT / "scripts/build_wheel.sh"
    env["MACOSX_DEPLOYMENT_TARGET"] = older
    rejected = subprocess.run(
        ["bash", str(script), str(output)],
        env=env,
        capture_output=True,
        text=True,
    )
    assert rejected.returncode != 0
    assert "minimum target" in rejected.stderr
    assert not list(output.glob("*.whl"))
    env["MACOSX_DEPLOYMENT_TARGET"] = f"{major}.0"
    accepted = subprocess.run(
        ["bash", str(script), str(output)],
        env=env,
        capture_output=True,
        text=True,
    )
    assert accepted.returncode == 0, accepted.stderr
    assert len(list(output.glob("*.whl"))) == 1
