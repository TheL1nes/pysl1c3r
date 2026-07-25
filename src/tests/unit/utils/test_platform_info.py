"""Platform and architecture normalisation, plus cache-directory selection.

These run identically on every OS: the helpers take the raw string or an
injected environment, so nothing here depends on the host.
"""

from pathlib import Path

import pytest

from slicer_engine.core import ArchEnum, OSFamilyEnum, user_cache_dir
from slicer_engine.core.utils.platform_info import (
    _normalise_machine,
    _normalise_platform,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("linux", OSFamilyEnum.LINUX),
        # Python 3.2 and earlier reported this; the old code special-cased it.
        ("linux2", OSFamilyEnum.LINUX),
        ("darwin", OSFamilyEnum.MACOS),
        # sys.platform is "win32" even on 64-bit Windows.
        ("win32", OSFamilyEnum.WINDOWS),
        ("cygwin", OSFamilyEnum.WINDOWS),
        ("msys", OSFamilyEnum.WINDOWS),
        ("freebsd14", None),
        ("emscripten", None),
    ],
)
def test_normalise_platform(raw: str, expected: OSFamilyEnum | None):
    assert _normalise_platform(raw) is expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("x86_64", ArchEnum.X86_64),
        ("AMD64", ArchEnum.X86_64),
        ("amd64", ArchEnum.X86_64),
        ("x64", ArchEnum.X86_64),
        ("arm64", ArchEnum.ARM64),
        ("aarch64", ArchEnum.ARM64),
        ("ARM64", ArchEnum.ARM64),
        ("i686", ArchEnum.UNKNOWN),
        ("armv7l", ArchEnum.UNKNOWN),
        ("", ArchEnum.UNKNOWN),
    ],
)
def test_normalise_machine(raw: str, expected: ArchEnum):
    assert _normalise_machine(raw) is expected


def test_explicit_cache_override_wins_on_every_os():
    for os_family in OSFamilyEnum:
        assert user_cache_dir(
            os_family=os_family,
            env={"SLICER_ENGINE_CACHE_DIR": "/custom", "HOME": "/home/u"},
        ) == Path("/custom")


def test_linux_cache_honours_xdg():
    assert user_cache_dir(
        os_family=OSFamilyEnum.LINUX,
        env={"XDG_CACHE_HOME": "/xdg", "HOME": "/home/u"},
    ) == Path("/xdg/slicer-engine")


def test_windows_cache_uses_local_app_data():
    result = user_cache_dir(
        os_family=OSFamilyEnum.WINDOWS,
        env={"LOCALAPPDATA": "/local"},
    )
    assert result.parts[-2:] == ("slicer-engine", "Cache")
    assert "local" in result.parts


def test_macos_cache_uses_library_caches():
    result = user_cache_dir(os_family=OSFamilyEnum.MACOS, env={})
    assert result.parts[-3:] == ("Library", "Caches", "slicer-engine")


def test_cache_dir_is_never_inside_the_installed_package():
    """The old code downloaded into site-packages, which may be read-only."""
    import slicer_engine

    package_root = Path(slicer_engine.__file__).parent.resolve()
    for os_family in OSFamilyEnum:
        cache = user_cache_dir(os_family=os_family, env={"HOME": "/home/u"})
        assert package_root not in cache.resolve().parents
