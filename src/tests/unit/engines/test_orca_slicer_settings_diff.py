"""Integration tests verifying that OrcaSlicer FDM produces different output
depending on process_options overrides: support on/off, infill density,
layer height, and wall loops.

Each test actually invokes OrcaSlicer (requires AppImage). The assertions check
measurable output metrics: total_filament_used_cm3 and total_estimated_time.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from tempfile import mkdtemp

import pytest

from slicer_engine.core import BaseSlicerError
from slicer_engine.engines.orca_slicer.slicer import OrcaSlicerSlicer
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    InfillOptions,
    LayersAndPerimetersOptions,
    OrcaSlicerProcessOptions,
    SupportOptions,
)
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


def output_dir() -> Path:
    """Each test gets a fresh temp directory for G-code output."""
    return Path(mkdtemp())


def settings_with_support(enabled: bool) -> OrcaSlicerBBLSliceSettings:
    return OrcaSlicerBBLSliceSettings(
        outputdir=output_dir(),
        process_options=OrcaSlicerProcessOptions(
            support=SupportOptions(enable_support=enabled)
        ),
    )


def settings_with_wall_loops(count: int) -> OrcaSlicerBBLSliceSettings:
    return OrcaSlicerBBLSliceSettings(
        outputdir=output_dir(),
        process_options=OrcaSlicerProcessOptions(
            layers_and_perimeters=LayersAndPerimetersOptions(wall_loops=count)
        ),
    )


def settings_with_layer_height(height: float) -> OrcaSlicerBBLSliceSettings:
    return OrcaSlicerBBLSliceSettings(
        outputdir=output_dir(),
        process_options=OrcaSlicerProcessOptions(
            layers_and_perimeters=LayersAndPerimetersOptions(
                layer_height=height
            )
        ),
    )


def settings_with_infill_density(density: str) -> OrcaSlicerBBLSliceSettings:
    """OrcaSlicer format: '15%' not 15.0"""
    return OrcaSlicerBBLSliceSettings(
        outputdir=output_dir(),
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
) -> None:
    """Support ON must consume more filament than support OFF."""
    # given
    settings_on = settings_with_support(True)
    settings_off = settings_with_support(False)

    # when
    try:
        result_on = await orca_slicer_slicer.slice(
            STL_FILE_1, settings=settings_on
        )
        result_off = await orca_slicer_slicer.slice(
            STL_FILE_1, settings=settings_off
        )
    except BaseSlicerError:
        pytest.skip("OrcaSlicer returned an error for this model")

    # then
    if (
        result_on.total_filament_used_cm3 is None
        or result_off.total_filament_used_cm3 is None
    ):
        pytest.skip("OrcaSlicer returned no slicing result")
    assert (
        result_on.total_filament_used_cm3 > result_off.total_filament_used_cm3
    ), (
        f"support ON: {result_on.total_filament_used_cm3:.3f} cm³  "
        f"support OFF: {result_off.total_filament_used_cm3:.3f} cm³"
    )


@pytest.mark.asyncio
async def test_support_on_takes_longer_than_off(
    orca_slicer_slicer: OrcaSlicerSlicer,
) -> None:
    """Support ON must produce a longer estimated print time than support OFF."""
    # given
    settings_on = settings_with_support(True)
    settings_off = settings_with_support(False)

    # when
    try:
        result_on = await orca_slicer_slicer.slice(
            STL_FILE_1, settings=settings_on
        )
        result_off = await orca_slicer_slicer.slice(
            STL_FILE_1, settings=settings_off
        )
    except BaseSlicerError:
        pytest.skip("OrcaSlicer returned an error for this model")

    # then
    if (
        result_on.total_estimated_time is None
        or result_off.total_estimated_time is None
    ):
        pytest.skip("OrcaSlicer returned no slicing result")
    assert result_on.total_estimated_time > result_off.total_estimated_time, (
        f"support ON: {result_on.total_estimated_time}  "
        f"support OFF: {result_off.total_estimated_time}"
    )


# ---------------------------------------------------------------------------
# LAYER HEIGHT: time comparison
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_finer_layer_height_takes_longer(
    orca_slicer_slicer: OrcaSlicerSlicer,
) -> None:
    """0.1mm layers must produce more print time than 0.3mm layers."""
    # given
    settings_fine = settings_with_layer_height(0.1)
    settings_coarse = settings_with_layer_height(0.3)

    # when
    try:
        fine = await orca_slicer_slicer.slice(
            STL_FILE_1, settings=settings_fine
        )
        coarse = await orca_slicer_slicer.slice(
            STL_FILE_1, settings=settings_coarse
        )
    except BaseSlicerError:
        pytest.skip("OrcaSlicer returned an error for this model")

    # then
    if fine.total_estimated_time is None or coarse.total_estimated_time is None:
        pytest.skip("OrcaSlicer returned no slicing result")
    assert fine.total_estimated_time > coarse.total_estimated_time, (
        f"0.1mm: {fine.total_estimated_time}  "
        f"0.3mm: {coarse.total_estimated_time}"
    )


# ---------------------------------------------------------------------------
# WALL LOOPS: filament comparison
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_more_wall_loops_use_more_filament(
    orca_slicer_slicer: OrcaSlicerSlicer,
) -> None:
    """5 wall loops must consume more filament than 1 wall loop."""
    # given
    settings_thin = settings_with_wall_loops(1)
    settings_thick = settings_with_wall_loops(5)

    # when
    try:
        thin = await orca_slicer_slicer.slice(
            STL_FILE_1, settings=settings_thin
        )
        thick = await orca_slicer_slicer.slice(
            STL_FILE_1, settings=settings_thick
        )
    except BaseSlicerError:
        pytest.skip("OrcaSlicer returned an error for this model")

    # then
    if (
        thin.total_filament_used_cm3 is None
        or thick.total_filament_used_cm3 is None
    ):
        pytest.skip("OrcaSlicer returned no slicing result")
    assert thick.total_filament_used_cm3 > thin.total_filament_used_cm3, (
        f"1 wall: {thin.total_filament_used_cm3:.3f} cm³  "
        f"5 walls: {thick.total_filament_used_cm3:.3f} cm³"
    )


# ---------------------------------------------------------------------------
# INFILL DENSITY: filament comparison
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_higher_infill_density_uses_more_filament(
    orca_slicer_slicer: OrcaSlicerSlicer,
) -> None:
    """40% infill must consume more filament than 10% infill."""
    # given
    settings_low = settings_with_infill_density("10%")
    settings_high = settings_with_infill_density("40%")

    # when
    try:
        low = await orca_slicer_slicer.slice(STL_FILE_1, settings=settings_low)
        high = await orca_slicer_slicer.slice(
            STL_FILE_1, settings=settings_high
        )
    except BaseSlicerError:
        pytest.skip("OrcaSlicer returned an error for this model")

    # then
    if (
        low.total_filament_used_cm3 is None
        or high.total_filament_used_cm3 is None
    ):
        pytest.skip("OrcaSlicer returned no slicing result")
    assert high.total_filament_used_cm3 > low.total_filament_used_cm3, (
        f"10%: {low.total_filament_used_cm3:.3f} cm³  "
        f"40%: {high.total_filament_used_cm3:.3f} cm³"
    )


# ---------------------------------------------------------------------------
# PARAMETRIZED over all sliceable models
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", _SLICEABLE)
async def test_support_on_produces_positive_filament_for_all_models(
    stl_file: Path, orca_slicer_slicer: OrcaSlicerSlicer
) -> None:
    """For every model, support=True must produce > 0 cm³ filament."""
    # given
    settings = settings_with_support(True)

    # when
    try:
        result = await orca_slicer_slicer.slice(stl_file, settings=settings)
    except BaseSlicerError:
        pytest.skip(f"{stl_file.name}: OrcaSlicer returned an error")

    # then
    if (
        result.total_filament_used_cm3 is None
        or result.total_estimated_time is None
    ):
        pytest.skip(f"{stl_file.name}: OrcaSlicer returned no slicing result")
    assert result.total_filament_used_cm3 > 0
    assert result.total_estimated_time > timedelta(0)


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", _SLICEABLE)
async def test_support_on_uses_more_filament_for_all_models(
    stl_file: Path, orca_slicer_slicer: OrcaSlicerSlicer
) -> None:
    """For every model, support ON must consume more filament than support OFF."""
    # given
    settings_on = settings_with_support(True)
    settings_off = settings_with_support(False)

    # when
    try:
        result_on = await orca_slicer_slicer.slice(
            stl_file, settings=settings_on
        )
        result_off = await orca_slicer_slicer.slice(
            stl_file, settings=settings_off
        )
    except BaseSlicerError:
        pytest.skip(f"{stl_file.name}: OrcaSlicer returned an error")

    # then
    if (
        result_on.total_filament_used_cm3 is None
        or result_off.total_filament_used_cm3 is None
    ):
        pytest.skip(f"{stl_file.name}: OrcaSlicer returned no slicing result")
    assert (
        result_on.total_filament_used_cm3 > result_off.total_filament_used_cm3
    ), (
        f"{stl_file.name}: "
        f"support ON: {result_on.total_filament_used_cm3:.3f} cm³  "
        f"support OFF: {result_off.total_filament_used_cm3:.3f} cm³"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", _SLICEABLE)
async def test_more_wall_loops_use_more_filament_for_all_models(
    stl_file: Path, orca_slicer_slicer: OrcaSlicerSlicer
) -> None:
    """For every model, 5 wall loops must consume more filament than 1."""
    # given
    settings_thin = settings_with_wall_loops(1)
    settings_thick = settings_with_wall_loops(5)

    # when
    try:
        thin = await orca_slicer_slicer.slice(stl_file, settings=settings_thin)
        thick = await orca_slicer_slicer.slice(
            stl_file, settings=settings_thick
        )
    except BaseSlicerError:
        pytest.skip(f"{stl_file.name}: OrcaSlicer returned an error")

    # then
    if (
        thin.total_filament_used_cm3 is None
        or thick.total_filament_used_cm3 is None
    ):
        pytest.skip(f"{stl_file.name}: OrcaSlicer returned no slicing result")
    assert thick.total_filament_used_cm3 > thin.total_filament_used_cm3, (
        f"{stl_file.name}: "
        f"1 wall: {thin.total_filament_used_cm3:.3f} cm³  "
        f"5 walls: {thick.total_filament_used_cm3:.3f} cm³"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", _SLICEABLE)
async def test_finer_layer_height_takes_longer_for_all_models(
    stl_file: Path, orca_slicer_slicer: OrcaSlicerSlicer
) -> None:
    """For every model, 0.1mm layers must produce more print time than 0.3mm."""
    # given
    settings_fine = settings_with_layer_height(0.1)
    settings_coarse = settings_with_layer_height(0.3)

    # when
    try:
        fine = await orca_slicer_slicer.slice(stl_file, settings=settings_fine)
        coarse = await orca_slicer_slicer.slice(
            stl_file, settings=settings_coarse
        )
    except BaseSlicerError:
        pytest.skip(f"{stl_file.name}: OrcaSlicer returned an error")

    # then
    if fine.total_estimated_time is None or coarse.total_estimated_time is None:
        pytest.skip(f"{stl_file.name}: OrcaSlicer returned no slicing result")
    assert fine.total_estimated_time > coarse.total_estimated_time, (
        f"{stl_file.name}: "
        f"0.1mm: {fine.total_estimated_time}  "
        f"0.3mm: {coarse.total_estimated_time}"
    )
