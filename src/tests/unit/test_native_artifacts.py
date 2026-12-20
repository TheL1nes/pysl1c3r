import os
import subprocess
import sys
import tarfile
import urllib.error
import urllib.request
import urllib.response
from email.message import Message
from importlib.machinery import EXTENSION_SUFFIXES
from importlib.metadata import distribution
from importlib.resources import files
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest

import scripts.download_native_artifacts as native_download
import scripts.native_artifacts as native_artifacts
from scripts.native_artifacts import (
    BACKENDS,
    Backend,
    download_native,
    native_artifact_exists,
    native_revision,
    pack_native,
)

__all__: list[str] = []

BINARY_PATHS: dict[Backend, str] = {
    "prusa": f"pysl1c3r/engines/prusa_slicer/prusa{EXTENSION_SUFFIXES[0]}",
    "orca": f"pysl1c3r/engines/orca_slicer/orca{EXTENSION_SUFFIXES[0]}",
    "dragonfruit": "pysl1c3r/engines/dragonfruit/bindings.so",
}
LICENSE_PATHS: dict[Backend, str] = {
    "prusa": "pysl1c3r/licenses/prusa-LICENSE",
    "orca": "pysl1c3r/licenses/orca-LICENSE",
    "dragonfruit": "pysl1c3r/licenses/dragonfruit/LICENSE",
}


@pytest.mark.parametrize("directory", ["prusa", "orca", "third-party"])
def test_distribution_contains_native_notices(directory: str) -> None:
    # given
    source = Path("src/native/licenses") / directory
    installed = files("pysl1c3r").joinpath("licenses", directory)

    # when / then
    notices = [notice for notice in source.rglob("*") if notice.is_file()]
    assert notices
    for notice in notices:
        packaged = installed.joinpath(*notice.relative_to(source).parts)
        assert packaged.read_bytes() == notice.read_bytes()


def test_distribution_contains_jpeg_notice() -> None:
    # given
    license_path = files("pysl1c3r").joinpath(
        "licenses", "third-party", "macos", "jpeg-turbo", "README.ijg"
    )

    # when
    metadata = distribution("pysl1c3r").read_text("METADATA")

    # then
    assert license_path.is_file()
    assert metadata is not None
    assert (
        "This software is based in part on the work of the Independent JPEG Group."
        in metadata
    )


@pytest.fixture
def native_wheel(tmp_path: Path) -> Path:
    wheel = tmp_path / "pysl1c3r.whl"
    with ZipFile(wheel, "w") as archive:
        for backend in BACKENDS:
            archive.writestr(BINARY_PATHS[backend], backend.encode())
            archive.writestr(LICENSE_PATHS[backend], b"license")
            if backend != "dragonfruit":
                for suffix in ("", "_nest"):
                    library = f"libpysl1c3r_{backend}{suffix}.dylib"
                    archive.writestr(
                        str(Path(BINARY_PATHS[backend]).parent / library),
                        backend.encode(),
                    )
            archive.writestr(
                str(
                    Path(BINARY_PATHS[backend]).parent
                    / ".dylibs/libprivate.dylib"
                ),
                backend.encode(),
            )
        archive.writestr("pysl1c3r/engines/lib/libexample.so.1", b"dependency")
        archive.writestr("pysl1c3r/licenses/", b"")
        archive.writestr(
            "pysl1c3r/licenses/orca/assimp/LICENSE", b"assimp license"
        )
        archive.writestr("pysl1c3r/licenses/LICENSE", b"old project license")
        archive.writestr(
            "pysl1c3r/engines/prusa_slicer/wrapper.py", "old Python"
        )
        archive.writestr("pysl1c3r/engines/prusa_slicer/prusa.pyi", "old types")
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
        ("src/native/core/orca.patch", {"orca"}),
        ("src/native/core/orca-revision.txt", {"orca"}),
        ("src/native/core/macos-dynamic-dependencies.patch", {"prusa", "orca"}),
        ("src/native/core/macos-dynamic-occt.patch", {"prusa", "orca"}),
        ("src/native/core/macos-dynamic-tbb.patch", {"prusa", "orca"}),
        ("src/native/core/isolate-occt.sh", {"prusa", "orca"}),
        ("src/native/deps/CMakeLists.txt", {"orca"}),
        ("src/native/licenses/orca/assimp/LICENSE", {"orca"}),
        ("src/native/core/prusa-revision.txt", {"prusa", "orca"}),
        ("src/native/api.hpp", {"prusa", "orca"}),
        ("src/native/dragonfruit/bindings.rs", {"dragonfruit"}),
        ("rust-toolchain.toml", {"dragonfruit"}),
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


