"""Candidate generation for every supported OS.

``iter_slicer_candidates`` takes the target OS and environment as arguments, so
the Windows and macOS search orders are asserted here on whatever machine CI
happens to run — no skip markers, no ``sys.platform`` monkeypatching.
"""

from pathlib import Path

import pytest

from slicer_engine.core import OSFamilyEnum, SlicerKindEnum
from slicer_engine.utils import iter_slicer_candidates

WINDOWS_ENV = {
    "ProgramFiles": r"C:\Program Files",
    "ProgramW6432": r"C:\Program Files",
    "LOCALAPPDATA": r"C:\Users\dev\AppData\Local",
    "USERPROFILE": r"C:\Users\dev",
}
MACOS_ENV = {"HOME": "/Users/dev"}
LINUX_ENV = {"HOME": "/home/dev"}


def sources(kind: SlicerKindEnum, os_family: OSFamilyEnum, env, **kwargs):
    return [
        c.source
        for c in iter_slicer_candidates(
            kind,
            version="2.9.4",
            os_family=os_family,
            env=env,
            **kwargs,
        )
    ]


def usable_paths(kind: SlicerKindEnum, os_family: OSFamilyEnum, env, **kwargs):
    return [
        c.path
        for c in iter_slicer_candidates(
            kind,
            version="2.9.4",
            os_family=os_family,
            env=env,
            **kwargs,
        )
        if c.selectable
    ]


def test_windows_prefers_the_console_executable():
    """prusa-slicer.exe is a GUI binary that writes nothing to a pipe."""
    paths = [
        str(p)
        for p in usable_paths(
            SlicerKindEnum.PRUSA_SLICER, OSFamilyEnum.WINDOWS, WINDOWS_ENV
        )
    ]
    console = next(
        i for i, p in enumerate(paths) if "prusa-slicer-console" in p
    )
    gui = next(
        i
        for i, p in enumerate(paths)
        if p.endswith("prusa-slicer.exe") and "console" not in p
    )
    assert console < gui


def test_windows_drops_locations_whose_variable_is_unset():
    """%ProgramFiles(x86)% is absent here, so it must not become a path."""
    joined = " ".join(
        sources(SlicerKindEnum.PRUSA_SLICER, OSFamilyEnum.WINDOWS, WINDOWS_ENV)
    )
    assert "%" not in joined
    assert "ProgramFiles(x86)" not in joined


def test_orca_has_no_windows_configuration():
    """Orca on Windows is unsupported, so it yields nothing at all."""
    assert (
        sources(SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.WINDOWS, WINDOWS_ENV)
        == []
    )


@pytest.mark.parametrize(
    ("kind", "bundle"),
    [
        (SlicerKindEnum.PRUSA_SLICER, "PrusaSlicer.app"),
        (SlicerKindEnum.ORCA_SLICER, "OrcaSlicer.app"),
    ],
)
def test_macos_looks_inside_app_bundles(kind: SlicerKindEnum, bundle: str):
    paths = [str(p) for p in usable_paths(kind, OSFamilyEnum.MACOS, MACOS_ENV)]
    assert any(
        p.startswith("/Applications/")
        and bundle in p
        and "/Contents/MacOS/" in p
        for p in paths
    )


def test_macos_searches_the_prusa_drivers_bundle():
    paths = [
        str(p)
        for p in usable_paths(
            SlicerKindEnum.PRUSA_SLICER, OSFamilyEnum.MACOS, MACOS_ENV
        )
    ]
    assert any("Original Prusa Drivers" in p for p in paths)


def test_env_var_accepts_file_directory_or_bundle():
    paths = [
        str(p)
        for p in usable_paths(
            SlicerKindEnum.ORCA_SLICER,
            OSFamilyEnum.MACOS,
            {**MACOS_ENV, "SLICER_ENGINE_ORCA_SLICER_PATH": "/opt/orca"},
        )
    ]
    assert "/opt/orca" in paths  # treated as the executable itself
    assert "/opt/orca/OrcaSlicer" in paths  # ...as a directory
    assert "/opt/orca/Contents/MacOS/OrcaSlicer" in paths  # ...as a bundle


def test_env_var_is_checked_before_everything_else():
    all_sources = sources(
        SlicerKindEnum.ORCA_SLICER,
        OSFamilyEnum.MACOS,
        {**MACOS_ENV, "SLICER_ENGINE_ORCA_SLICER_PATH": "/opt/orca"},
    )
    first_env = next(
        i for i, s in enumerate(all_sources) if "SLICER_ENGINE_ORCA" in s
    )
    first_app = next(
        i for i, s in enumerate(all_sources) if s.startswith("/Applications")
    )
    assert first_env < first_app


def test_legacy_env_var_ranks_below_the_namespaced_one():
    all_sources = sources(
        SlicerKindEnum.ORCA_SLICER,
        OSFamilyEnum.MACOS,
        {
            **MACOS_ENV,
            "SLICER_ENGINE_ORCA_SLICER_PATH": "/opt/new",
            "ORCA_SLICER_PATH": "/opt/legacy",
        },
    )
    assert next(i for i, s in enumerate(all_sources) if "/opt/new" in s) < next(
        i for i, s in enumerate(all_sources) if "/opt/legacy" in s
    )


def test_bundled_binary_outranks_the_download_cache():
    all_sources = sources(
        SlicerKindEnum.PRUSA_SLICER,
        OSFamilyEnum.LINUX,
        LINUX_ENV,
        cache_dir=Path("/cache"),
        bundled_dir=Path("/bundled"),
    )
    assert all_sources.index("bundled resources/bin") < all_sources.index(
        "download cache"
    )


def test_linux_cache_candidate_is_version_specific():
    paths = [
        str(p)
        for p in usable_paths(
            SlicerKindEnum.PRUSA_SLICER,
            OSFamilyEnum.LINUX,
            LINUX_ENV,
            cache_dir=Path("/cache"),
        )
    ]
    assert "/cache/PrusaSlicer-2.9.4-x86_64.AppImage" in paths


def test_sandboxed_installs_are_reported_but_never_selected():
    """A Flatpak slicer cannot read the --datadir we pass it."""
    candidates = list(
        iter_slicer_candidates(
            SlicerKindEnum.ORCA_SLICER,
            version="v2.3.1",
            os_family=OSFamilyEnum.LINUX,
            env=LINUX_ENV,
            cache_dir=Path("/cache"),
        )
    )
    flatpak = [c for c in candidates if "Flatpak" in c.source]
    assert flatpak, "flatpak locations should still appear in the trace"
    assert all(not c.selectable for c in flatpak)


def test_macos_never_offers_an_appimage():
    paths = [
        str(p)
        for p in usable_paths(
            SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.MACOS, MACOS_ENV
        )
    ]
    assert not any(p.endswith(".AppImage") for p in paths)
