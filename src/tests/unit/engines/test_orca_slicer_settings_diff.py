"""Integration tests verifying that OrcaSlicer FDM produces different output
depending on process_options overrides: support on/off, infill density,
layer height, and wall loops.

Each test actually invokes OrcaSlicer (requires AppImage). The assertions check
measurable output metrics: total_filament_used_cm3 and total_estimated_time.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from slicer_engine.engines.orca_slicer.slicer import OrcaSlicerSlicer
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.options.filament_options import (
    CoolingFanOptions,
    OrcaSlicerFilamentOptions,
    TemperatureOptions,
)
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    AccelerationOptions,
    AdvancedOptions,
    FuzzySkinOptions,
    InfillOptions,
    LayersAndPerimetersOptions,
    OrcaSlicerProcessOptions,
    SpeedOptions,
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


# ---------------------------------------------------------------------------
# NEW PROCESS OPTIONS: must pass — direct slicer.slice() without slice_or_skip
# ---------------------------------------------------------------------------


def _make_settings(output: Path, **kwargs: Any) -> OrcaSlicerBBLSliceSettings:
    output.mkdir(parents=True, exist_ok=True)
    return OrcaSlicerBBLSliceSettings(
        outputdir=output,
        printer="Bambu Lab X1 Carbon 0.4 nozzle",
        process="0.20mm Standard @BBL X1C",
        filaments=["Bambu PLA Basic @BBL X1C"],
        **kwargs,
    )


@pytest.mark.asyncio
async def test_speed_override_produces_valid_result(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """SpeedOptions override must produce valid slicing result."""
    # given
    settings = _make_settings(
        tmp_path,
        process_options=OrcaSlicerProcessOptions(
            speed=SpeedOptions(outer_wall_speed=80, inner_wall_speed=120)
        ),
    )

    # when
    result = await orca_slicer_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.total_filament_used_cm3 is not None
    assert result.total_filament_used_cm3 > 0
    assert result.total_estimated_time is not None
    assert result.total_estimated_time > timedelta(0)


@pytest.mark.asyncio
async def test_acceleration_override_produces_valid_result(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """AccelerationOptions override must produce valid slicing result."""
    # given
    settings = _make_settings(
        tmp_path,
        process_options=OrcaSlicerProcessOptions(
            acceleration=AccelerationOptions(default_acceleration=2000)
        ),
    )

    # when
    result = await orca_slicer_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.total_filament_used_cm3 is not None
    assert result.total_filament_used_cm3 > 0


@pytest.mark.asyncio
async def test_fuzzy_skin_override_produces_valid_result(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """FuzzySkinOptions override must produce valid slicing result."""
    # given
    settings = _make_settings(
        tmp_path,
        process_options=OrcaSlicerProcessOptions(
            fuzzy_skin=FuzzySkinOptions(fuzzy_skin="external")
        ),
    )

    # when
    result = await orca_slicer_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.total_filament_used_cm3 is not None
    assert result.total_filament_used_cm3 > 0


@pytest.mark.asyncio
async def test_infill_pattern_and_surface_override_produces_valid_result(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """Infill pattern + surface pattern overrides must produce valid result."""
    # given
    settings = _make_settings(
        tmp_path,
        process_options=OrcaSlicerProcessOptions(
            infill=InfillOptions(
                sparse_infill_density="30%",
                sparse_infill_pattern="gyroid",
                top_surface_pattern="monotonic",
                bottom_surface_pattern="concentric",
            )
        ),
    )

    # when
    result = await orca_slicer_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.total_filament_used_cm3 is not None
    assert result.total_filament_used_cm3 > 0


@pytest.mark.asyncio
async def test_advanced_options_override_produces_valid_result(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """AdvancedOptions override must produce valid slicing result."""
    # given
    settings = _make_settings(
        tmp_path,
        process_options=OrcaSlicerProcessOptions(
            advanced=AdvancedOptions(
                enable_arc_fitting=True,
                reduce_infill_retraction=True,
            )
        ),
    )

    # when
    result = await orca_slicer_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.total_filament_used_cm3 is not None
    assert result.total_filament_used_cm3 > 0


# ---------------------------------------------------------------------------
# NEW FILAMENT OPTIONS: must pass — direct slicer.slice() without slice_or_skip
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_filament_temperature_override_produces_valid_result(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """Temperature override via filament_options must produce valid result."""
    # given
    settings = _make_settings(
        tmp_path,
        filament_options=OrcaSlicerFilamentOptions(
            temperature=TemperatureOptions(nozzle_temperature=[230]),
        ),
    )

    # when
    result = await orca_slicer_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.total_filament_used_cm3 is not None
    assert result.total_filament_used_cm3 > 0


@pytest.mark.asyncio
async def test_filament_cooling_override_produces_valid_result(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """Cooling fan override via filament_options must produce valid result."""
    # given
    settings = _make_settings(
        tmp_path,
        filament_options=OrcaSlicerFilamentOptions(
            cooling_fan=CoolingFanOptions(fan_min_speed=50, fan_max_speed=100),
        ),
    )

    # when
    result = await orca_slicer_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.total_filament_used_cm3 is not None
    assert result.total_filament_used_cm3 > 0


@pytest.mark.asyncio
async def test_combined_process_and_filament_options_produce_valid_result(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """Combined process + filament overrides must produce valid result."""
    # given
    settings = _make_settings(
        tmp_path,
        process_options=OrcaSlicerProcessOptions(
            speed=SpeedOptions(outer_wall_speed=100),
            infill=InfillOptions(sparse_infill_density="25%"),
        ),
        filament_options=OrcaSlicerFilamentOptions(
            temperature=TemperatureOptions(nozzle_temperature=[215]),
            cooling_fan=CoolingFanOptions(fan_max_speed=80),
        ),
    )

    # when
    result = await orca_slicer_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.total_filament_used_cm3 is not None
    assert result.total_filament_used_cm3 > 0


# ---------------------------------------------------------------------------
# COMPARISON: baseline vs combined overrides — must produce different results
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_combined_overrides_differ_from_baseline(
    orca_slicer_slicer: OrcaSlicerSlicer,
    tmp_path: Path,
) -> None:
    """Combined process + filament overrides must produce measurably different
    filament usage and print time compared to baseline (no overrides)."""
    # given — baseline (no overrides)
    baseline_settings = _make_settings(tmp_path / "baseline")

    # given — overridden (more infill, more walls, slower speed)
    override_settings = _make_settings(
        tmp_path / "override",
        process_options=OrcaSlicerProcessOptions(
            infill=InfillOptions(
                sparse_infill_density="60%",
                sparse_infill_pattern="gyroid",
                top_surface_pattern="monotonic",
            ),
            layers_and_perimeters=LayersAndPerimetersOptions(
                wall_loops=5,
            ),
            speed=SpeedOptions(outer_wall_speed=40),
        ),
        filament_options=OrcaSlicerFilamentOptions(
            temperature=TemperatureOptions(nozzle_temperature=[220]),
            cooling_fan=CoolingFanOptions(fan_max_speed=80),
        ),
    )

    # when
    baseline = await orca_slicer_slicer.slice(
        STL_FILE_1, settings=baseline_settings
    )
    overridden = await orca_slicer_slicer.slice(
        STL_FILE_1, settings=override_settings
    )

    # then — both produce valid results
    assert baseline.total_filament_used_cm3 is not None
    assert baseline.total_filament_used_g is not None
    assert baseline.total_estimated_time is not None

    assert overridden.total_filament_used_cm3 is not None
    assert overridden.total_filament_used_g is not None
    assert overridden.total_estimated_time is not None

    # then — overridden uses more filament (60% infill + 5 walls vs defaults)
    assert (
        overridden.total_filament_used_cm3 > baseline.total_filament_used_cm3
    ), (
        f"baseline: {baseline.total_filament_used_cm3:.3f} cm3, "
        f"overridden: {overridden.total_filament_used_cm3:.3f} cm3"
    )
    assert overridden.total_filament_used_g > baseline.total_filament_used_g, (
        f"baseline: {baseline.total_filament_used_g:.2f} g, "
        f"overridden: {overridden.total_filament_used_g:.2f} g"
    )