def test_native_revision_rejects_missing_tracked_inputs(
    native_repository: Path,
) -> None:
    # given
    source = native_repository / "src/native/api.hpp"
    source.parent.mkdir(parents=True)
    source.write_text("source")
    subprocess.run(
        ["git", "add", "src/native/api.hpp"], cwd=native_repository, check=True
    )
    source.unlink()

    # when / then
    with pytest.raises(FileNotFoundError, match=r"src/native/api\.hpp"):
        native_revision(native_repository, "prusa")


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


def test_macos_native_revision_tracks_deployment_target(
    native_repository: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(
        native_artifacts.sysconfig, "get_platform", lambda: "macosx-27.0-arm64"
    )
    monkeypatch.setattr(
        native_artifacts.platform,
        "mac_ver",
        lambda: ("27.2", ("", "", ""), "arm64"),
    )
    monkeypatch.delenv("MACOSX_DEPLOYMENT_TARGET", raising=False)
    default = native_revision(native_repository, "prusa")

    # when
    monkeypatch.setenv("MACOSX_DEPLOYMENT_TARGET", "26.0")

    # then
    assert native_revision(native_repository, "prusa") != default
    monkeypatch.setenv("MACOSX_DEPLOYMENT_TARGET", "27.0")
    assert native_revision(native_repository, "prusa") == default


def test_macos_compatibility_dependencies_invalidate_cpp_artifacts(
    native_repository: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    monkeypatch.setattr(sys, "platform", "darwin")
    source = native_repository / "scripts/build_macos_dependencies.sh"
    source.parent.mkdir(parents=True)
    source.write_text("original")
    previous = {
        backend: native_revision(native_repository, backend)
        for backend in BACKENDS
    }

    # when
    source.write_text("changed")

    # then
    assert {
        backend
        for backend in BACKENDS
        if native_revision(native_repository, backend) != previous[backend]
    } == {"prusa", "orca"}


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
    if backend != "dragonfruit":
        for suffix in ("", "_nest"):
            library = f"libpysl1c3r_{backend}{suffix}.dylib"
            expected[str(Path(BINARY_PATHS[backend]).parent / library)] = (
                backend.encode()
            )
    if backend == "orca":
        expected["pysl1c3r/licenses/orca/assimp/LICENSE"] = b"assimp license"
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
        for suffix in ("", "_nest"):
            library = f"libpysl1c3r_{backend}{suffix}.dylib"
            assert (
                destination / Path(BINARY_PATHS[backend]).parent / library
            ).read_bytes() == backend.encode()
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


def test_resumable_download_extracts_all_backends(
    native_wheel: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    archives: dict[str, bytes] = {}
    for backend in BACKENDS:
        archive = tmp_path / f"{backend}.tar.gz"
        pack_native(native_wheel, archive, backend)
        archives[backend] = archive.read_bytes()
    original_urlopen = urllib.request.urlopen

    def respond(request: urllib.request.Request, timeout: int):
        if request.full_url.startswith("file:"):
            return original_urlopen(request, timeout=timeout)
        data = archives[request.full_url.rsplit("/", 1)[-1]]
        headers = Message()
        headers["ETag"] = '"v1"'
        headers["Content-Length"] = str(len(data))
        if request.get_method() == "HEAD":
            return urllib.response.addinfourl(
                BytesIO(), headers, request.full_url, 200
            )
        headers["Content-Range"] = f"bytes 0-{len(data) - 1}/{len(data)}"
        return urllib.response.addinfourl(
            BytesIO(data), headers, request.full_url, 206
        )

    monkeypatch.setattr(urllib.request, "urlopen", respond)
    monkeypatch.setattr(
        native_download,
        "artifact_request",
        lambda backend, target: urllib.request.Request(
            f"https://registry.test/{backend}"
        ),
    )
    destination = tmp_path / "combined"
    monkeypatch.setattr(sys, "argv", ["download", str(destination)])

    # when
    native_download.main()

    # then
    for backend in BACKENDS:
        assert (
            destination / BINARY_PATHS[backend]
        ).read_bytes() == backend.encode()


@pytest.mark.parametrize("status", [200, 404, 403])
def test_native_artifact_exists_checks_registry(monkeypatch, status: int):
    monkeypatch.setattr(
        "scripts.native_artifacts.artifact_request",
        lambda backend, target: urllib.request.Request(
            "https://registry.test/native.tar.gz"
        ),
    )

    def registry_response(request: urllib.request.Request, timeout: int):
        assert request.method == "HEAD"
        if status != 200:
            raise urllib.error.HTTPError(
                request.full_url, status, "error", Message(), None
            )
        return BytesIO()

    monkeypatch.setattr(urllib.request, "urlopen", registry_response)
    if status == 403:
        with pytest.raises(SystemExit) as error:
            native_artifact_exists("prusa")
        assert error.value.code == 2
    else:
        assert native_artifact_exists("prusa") is (status == 200)


@pytest.mark.parametrize("backend", BACKENDS)
def test_windows_native_wheel_can_be_cached_and_restored(
    tmp_path: Path, backend: Backend
) -> None:
    # given
    binding = f"pysl1c3r/engines/{native_artifacts.BINDINGS[backend]}.pyd"
    dll = str(Path(binding).parent / "runtime.dll")
    wheel = tmp_path / "windows.whl"
    with ZipFile(wheel, "w") as source:
        source.writestr(binding, b"binding")
        source.writestr(dll, b"dependency")
        source.writestr(str(Path(binding).parent / "wrapper.py"), b"ignored")
    archive = tmp_path / "native.tar.gz"
    output = tmp_path / "extracted"
    output.mkdir()

    # when
    pack_native(wheel, archive, backend, "windows")
    download_native(
        urllib.request.Request(archive.as_uri()), output, backend, "windows"
    )

    # then
    assert (output / binding).read_bytes() == b"binding"
    assert (output / dll).read_bytes() == b"dependency"
    assert not (output / Path(binding).parent / "wrapper.py").exists()
    with pytest.raises(ValueError, match="missing native binding"):
        pack_native(wheel, archive, backend)


@pytest.mark.parametrize(
    ("version", "release", "abi"),
    [
        ("3.12", "3.12.10", "312"),
        ("3.13", "3.13.17", "313"),
        ("3.14", "3.14.11", "314"),
    ],
)
def test_windows_python_version(version: str, release: str, abi: str) -> None:
    # given
    environment = {**os.environ, "SLICER_PYTHON_VERSION": version}

    # when
    result = subprocess.run(
        [
            "bash",
            "-c",
            'source scripts/windows/python_versions.sh; printf "%s %s" "$SLICER_PYTHON_RELEASE" "$SLICER_PYTHON_ABI"',
        ],
        env=environment,
        check=True,
        capture_output=True,
        text=True,
    )

    # then
    assert result.stdout == f"{release} {abi}"


@pytest.mark.parametrize(
    ("relative_path", "affected"),
    [
        ("src/native/windows/orca-dependencies.patch", {"orca"}),
        ("src/native/windows/toolchain.cmake", set(BACKENDS)),
        ("scripts/windows/build_dependencies.sh", {"prusa", "orca"}),
        ("scripts/windows/python_versions.sh", set(BACKENDS)),
    ],
)
def test_windows_revision_tracks_only_affected_backends(
    native_repository: Path, relative_path: str, affected: set[Backend]
) -> None:
    # given
    patch = native_repository / relative_path
    patch.parent.mkdir(parents=True)
    patch.write_text("original")
    previous = {
        backend: native_revision(native_repository, backend, "windows")
        for backend in BACKENDS
    }
    host = {
        backend: native_revision(native_repository, backend)
        for backend in BACKENDS
    }

    # when
    patch.write_text("changed")

    # then
    assert {
        backend
        for backend in BACKENDS
        if native_revision(native_repository, backend, "windows")
        != previous[backend]
    } == affected
    assert all(
        native_revision(native_repository, backend) == host[backend]
        for backend in BACKENDS
    )
    assert "-win_amd64-" in previous["orca"]
