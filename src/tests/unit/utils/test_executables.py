from collections.abc import Callable
from pathlib import Path
from unittest.mock import Mock

import pytest

from slicer_engine.utils import executables


@pytest.mark.parametrize(
    ("variable", "resolve"),
    [
        ("ORCA_SLICER_PATH", executables.resolve_orca_slicer_path),
        ("PRUSA_SLICER_PATH", executables.resolve_prusa_slicer_path),
        ("UV_TOOLS_PATH", executables.resolve_uv_tools_path),
    ],
)
@pytest.mark.parametrize(
    "kind", ["missing", "directory", "not_executable", "valid"]
)
def test_environment_override_is_validated_before_discovery(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    variable: str,
    resolve: Callable[[], Path],
    kind: str,
) -> None:
    executable = tmp_path / "tool"
    if kind == "directory":
        executable.mkdir()
    elif kind != "missing":
        executable.touch(mode=0o755 if kind == "valid" else 0o644)
    monkeypatch.setenv(variable, str(executable))
    discovery = Mock(side_effect=AssertionError("Unexpected managed download"))
    for name in ("get_orca_slicer", "get_prusa_slicer", "get_uv_tools"):
        monkeypatch.setattr(executables, name, discovery)
    if kind == "valid":
        assert resolve() == executable
    else:
        with pytest.raises(FileNotFoundError, match=variable):
            resolve()
    discovery.assert_not_called()


@pytest.mark.parametrize(
    ("variable", "resolve", "downloader"),
    [
        (
            "ORCA_SLICER_PATH",
            executables.resolve_orca_slicer_path,
            "get_orca_slicer",
        ),
        (
            "PRUSA_SLICER_PATH",
            executables.resolve_prusa_slicer_path,
            "get_prusa_slicer",
        ),
        ("UV_TOOLS_PATH", executables.resolve_uv_tools_path, "get_uv_tools"),
    ],
)
def test_managed_fallback(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    variable: str,
    resolve: Callable[[], Path],
    downloader: str,
) -> None:
    monkeypatch.delenv(variable, raising=False)
    monkeypatch.setattr(executables.platform, "system", lambda: "Linux")
    monkeypatch.setattr(
        executables, "_LINUX_ORCA_SLICER_PATH", tmp_path / "absent"
    )
    monkeypatch.setattr(executables, "_BUNDLED_UV_TOOLS_PATHS", ())
    managed = tmp_path / "managed"
    download = Mock(return_value=managed)
    monkeypatch.setattr(executables, downloader, download)
    assert resolve() == managed
    download.assert_called_once_with()


@pytest.mark.parametrize("executable", [True, False])
def test_orca_appdir_is_authoritative(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, executable: bool
) -> None:
    launcher = tmp_path / "AppRun"
    launcher.touch(mode=0o755 if executable else 0o644)
    monkeypatch.delenv("ORCA_SLICER_PATH", raising=False)
    monkeypatch.setattr(executables.platform, "system", lambda: "Linux")
    monkeypatch.setattr(executables, "_LINUX_ORCA_SLICER_PATH", launcher)
    download = Mock(side_effect=AssertionError("Unexpected managed download"))
    monkeypatch.setattr(executables, "get_orca_slicer", download)
    if executable:
        assert executables.resolve_orca_slicer_path() == launcher
    else:
        with pytest.raises(FileNotFoundError, match="image-bundled"):
            executables.resolve_orca_slicer_path()
    download.assert_not_called()


@pytest.mark.parametrize("installed", [True, False])
def test_macos_applications(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, installed: bool
) -> None:
    launcher = tmp_path / "application"
    if installed:
        launcher.touch(mode=0o755)
    monkeypatch.delenv("ORCA_SLICER_PATH", raising=False)
    monkeypatch.delenv("PRUSA_SLICER_PATH", raising=False)
    monkeypatch.setattr(executables.platform, "system", lambda: "Darwin")
    monkeypatch.setattr(executables, "_MACOS_ORCA_SLICER_PATH", launcher)
    monkeypatch.setattr(
        executables,
        "_MACOS_PRUSA_SLICER_PATHS",
        (tmp_path / "absent", launcher),
    )
    for resolve in (
        executables.resolve_orca_slicer_path,
        executables.resolve_prusa_slicer_path,
    ):
        if installed:
            assert resolve() == launcher
        else:
            with pytest.raises(FileNotFoundError, match=str(launcher)):
                resolve()


def test_uvtools_uses_second_version_spelling_without_downloading(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    launcher = tmp_path / "UVTools-v.AppImage"
    launcher.touch(mode=0o755)
    monkeypatch.delenv("UV_TOOLS_PATH", raising=False)
    monkeypatch.setattr(executables.platform, "system", lambda: "Linux")
    monkeypatch.setattr(
        executables, "_BUNDLED_UV_TOOLS_PATHS", (tmp_path / "absent", launcher)
    )
    download = Mock(side_effect=AssertionError("Unexpected managed download"))
    monkeypatch.setattr(executables, "get_uv_tools", download)
    assert executables.resolve_uv_tools_path() == launcher
    download.assert_not_called()
