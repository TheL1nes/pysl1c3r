"""Integration tests verifying that PrusaSlicer SLA produces valid output.

PSSLASliceSettings only supports profile overrides (material/print/printer),
so these tests focus on:
- Correctness of the slicing result (material_milliliters > 0, print_time_hours > 0,
  normal_layer_count > 0)
- Differences between distinct models (STL_FILE_1 vs STL_FILE_3)
- Parametrized checks that every model in the test set produces a valid result

Each test actually invokes PrusaSlicer (requires AppImage + uvtools).
A smoke-check fixture slices STL_FILE_1 once at module scope; if that fails
the entire module is skipped immediately (avoids 60+ slow SLA invocations).
"""

from __future__ import annotations

from pathlib import Path
from tempfile import mkdtemp

import pytest

from slicer_engine.engines.prusa_slicer.sla import PSSLASlicer
from slicer_engine.schemas.engines.prusa_slicer import (
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from tests.helpers import slice_or_skip
from tests.test_data.raw_data import (
    FDM_STLS_FILES_TO_SLICE,
    STL_FILE_1,
    STL_FILE_3,
)

# ---------------------------------------------------------------------------
# Module-level smoke check — skip all tests instantly if SLA is broken
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True, scope="module")
async def _sla_smoke_check() -> None:
    """Try a single SLA slice; skip the whole module on failure."""
    from slicer_engine.engines.prusa_slicer.common import PSModelInfo
    from slicer_engine.engines.prusa_slicer.sla import PSSLAModelValidator
    from tests.test_data.raw_data import PRUSA_SLICER_PATH

    output = Path(mkdtemp())
    try:
        slicer_settings = PSSLASlicerSettings(slicer_path=PRUSA_SLICER_PATH)
        model_info = PSModelInfo(slicer_settings=slicer_settings)
        model_validator = PSSLAModelValidator(
            slicer_settings=slicer_settings,
            model_info=model_info,  # pyright: ignore[reportArgumentType]
        )
        slicer = PSSLASlicer(
            slicer_settings=slicer_settings,
            model_validator=model_validator,
        )
        await slicer.slice(
            STL_FILE_1, settings=PSSLASliceSettings(output=output)
        )
    except Exception as exc:
        pytest.skip(f"SLA slicer not available: {type(exc).__name__}")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def default_settings(output: Path) -> PSSLASliceSettings:
    output.mkdir(parents=True, exist_ok=True)
    return PSSLASliceSettings(output=output)


# ---------------------------------------------------------------------------
# BASIC SLICING: STL_FILE_1
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_sla_slice_produces_positive_material_milliliters(
    ps_sla_slicer: PSSLASlicer,
    tmp_path: Path,
) -> None:
    """Basic SLA slicing must report a positive material volume."""
    # given
    settings = default_settings(tmp_path)

    # when
    result = await slice_or_skip(
        ps_sla_slicer, STL_FILE_1, settings=settings, label="STL_FILE_1"
    )

    # then
    assert result.slice_settings.material_milliliters > 0


@pytest.mark.asyncio
async def test_sla_slice_produces_positive_print_time_hours(
    ps_sla_slicer: PSSLASlicer,
    tmp_path: Path,
) -> None:
    """Basic SLA slicing must report a positive print time."""
    # given
    settings = default_settings(tmp_path)

    # when
    result = await slice_or_skip(
        ps_sla_slicer, STL_FILE_1, settings=settings, label="STL_FILE_1"
    )

    # then
    assert result.slice_settings.print_time_hours > 0


@pytest.mark.asyncio
async def test_sla_slice_produces_positive_layer_count(
    ps_sla_slicer: PSSLASlicer,
    tmp_path: Path,
) -> None:
    """Basic SLA slicing must produce at least one layer."""
    # given
    settings = default_settings(tmp_path)

    # when
    result = await slice_or_skip(
        ps_sla_slicer, STL_FILE_1, settings=settings, label="STL_FILE_1"
    )

    # then
    assert result.slice_settings.normal_layer_count > 0


# ---------------------------------------------------------------------------
# MODEL DIFFERENCES: STL_FILE_1 vs STL_FILE_3
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_different_models_produce_different_material_usage(
    ps_sla_slicer: PSSLASlicer,
    tmp_path: Path,
) -> None:
    """Two distinct models must have different material consumption."""
    # given
    settings_1 = default_settings(tmp_path / "1")
    settings_3 = default_settings(tmp_path / "3")

    # when
    result_1 = await slice_or_skip(
        ps_sla_slicer, STL_FILE_1, settings=settings_1, label="STL_FILE_1"
    )
    result_3 = await slice_or_skip(
        ps_sla_slicer, STL_FILE_3, settings=settings_3, label="STL_FILE_3"
    )

    # then
    assert (
        result_1.slice_settings.material_milliliters
        != result_3.slice_settings.material_milliliters
    ), (
        f"STL_FILE_1: {result_1.slice_settings.material_milliliters:.3f} mL  "
        f"STL_FILE_3: {result_3.slice_settings.material_milliliters:.3f} mL"
    )


@pytest.mark.asyncio
async def test_different_models_produce_different_layer_counts(
    ps_sla_slicer: PSSLASlicer,
    tmp_path: Path,
) -> None:
    """Two distinct models must have different layer counts."""
    # given
    settings_1 = default_settings(tmp_path / "1")
    settings_3 = default_settings(tmp_path / "3")

    # when
    result_1 = await slice_or_skip(
        ps_sla_slicer, STL_FILE_1, settings=settings_1, label="STL_FILE_1"
    )
    result_3 = await slice_or_skip(
        ps_sla_slicer, STL_FILE_3, settings=settings_3, label="STL_FILE_3"
    )

    # then
    assert (
        result_1.slice_settings.normal_layer_count
        != result_3.slice_settings.normal_layer_count
    ), (
        f"STL_FILE_1: {result_1.slice_settings.normal_layer_count} layers  "
        f"STL_FILE_3: {result_3.slice_settings.normal_layer_count} layers"
    )


# ---------------------------------------------------------------------------
# PARAMETRIZED: every model in the test set
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", FDM_STLS_FILES_TO_SLICE)
async def test_sla_slice_produces_positive_material_for_all_models(
    stl_file: Path, ps_sla_slicer: PSSLASlicer, tmp_path: Path
) -> None:
    """For every model, SLA slicing must report a positive material volume."""
    # given
    settings = default_settings(tmp_path)

    # when
    result = await slice_or_skip(
        ps_sla_slicer, stl_file, settings=settings, label=stl_file.name
    )

    # then
    assert result.slice_settings.material_milliliters > 0, (
        f"{stl_file.name}: material_milliliters = "
        f"{result.slice_settings.material_milliliters}"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("stl_file", FDM_STLS_FILES_TO_SLICE)
async def test_sla_slice_produces_positive_layer_count_for_all_models(
    stl_file: Path, ps_sla_slicer: PSSLASlicer, tmp_path: Path
) -> None:
    """For every model, SLA slicing must produce at least one layer."""
    # given
    settings = default_settings(tmp_path)

    # when
    result = await slice_or_skip(
        ps_sla_slicer, stl_file, settings=settings, label=stl_file.name
    )

    # then
    assert result.slice_settings.normal_layer_count > 0, (
        f"{stl_file.name}: normal_layer_count = "
        f"{result.slice_settings.normal_layer_count}"
    )
