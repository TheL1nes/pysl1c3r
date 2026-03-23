"""Integration tests verifying that OrcaSlicer FDM produces different output
depending on process_options overrides: support on/off, infill density,
layer height, and wall loops.

Each test actually invokes OrcaSlicer (requires AppImage). The assertions check
measurable output metrics: total_filament_used_cm3 and total_estimated_time.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest

from slicer_engine.engines.orca_slicer.slicer import OrcaSlicerSlicer
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    InfillOptions,
    LayersAndPerimetersOptions,
    OrcaSlicerProcessOptions,
    SupportOptions,
)
from tests.helpers import require, slice_or_skip
from tests.test_data.raw_data import (
    FDM_STLS_FILES_TO_SLICE,
    ORCA_SLICER_EXCLUDED_FROM_SLICE_TEST,
    STL_FILE_1,
)

# Models that can be sliced by OrcaSlicer
_SLICEABLE = [
    f
    for f in FDM_STLS_FILES_TO_SLICE
    if f.name not in ORCA_SLICER_EXCLUDED_FROM_SLICE_TEST
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def settings_with_support(
    enabled: bool, output: Path
) -> OrcaSlicerBBLSliceSettings:
    output.mkdir(parents=True, exist_ok=True)
    return OrcaSlicerBBLSliceSettings(
        outputdir=output,
        process_options=OrcaSlicerProcessOptions(
            support=SupportOptions(enable_support=enabled)
        ),
    )


def settings_with_wall_loops(
    count: int, output: Path
) -> OrcaSlicerBBLSliceSettings:
    output.mkdir(parents=True, exist_ok=True)
    return OrcaSlicerBBLSliceSettings(
        outputdir=output,
        process_options=OrcaSlicerProcessOptions(
            layers_and_perimeters=LayersAndPerimetersOptions(wall_loops=count)
        ),
    )


def settings_with_layer_height(
    height: float, output: Path
) -> OrcaSlicerBBLSliceSettings:
    output.mkdir(parents=True, exist_ok=True)
    return OrcaSlicerBBLSliceSettings(
        outputdir=output,
        process_options=OrcaSlicerProcessOptions(
            layers_and_perimeters=LayersAndPerimetersOptions(
                layer_height=height
            )
        ),
    )


def settings_with_infill_density(
    density: str, output: Path
) -> OrcaSlicerBBLSliceSettings:
    """OrcaSlicer format: '15%' not 15.0"""
    output.mkdir(parents=True, exist_ok=True)
    return OrcaSlicerBBLSliceSettings(
        outputdir=output,
        process_options=OrcaSlicerProcessOptions(
            infill=InfillOptions(sparse_infill_density=density)
        ),
    )


# ---------------------------------------------------------------------------
# SUPPORT: filament and time comparisons
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_support_on_uses_more_filament_than_off(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """Support ON must consume more filament than support OFF."""
    # given
    settings_on = settings_with_support(True, tmp_path / "on")
    settings_off = settings_with_support(False, tmp_path / "off")

    # when
    result_on = await slice_or_skip(
        orca_slicer_slicer, STL_FILE_1, settings=settings_on
    )
    result_off = await slice_or_skip(
        orca_slicer_slicer, STL_FILE_1, settings=settings_off
    )

    # then
    on_cm3 = require(result_on.total_filament_used_cm3)
    off_cm3 = require(result_off.total_filament_used_cm3)
    assert on_cm3 > off_cm3, (
        f"support ON: {on_cm3:.3f} cm³  support OFF: {off_cm3:.3f} cm³"
    )


@pytest.mark.asyncio
async def test_support_on_takes_longer_than_off(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """Support ON must produce a longer estimated print time than support OFF."""
    # given
    settings_on = settings_with_support(True, tmp_path / "on")
    settings_off = settings_with_support(False, tmp_path / "off")

    # when
    result_on = await slice_or_skip(
        orca_slicer_slicer, STL_FILE_1, settings=settings_on
    )
    result_off = await slice_or_skip(
        orca_slicer_slicer, STL_FILE_1, settings=settings_off
    )

    # then
    on_time = require(result_on.total_estimated_time)
    off_time = require(result_off.total_estimated_time)
    assert on_time > off_time, f"support ON: {on_time}  support OFF: {off_time}"


# ---------------------------------------------------------------------------
# LAYER HEIGHT: time comparison
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_finer_layer_height_takes_longer(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """0.1mm layers must produce more print time than 0.3mm layers."""
    # given
    settings_fine = settings_with_layer_height(0.1, tmp_path / "fine")
    settings_coarse = settings_with_layer_height(0.3, tmp_path / "coarse")

    # when
    fine = await slice_or_skip(
        orca_slicer_slicer, STL_FILE_1, settings=settings_fine
    )
    coarse = await slice_or_skip(
        orca_slicer_slicer, STL_FILE_1, settings=settings_coarse
    )

    # then
    fine_time = require(fine.total_estimated_time)
    coarse_time = require(coarse.total_estimated_time)
    assert fine_time > coarse_time, f"0.1mm: {fine_time}  0.3mm: {coarse_time}"


# ---------------------------------------------------------------------------
# WALL LOOPS: filament comparison
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_more_wall_loops_use_more_filament(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """5 wall loops must consume more filament than 1 wall loop."""
    # given
    settings_thin = settings_with_wall_loops(1, tmp_path / "thin")
    settings_thick = settings_with_wall_loops(5, tmp_path / "thick")

    # when
    thin = await slice_or_skip(
        orca_slicer_slicer, STL_FILE_1, settings=settings_thin
    )
    thick = await slice_or_skip(
        orca_slicer_slicer, STL_FILE_1, settings=settings_thick
    )

    # then
    thin_cm3 = require(thin.total_filament_used_cm3)
    thick_cm3 = require(thick.total_filament_used_cm3)
    assert thick_cm3 > thin_cm3, (
        f"1 wall: {thin_cm3:.3f} cm³  5 walls: {thick_cm3:.3f} cm³"
    )


# ---------------------------------------------------------------------------
# INFILL DENSITY: filament comparison
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_higher_infill_density_uses_more_filament(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """40% infill must consume more filament than 10% infill."""
    # given
    settings_low = settings_with_infill_density("10%", tmp_path / "low")
    settings_high = settings_with_infill_density("40%", tmp_path / "high")

    # when
    low = await slice_or_skip(
        orca_slicer_slicer, STL_FILE_1, settings=settings_low
    )
    high = await slice_or_skip(
        orca_slicer_slicer, STL_FILE_1, settings=settings_high
    )

    # then
    low_cm3 = require(low.total_filament_used_cm3)
    high_cm3 = require(high.total_filament_used_cm3)
    assert high_cm3 > low_cm3, (
        f"10%: {low_cm3:.3f} cm³  40%: {high_cm3:.3f} cm³"
    )


# ---------------------------------------------------------------------------
# PARAMETRIZED over all sliceable models
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", _SLICEABLE)
async def test_support_on_produces_positive_filament_for_all_models(
    stl_file: Path, orca_slicer_slicer: OrcaSlicerSlicer, tmp_path: Path
) -> None:
    """For every model, support=True must produce > 0 cm³ filament."""
    # given
    settings = settings_with_support(True, tmp_path)

    # when
    result = await slice_or_skip(
        orca_slicer_slicer, stl_file, settings=settings, label=stl_file.name
    )

    # then
    cm3 = require(result.total_filament_used_cm3, label=stl_file.name)
    time = require(result.total_estimated_time, label=stl_file.name)
    assert cm3 > 0
    assert time > timedelta(0)


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", _SLICEABLE)
async def test_support_on_uses_more_filament_for_all_models(
    stl_file: Path, orca_slicer_slicer: OrcaSlicerSlicer, tmp_path: Path
) -> None:
    """For every model, support ON must consume more filament than support OFF."""
    # given
    settings_on = settings_with_support(True, tmp_path / "on")
    settings_off = settings_with_support(False, tmp_path / "off")

    # when
    result_on = await slice_or_skip(
        orca_slicer_slicer, stl_file, settings=settings_on, label=stl_file.name
    )
    result_off = await slice_or_skip(
        orca_slicer_slicer, stl_file, settings=settings_off, label=stl_file.name
    )

    # then
    on_cm3 = require(result_on.total_filament_used_cm3, label=stl_file.name)
    off_cm3 = require(result_off.total_filament_used_cm3, label=stl_file.name)
    assert on_cm3 > off_cm3, (
        f"{stl_file.name}: support ON: {on_cm3:.3f} cm³  support OFF: {off_cm3:.3f} cm³"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", _SLICEABLE)
async def test_more_wall_loops_use_more_filament_for_all_models(
    stl_file: Path, orca_slicer_slicer: OrcaSlicerSlicer, tmp_path: Path
) -> None:
    """For every model, 5 wall loops must consume more filament than 1."""
    # given
    settings_thin = settings_with_wall_loops(1, tmp_path / "thin")
    settings_thick = settings_with_wall_loops(5, tmp_path / "thick")

    # when
    thin = await slice_or_skip(
        orca_slicer_slicer,
        stl_file,
        settings=settings_thin,
        label=stl_file.name,
    )
    thick = await slice_or_skip(
        orca_slicer_slicer,
        stl_file,
        settings=settings_thick,
        label=stl_file.name,
    )

    # then
    thin_cm3 = require(thin.total_filament_used_cm3, label=stl_file.name)
    thick_cm3 = require(thick.total_filament_used_cm3, label=stl_file.name)
    assert thick_cm3 > thin_cm3, (
        f"{stl_file.name}: 1 wall: {thin_cm3:.3f} cm³  5 walls: {thick_cm3:.3f} cm³"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", _SLICEABLE)
async def test_finer_layer_height_takes_longer_for_all_models(
    stl_file: Path, orca_slicer_slicer: OrcaSlicerSlicer, tmp_path: Path
) -> None:
    """For every model, 0.1mm layers must produce more print time than 0.3mm."""
    # given
    settings_fine = settings_with_layer_height(0.1, tmp_path / "fine")
    settings_coarse = settings_with_layer_height(0.3, tmp_path / "coarse")

    # when
    fine = await slice_or_skip(
        orca_slicer_slicer,
        stl_file,
        settings=settings_fine,
        label=stl_file.name,
    )
    coarse = await slice_or_skip(
        orca_slicer_slicer,
        stl_file,
        settings=settings_coarse,
        label=stl_file.name,
    )

    # then
    fine_time = require(fine.total_estimated_time, label=stl_file.name)
    coarse_time = require(coarse.total_estimated_time, label=stl_file.name)
    assert fine_time > coarse_time, (
        f"{stl_file.name}: 0.1mm: {fine_time}  0.3mm: {coarse_time}"
    )
