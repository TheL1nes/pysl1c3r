import pickle

import pytest

from slicer_engine.core import (
    KNOWN_SLICER_SHA256,
    LATEST_TESTED_SLICER_VERSIONS,
    SLICER_ENV_VARS,
    SLICER_SPECS,
    ArchEnum,
    BaseSlicerError,
    OSFamilyEnum,
    SlicerKindEnum,
    SlicerNotFoundError,
    UnsupportedPlatformError,
)
from slicer_engine.core.consts import orca_slicer_repo, prusa_slicer_repo
from slicer_engine.core.schema.github import GithubReleaseInfo
from slicer_engine.utils import find_slicer_binary
from slicer_engine.utils.slicer_download import _select_release

WINDOWS_ENV = {"ProgramFiles": r"C:\Program Files", "USERPROFILE": r"C:\U"}
MACOS_ENV = {"HOME": "/Users/dev"}


def paths(kind, os_family, env, **kw):
    _, checked = find_slicer_binary(
        kind, version="2.9.4", os_family=os_family, env=env, **kw
    )
    return list(checked)


def test_windows_prefers_the_console_executable():
    found = paths(
        SlicerKindEnum.PRUSA_SLICER, OSFamilyEnum.WINDOWS, WINDOWS_ENV
    )
    console = next(i for i, p in enumerate(found) if "-console.exe" in p)
    gui = next(
        i
        for i, p in enumerate(found)
        if p.endswith("prusa-slicer.exe") and "console" not in p
    )
    assert console < gui


def test_windows_drops_locations_whose_variable_is_unset():
    found = paths(
        SlicerKindEnum.PRUSA_SLICER, OSFamilyEnum.WINDOWS, WINDOWS_ENV
    )
    assert not any("%" in p for p in found)


def test_orca_has_no_windows_configuration():
    assert (
        paths(SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.WINDOWS, WINDOWS_ENV)
        == []
    )


@pytest.mark.parametrize(
    ("kind", "bundle"),
    [
        (SlicerKindEnum.PRUSA_SLICER, "PrusaSlicer.app"),
        (SlicerKindEnum.ORCA_SLICER, "OrcaSlicer.app"),
    ],
)
def test_macos_looks_inside_app_bundles(kind, bundle):
    found = paths(kind, OSFamilyEnum.MACOS, MACOS_ENV)
    assert any(bundle in p and "/Contents/MacOS/" in p for p in found)
    assert not any(p.endswith(".AppImage") for p in found)


def test_env_var_wins_and_accepts_file_or_directory():
    var = SLICER_ENV_VARS[SlicerKindEnum.ORCA_SLICER][0]
    found = paths(
        SlicerKindEnum.ORCA_SLICER,
        OSFamilyEnum.MACOS,
        {**MACOS_ENV, var: "/opt/orca"},
    )
    assert found[0] == "/opt/orca"
    assert "/opt/orca/OrcaSlicer" in found


def test_bundled_binary_outranks_the_download_cache(tmp_path):
    found = paths(
        SlicerKindEnum.PRUSA_SLICER,
        OSFamilyEnum.LINUX,
        {"HOME": "/home/dev"},
        cache_dir=tmp_path / "cache",
        bundled_dir=tmp_path / "bundled",
    )
    assert found.index(
        f"{tmp_path}/bundled/PrusaSlicer-2.9.4-x86_64.AppImage"
    ) < (found.index(f"{tmp_path}/cache/PrusaSlicer-2.9.4-x86_64.AppImage"))


def test_not_found_names_the_env_var_and_lists_what_was_checked():
    kind = SlicerKindEnum.ORCA_SLICER
    error = SlicerNotFoundError(
        kind=kind,
        os_family=OSFamilyEnum.MACOS,
        arch=ArchEnum.ARM64,
        checked=["/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer"],
        env_var=SLICER_ENV_VARS[kind][0],
        install_hint=SLICER_SPECS[(kind, OSFamilyEnum.MACOS)].install_hint,
    )
    message = str(error)
    assert isinstance(error, BaseSlicerError)
    assert error.status_code == 404
    assert "Exception from Slicer" not in message
    assert SLICER_ENV_VARS[kind][0] in message
    assert "/Applications/OrcaSlicer.app" in message


def test_orca_on_windows_explains_itself():
    message = str(
        UnsupportedPlatformError(
            kind=SlicerKindEnum.ORCA_SLICER,
            os_family=OSFamilyEnum.WINDOWS,
            reason="AttachConsole replaces the inherited pipe",
        )
    )
    assert "AttachConsole" in message


@pytest.mark.parametrize(
    ("kind", "legacy_version", "legacy_template"),
    [
        (
            SlicerKindEnum.PRUSA_SLICER,
            prusa_slicer_repo.LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX,
            prusa_slicer_repo.EXECUTABLE_PRUSA_SLICER_FILE_NAME,
        ),
        (
            SlicerKindEnum.ORCA_SLICER,
            orca_slicer_repo.LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX,
            orca_slicer_repo.EXECUTABLE_ORCA_SLICER_FILE_NAME,
        ),
    ],
)
def test_versions_have_one_source(kind, legacy_version, legacy_template):
    version = LATEST_TESTED_SLICER_VERSIONS[kind]
    assert legacy_version == version
    assert (kind, version) in KNOWN_SLICER_SHA256
    assert legacy_template == (
        SLICER_SPECS[(kind, OSFamilyEnum.LINUX)].download_asset_template
    )


def test_env_var_pointing_at_an_app_bundle_is_resolved(tmp_path):
    kind = SlicerKindEnum.ORCA_SLICER
    bundle = tmp_path / "OrcaSlicer.app" / "Contents" / "MacOS"
    bundle.mkdir(parents=True)
    exe = bundle / "OrcaSlicer"
    exe.write_text("")
    exe.chmod(0o755)
    found, _ = find_slicer_binary(
        kind,
        version="v2.3.1",
        os_family=OSFamilyEnum.MACOS,
        env={SLICER_ENV_VARS[kind][0]: str(tmp_path / "OrcaSlicer.app")},
    )
    assert found == exe


def test_latest_skips_prereleases():
    """OrcaSlicer's newest release is a rolling nightly prerelease."""
    releases = [
        GithubReleaseInfo(
            tag_name="nightly-builds",
            name="nightly",
            draft=False,
            prerelease=True,
            assets=[],
        ),
        GithubReleaseInfo(
            tag_name="v2.3.1",
            name="2.3.1",
            draft=False,
            prerelease=False,
            assets=[],
        ),
    ]
    assert _select_release(releases, "latest").tag_name == "v2.3.1"


def test_discovery_errors_survive_a_process_boundary():
    error = SlicerNotFoundError(
        kind=SlicerKindEnum.ORCA_SLICER,
        os_family=OSFamilyEnum.MACOS,
        arch=ArchEnum.ARM64,
        checked=["/nowhere"],
    )
    restored = pickle.loads(pickle.dumps(error))
    assert str(restored) == str(error)
    assert restored.status_code == 404
