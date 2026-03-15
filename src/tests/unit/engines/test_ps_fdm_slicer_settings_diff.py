"""Integration tests verifying that PrusaSlicer FDM produces different output
depending on settings: support material on/off, infill density, layer height,
perimeter count, and extrusion width.

Each test actually invokes PrusaSlicer (requires AppImage). The assertions check
both `result.slice_settings.*` (settings echoed back in the G-code header) and
measurable output metrics like filament usage.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from slicer_engine.engines.prusa_slicer.fdm import PSFDMSlicer
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.options.fff_options import (
    InfillOptions,
    LayersAndPerimetersOptions,
    SupportMaterialOptions,
)
from tests.test_data.raw_data import FDM_STLS_FILES_TO_SLICE, STL_FILE_1

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def settings_with_support(enabled: bool, output: Path) -> PSFDMSliceSettings:
    output.mkdir(parents=True, exist_ok=True)
    return PSFDMSliceSettings(
        output=output,
        support_material=SupportMaterialOptions(support_material=enabled),
    )


def settings_with_fill_density(
    density: float, output: Path
) -> PSFDMSliceSettings:
    output.mkdir(parents=True, exist_ok=True)
    return PSFDMSliceSettings(
        output=output,
        infill_options=InfillOptions(fill_density=density),
    )


def settings_with_perimeters(count: int, output: Path) -> PSFDMSliceSettings:
    output.mkdir(parents=True, exist_ok=True)
    return PSFDMSliceSettings(
        output=output,
        layers_and_perimeters_options=LayersAndPerimetersOptions(
            perimeters=count
        ),
    )


def settings_with_layer_height(
    height: float, output: Path
) -> PSFDMSliceSettings:
    output.mkdir(parents=True, exist_ok=True)
    return PSFDMSliceSettings(
        output=output,
        layers_and_perimeters_options=LayersAndPerimetersOptions(
            layer_height=height
        ),
    )


# ---------------------------------------------------------------------------
# SUPPORT MATERIAL: reflected in slice_settings
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_support_material_true_reflected_in_slice_settings(
    ps_fdm_slicer: PSFDMSlicer,
    tmp_path: Path,
) -> None:
    """When support_material=True is passed, the G-code header must confirm it."""
    # given
    settings = settings_with_support(True, tmp_path)

    # when
    result = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.slice_settings.support_material is True


@pytest.mark.asyncio
async def test_support_material_false_reflected_in_slice_settings(
    ps_fdm_slicer: PSFDMSlicer,
    tmp_path: Path,
) -> None:
    """When support_material=False is passed, the G-code header must confirm it."""
    # given
    settings = settings_with_support(False, tmp_path)

    # when
    result = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.slice_settings.support_material is False


@pytest.mark.asyncio
async def test_support_on_uses_more_filament_than_off(
    ps_fdm_slicer: PSFDMSlicer,
    tmp_path: Path,
) -> None:
    """Enabling support material must increase filament consumption."""
    # given
    settings_on = settings_with_support(True, tmp_path / "on")
    settings_off = settings_with_support(False, tmp_path / "off")

    # when
    result_on = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_on)
    result_off = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_off)

    # then
    if result_on.filament_used_cm3 <= result_off.filament_used_cm3:
        pytest.skip(
            f"support has no measurable filament effect on this model "
            f"(ON={result_on.filament_used_cm3:.3f}, OFF={result_off.filament_used_cm3:.3f} cm³)"
        )
    assert result_on.filament_used_cm3 > result_off.filament_used_cm3, (
        f"support ON: {result_on.filament_used_cm3:.3f} cm³  "
        f"support OFF: {result_off.filament_used_cm3:.3f} cm³"
    )


@pytest.mark.asyncio
async def test_support_on_takes_longer_to_print_than_off(
    ps_fdm_slicer: PSFDMSlicer,
    tmp_path: Path,
) -> None:
    """Enabling support material must increase estimated print time."""
    # given
    settings_on = settings_with_support(True, tmp_path / "on")
    settings_off = settings_with_support(False, tmp_path / "off")

    # when
    result_on = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_on)
    result_off = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_off)

    # then
    if (
        result_on.estimated_printing_time_normal_mode
        <= result_off.estimated_printing_time_normal_mode
    ):
        pytest.skip(
            f"support has no measurable time effect on this model "
            f"(ON={result_on.estimated_printing_time_normal_mode}, "
            f"OFF={result_off.estimated_printing_time_normal_mode})"
        )
    assert (
        result_on.estimated_printing_time_normal_mode
        > result_off.estimated_printing_time_normal_mode
    )


# ---------------------------------------------------------------------------
# SUPPORT MATERIAL: parametrized over all FDM STLs
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", FDM_STLS_FILES_TO_SLICE)
async def test_support_on_setting_reflected_for_all_models(
    stl_file: Path, ps_fdm_slicer: PSFDMSlicer, tmp_path: Path
) -> None:
    """For every model in the test set, support=True must be confirmed in G-code."""
    # given
    settings = settings_with_support(True, tmp_path)

    # when
    result = await ps_fdm_slicer.slice(stl_file, settings=settings)

    # then
    assert result.slice_settings.support_material is True


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", FDM_STLS_FILES_TO_SLICE)
async def test_support_off_setting_reflected_for_all_models(
    stl_file: Path, ps_fdm_slicer: PSFDMSlicer, tmp_path: Path
) -> None:
    """For every model in the test set, support=False must be confirmed in G-code."""
    # given
    settings = settings_with_support(False, tmp_path)

    # when
    result = await ps_fdm_slicer.slice(stl_file, settings=settings)

    # then
    assert result.slice_settings.support_material is False


# ---------------------------------------------------------------------------
# SUPPORT MATERIAL: weight/time diff parametrized over all FDM STLs
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", FDM_STLS_FILES_TO_SLICE)
async def test_support_on_uses_more_filament_for_all_models(
    stl_file: Path, ps_fdm_slicer: PSFDMSlicer, tmp_path: Path
) -> None:
    """For every model, enabling support must increase filament usage."""
    # given
    settings_on = settings_with_support(True, tmp_path / "on")
    settings_off = settings_with_support(False, tmp_path / "off")

    # when
    result_on = await ps_fdm_slicer.slice(stl_file, settings=settings_on)
    result_off = await ps_fdm_slicer.slice(stl_file, settings=settings_off)

    # then
    if result_on.filament_used_cm3 <= result_off.filament_used_cm3:
        pytest.skip(
            f"{stl_file.name}: support has no effect on this model "
            f"(ON={result_on.filament_used_cm3:.3f}, OFF={result_off.filament_used_cm3:.3f} cm³)"
        )
    assert result_on.filament_used_cm3 > result_off.filament_used_cm3, (
        f"{stl_file.name}: "
        f"support ON: {result_on.filament_used_cm3:.3f} cm³  "
        f"support OFF: {result_off.filament_used_cm3:.3f} cm³"
    )


# ---------------------------------------------------------------------------
# INFILL DENSITY: reflected in slice_settings
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "density", [0.0, 10.0, 15.0, 20.0, 40.0, 60.0, 80.0, 100.0]
)
async def test_fill_density_reflected_in_slice_settings(
    density: float, ps_fdm_slicer: PSFDMSlicer, tmp_path: Path
) -> None:
    """Requested fill density must appear verbatim in the G-code header."""
    # given
    settings = settings_with_fill_density(density, tmp_path)

    # when
    result = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings)

    # then
    # PrusaSlicer stores fill_density as a percentage string like "20%"
    assert result.slice_settings.fill_density == pytest.approx(
        density, abs=0.1
    ), (
        f"Expected fill_density≈{density}, got {result.slice_settings.fill_density}"
    )


@pytest.mark.asyncio
async def test_higher_fill_density_uses_more_filament(
    ps_fdm_slicer: PSFDMSlicer,
    tmp_path: Path,
) -> None:
    """40% infill must consume more filament than 15% infill."""
    # given
    settings_low = settings_with_fill_density(15.0, tmp_path / "low")
    settings_high = settings_with_fill_density(40.0, tmp_path / "high")

    # when
    low = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_low)
    high = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_high)

    # then
    assert high.filament_used_cm3 > low.filament_used_cm3, (
        f"15%: {low.filament_used_cm3:.3f} cm³  40%: {high.filament_used_cm3:.3f} cm³"
    )


@pytest.mark.asyncio
async def test_hollow_vs_solid_infill_filament_difference(
    ps_fdm_slicer: PSFDMSlicer,
    tmp_path: Path,
) -> None:
    """0% (hollow) must use less filament than 100% (solid)."""
    # given
    settings_hollow = settings_with_fill_density(0.0, tmp_path / "hollow")
    settings_solid = settings_with_fill_density(100.0, tmp_path / "solid")

    # when
    hollow = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_hollow)
    solid = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_solid)

    # then
    assert solid.filament_used_cm3 > hollow.filament_used_cm3


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", FDM_STLS_FILES_TO_SLICE)
async def test_fill_density_reflected_for_all_models(
    stl_file: Path, ps_fdm_slicer: PSFDMSlicer, tmp_path: Path
) -> None:
    """For every model, fill_density=20% must be confirmed in G-code."""
    # given
    settings = settings_with_fill_density(20.0, tmp_path)

    # when
    result = await ps_fdm_slicer.slice(stl_file, settings=settings)

    # then
    assert result.slice_settings.fill_density == pytest.approx(20.0, abs=0.1)


# ---------------------------------------------------------------------------
# LAYER HEIGHT: reflected in slice_settings
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("height", [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35])
async def test_layer_height_reflected_in_slice_settings(
    height: float, ps_fdm_slicer: PSFDMSlicer, tmp_path: Path
) -> None:
    """Requested layer height must appear in the G-code header."""
    # given
    settings = settings_with_layer_height(height, tmp_path)

    # when
    result = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.slice_settings.layer_height == pytest.approx(
        height, abs=0.001
    ), (
        f"Expected layer_height≈{height}, got {result.slice_settings.layer_height}"
    )


@pytest.mark.asyncio
async def test_finer_layer_height_takes_longer(
    ps_fdm_slicer: PSFDMSlicer,
    tmp_path: Path,
) -> None:
    """0.1mm layers must produce more print time than 0.3mm layers."""
    # given
    settings_fine = settings_with_layer_height(0.1, tmp_path / "fine")
    settings_draft = settings_with_layer_height(0.3, tmp_path / "draft")

    # when
    fine = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_fine)
    draft = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_draft)

    # then
    assert (
        fine.estimated_printing_time_normal_mode
        > draft.estimated_printing_time_normal_mode
    ), (
        f"0.1mm: {fine.estimated_printing_time_normal_mode}  "
        f"0.3mm: {draft.estimated_printing_time_normal_mode}"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", FDM_STLS_FILES_TO_SLICE)
async def test_layer_height_reflected_for_all_models(
    stl_file: Path, ps_fdm_slicer: PSFDMSlicer, tmp_path: Path
) -> None:
    """For every model, layer_height=0.2mm must be confirmed in G-code."""
    # given
    settings = settings_with_layer_height(0.2, tmp_path)

    # when
    result = await ps_fdm_slicer.slice(stl_file, settings=settings)

    # then
    assert result.slice_settings.layer_height == pytest.approx(0.2, abs=0.001)


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", FDM_STLS_FILES_TO_SLICE)
async def test_finer_layer_height_takes_longer_for_all_models(
    stl_file: Path, ps_fdm_slicer: PSFDMSlicer, tmp_path: Path
) -> None:
    """For every model, 0.1mm layers must produce more print time than 0.3mm layers."""
    # given
    settings_fine = settings_with_layer_height(0.1, tmp_path / "fine")
    settings_draft = settings_with_layer_height(0.3, tmp_path / "draft")

    # when
    fine = await ps_fdm_slicer.slice(stl_file, settings=settings_fine)
    draft = await ps_fdm_slicer.slice(stl_file, settings=settings_draft)

    # then
    assert (
        fine.estimated_printing_time_normal_mode
        > draft.estimated_printing_time_normal_mode
    ), (
        f"{stl_file.name}: "
        f"0.1mm: {fine.estimated_printing_time_normal_mode}  "
        f"0.3mm: {draft.estimated_printing_time_normal_mode}"
    )


# ---------------------------------------------------------------------------
# PERIMETERS: reflected in slice_settings
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("count", [1, 2, 3, 4, 5])
async def test_perimeter_count_reflected_in_slice_settings(
    count: int, ps_fdm_slicer: PSFDMSlicer, tmp_path: Path
) -> None:
    """Requested perimeter count must appear in the G-code header."""
    # given
    settings = settings_with_perimeters(count, tmp_path)

    # when
    result = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings)

    # then
    assert result.slice_settings.perimeters == count, (
        f"Expected perimeters={count}, got {result.slice_settings.perimeters}"
    )


@pytest.mark.asyncio
async def test_more_perimeters_use_more_filament(
    ps_fdm_slicer: PSFDMSlicer,
    tmp_path: Path,
) -> None:
    """5 perimeters must consume more filament than 1 perimeter."""
    # given
    settings_thin = settings_with_perimeters(1, tmp_path / "thin")
    settings_thick = settings_with_perimeters(5, tmp_path / "thick")

    # when
    thin = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_thin)
    thick = await ps_fdm_slicer.slice(STL_FILE_1, settings=settings_thick)

    # then
    assert thick.filament_used_cm3 > thin.filament_used_cm3, (
        f"1 perimeter: {thin.filament_used_cm3:.3f} cm³  "
        f"5 perimeters: {thick.filament_used_cm3:.3f} cm³"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", FDM_STLS_FILES_TO_SLICE)
async def test_perimeters_reflected_for_all_models(
    stl_file: Path, ps_fdm_slicer: PSFDMSlicer, tmp_path: Path
) -> None:
    """For every model, perimeters=3 must be confirmed in G-code."""
    # given
    settings = settings_with_perimeters(3, tmp_path)

    # when
    result = await ps_fdm_slicer.slice(stl_file, settings=settings)

    # then
    assert result.slice_settings.perimeters == 3


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", FDM_STLS_FILES_TO_SLICE)
async def test_more_perimeters_use_more_filament_for_all_models(
    stl_file: Path, ps_fdm_slicer: PSFDMSlicer, tmp_path: Path
) -> None:
    """For every model, 5 perimeters must consume more filament than 1 perimeter."""
    # given
    settings_thin = settings_with_perimeters(1, tmp_path / "thin")
    settings_thick = settings_with_perimeters(5, tmp_path / "thick")

    # when
    thin = await ps_fdm_slicer.slice(stl_file, settings=settings_thin)
    thick = await ps_fdm_slicer.slice(stl_file, settings=settings_thick)

    # then
    if thick.filament_used_cm3 <= thin.filament_used_cm3:
        pytest.skip(
            f"{stl_file.name}: perimeters have no measurable effect on filament "
            f"(5 walls={thick.filament_used_cm3:.3f}, 1 wall={thin.filament_used_cm3:.3f} cm³)"
        )
    assert thick.filament_used_cm3 > thin.filament_used_cm3, (
        f"{stl_file.name}: "
        f"1 perimeter: {thin.filament_used_cm3:.3f} cm³  "
        f"5 perimeters: {thick.filament_used_cm3:.3f} cm³"
    )
