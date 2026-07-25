"""Slicer versions must exist in exactly one place."""

import re
from pathlib import Path

import pytest

from slicer_engine.core import (
    KNOWN_SLICER_SHA256,
    LATEST_TESTED_SLICER_VERSIONS,
    SLICER_SPECS,
    OSFamilyEnum,
    SlicerKindEnum,
)
from slicer_engine.core.consts import orca_slicer_repo, prusa_slicer_repo

CONSTS_DIR = Path(prusa_slicer_repo.__file__).parent
VERSION_PATTERN = re.compile(r'"v?\d+\.\d+\.\d+"')


@pytest.mark.parametrize(
    ("kind", "legacy"),
    [
        (
            SlicerKindEnum.PRUSA_SLICER,
            prusa_slicer_repo.LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX,
        ),
        (
            SlicerKindEnum.ORCA_SLICER,
            orca_slicer_repo.LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX,
        ),
    ],
)
def test_legacy_constants_track_the_table(kind: SlicerKindEnum, legacy: str):
    assert legacy == LATEST_TESTED_SLICER_VERSIONS[kind]


@pytest.mark.parametrize("kind", list(SlicerKindEnum))
def test_every_tested_version_has_a_pinned_checksum(kind: SlicerKindEnum):
    assert (kind, LATEST_TESTED_SLICER_VERSIONS[kind]) in KNOWN_SLICER_SHA256


@pytest.mark.parametrize(
    ("kind", "legacy_template"),
    [
        (
            SlicerKindEnum.PRUSA_SLICER,
            prusa_slicer_repo.EXECUTABLE_PRUSA_SLICER_FILE_NAME,
        ),
        (
            SlicerKindEnum.ORCA_SLICER,
            orca_slicer_repo.EXECUTABLE_ORCA_SLICER_FILE_NAME,
        ),
    ],
)
def test_legacy_asset_template_tracks_the_spec(
    kind: SlicerKindEnum, legacy_template: str
):
    spec = SLICER_SPECS[(kind, OSFamilyEnum.LINUX)]
    assert legacy_template == spec.download_asset_template


def test_versions_are_written_down_only_once():
    """A literal version anywhere but slicers.py means a second source."""
    offenders = {
        path.name: VERSION_PATTERN.findall(path.read_text())
        for path in CONSTS_DIR.glob("*.py")
        if path.name != "slicers.py"
    }
    assert not {k: v for k, v in offenders.items() if v}
