from pathlib import Path

import pytest

from slicer_engine.core import BaseSlicerError
from tests.test_data.raw_data import (
    BAD_FDM_STLS_FILES_TO_SLICE,
    FDM_STLS_FILES_TO_SLICE,
)

# Files that fail to slice due to size/geometry issues (too large for build plate, etc.)
EXCLUDED_FROM_SLICE_TEST = {
    "iPhone 15 test slice (1).stl",
    "sensor mount.stl",
    "part_model.stl",
    "Scorpion_exo_510_chinmount_v3.1.stl",
    "MODEL 3D GALERIA_.stl",
    "0105252 (1).stl",
    "Ring Light - Camera Housing.stl",
    "Dagi Dahmar 3D.stl",
    "myjnie.stl",
    "finger.stl",
    "Ring Light v2 - Camera Housing Cover v2.stl",
    "Hand+-+Minifig+Headphone+Stand.stl",
    "Dagi Dahmar 3D (1).stl",
    "0105252.stl",
    "Headband 3D Model.stl",
    "stacja budynek.stl",
    "63Tips.stl",
}

# Files that OrcaSlicer can successfully slice despite being in "bad" category
EXCLUDED_FROM_ERROR_TEST = {
    "iPhone16_Part 2.stl.stl",
    "Opel Astra H CID Frame (2).stl",
    "prison_scaled.stl",
    "Druk3D Tekstowy.stl",
    "Orb 5015 Back Cover.stl",
    "Honeycomb (1).stl",
    "Neon_Bars_TOP.stl",
    "model1.stl",
    "Orb 5015 Duct.stl",
    "Druk3D Binarny.stl",
    "Push-Pull Frame B3F-105X.stl",
    "Stratego Game Pieces.stl",
    "3D Print File.stl",
}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "file",
    [
        f
        for f in FDM_STLS_FILES_TO_SLICE
        if f.name not in EXCLUDED_FROM_SLICE_TEST
    ],
)
async def test_orca_slicer_slice(file: Path, orca_slicer_slicer):
    # given
    # when
    result = await orca_slicer_slicer.slice(file)
    # then
    assert result


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "file",
    [
        f
        for f in BAD_FDM_STLS_FILES_TO_SLICE
        if f.name not in EXCLUDED_FROM_ERROR_TEST
    ],
)
async def test_orca_slicer_slice_error(file: Path, orca_slicer_slicer):
    # given
    # when
    with pytest.raises(BaseSlicerError):
        # then
        await orca_slicer_slicer.slice(file)
