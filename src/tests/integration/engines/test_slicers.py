import struct
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine import OrcaSlicer, PrusaSlicer
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.options.filament_options import (
    OrcaSlicerFilamentOptions,
    TemperatureOptions,
)
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    InfillOptions as OrcaInfill,
)
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    LayersAndPerimetersOptions as OrcaLayers,
)
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
)
from slicer_engine.schemas.engines.prusa_slicer import PSFDMSliceSettings
from slicer_engine.schemas.engines.prusa_slicer.options.fff_options import (
    InfillOptions,
    LayersAndPerimetersOptions,
)
from tests.fixtures.meshes import box_triangles

pytestmark = pytest.mark.native_slicer


@pytest.fixture
def model(tmp_path: Path) -> Path:
    path = tmp_path / "box with spaces.stl"
    path.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (20, 20, 4))
    )
    return path


@pytest.fixture(params=["prusa", "orca"])
def engine(request, ps_fdm_slicer_settings, orca_slicer_settings):
    if request.param == "prusa":
        return PrusaSlicer(slicer_settings=ps_fdm_slicer_settings)
    return OrcaSlicer(slicer_settings=orca_slicer_settings)


async def test_info_returns_geometry_for_each_input(engine, model):
    second = model.with_name("second.stl")
    second.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((-1, -1, 0), (1, 1, 2))
    )
    results = {
        info.file_path: info for info in await engine.info(model, second)
    }
    assert set(results) == {model, second}
    assert results[model].volume == pytest.approx(1600)
    assert results[second].volume == pytest.approx(8)
    assert (
        results[second].min_x,
        results[second].max_x,
        results[second].size_z,
    ) == (-1, 1, 2)


async def test_invalid_mesh_raises_error(engine, tmp_path):
    broken = tmp_path / "broken.stl"
    broken.write_bytes(b"invalid STL")
    with pytest.raises(Exception, match="Loading of a model file failed"):
        await engine.slice(broken)


@pytest.mark.parametrize(
    "exporter_fixture",
    [
        "ps_fdm_project_exporter",
        "ps_sla_project_exporter",
        "orca_slicer_project_exporter",
    ],
)
async def test_project_export_and_missing_destination(
    exporter_fixture, request, model, tmp_path
):
    exporter = request.getfixturevalue(exporter_fixture)
    second = model.with_name("second.stl")
    second.write_bytes(model.read_bytes())
    output = tmp_path / "two models.3mf"
    assert (
        await exporter.export(model, second, output_file_path=output) == output
    )
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        assert any(name.endswith(".model") for name in archive.namelist())
    with pytest.raises(FileNotFoundError):
        await exporter.export(
            model, output_file_path=tmp_path / "missing" / "out.3mf"
        )


async def test_prusa_slice_applies_overrides(model, ps_fdm_slicer_settings):
    engine = PrusaSlicer(slicer_settings=ps_fdm_slicer_settings)
    baseline = await engine.slice(
        model, settings=PSFDMSliceSettings(output=model.parent)
    )
    overridden = await engine.slice(
        model,
        settings=PSFDMSliceSettings(
            output=model.parent,
            infill_options=InfillOptions(fill_density=80),
            layers_and_perimeters_options=LayersAndPerimetersOptions(
                layer_height=0.1, perimeters=5
            ),
        ),
    )
    assert overridden.slice_settings.fill_density == 80
    assert overridden.slice_settings.layer_height == 0.1
    assert overridden.slice_settings.perimeters == 5
    assert overridden.total_filament_used_g > baseline.total_filament_used_g > 0
    assert (
        overridden.estimated_printing_time_normal_mode
        > baseline.estimated_printing_time_normal_mode
    )


async def test_orca_slice_applies_overrides(model, orca_slicer_settings):
    engine = OrcaSlicer(slicer_settings=orca_slicer_settings)
    baseline = await engine.slice(
        model, settings=OrcaSlicerBBLSliceSettings(outputdir=model.parent)
    )
    overridden = await engine.slice(
        model,
        settings=OrcaSlicerBBLSliceSettings(
            outputdir=model.parent,
            process_options=OrcaSlicerProcessOptions(
                infill=OrcaInfill(sparse_infill_density="80%"),
                layers_and_perimeters=OrcaLayers(
                    layer_height=0.1, wall_loops=5
                ),
            ),
            filament_options=OrcaSlicerFilamentOptions(
                temperature=TemperatureOptions(nozzle_temperature=[230])
            ),
        ),
    )
    assert overridden.total_filament_used_g is not None
    assert baseline.total_filament_used_g is not None
    assert overridden.total_filament_used_g > baseline.total_filament_used_g > 0
    assert overridden.total_estimated_time is not None
    assert baseline.total_estimated_time is not None
    assert overridden.total_estimated_time > baseline.total_estimated_time


async def test_orca_totals_include_every_plate(model, orca_slicer_settings):
    from datetime import timedelta

    result = await OrcaSlicer(slicer_settings=orca_slicer_settings).slice(
        model, settings=OrcaSlicerBBLSliceSettings(outputdir=model.parent)
    )
    plate = result.plates[0]
    result.plates.append(plate)
    assert (
        result.total_estimated_first_layer_printing_time_normal_mode
        == plate.estimated_first_layer_printing_time_normal_mode * 2
    )
    assert result.total_model_printing_time == plate.model_printing_time * 2
    assert result.total_filament_used_mm == plate.filament_used_mm * 2
    assert result.total_filament_used_cm3 == plate.filament_used_cm3 * 2
    assert result.total_filament_cost_value == plate.filament_cost_value * 2
    assert result.total_estimated_time is not None
    assert result.total_estimated_time >= timedelta(0)
    result.plates.clear()
    assert result.total_estimated_time is None


async def test_prusa_sla_propagates_property_reader_failure(
    model, ps_sla_slicer_settings, monkeypatch
):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock, Mock

    from slicer_engine import PrusaSlicerSLA
    from slicer_engine.engines.prusa_slicer.sla import PSSLASlicer
    from slicer_engine.schemas.engines.prusa_slicer import PSSLASliceSettings
    from slicer_engine.schemas.engines.prusa_slicer.options.sla_options import (
        MiscOptions,
    )

    reader = SimpleNamespace(
        print_properties=AsyncMock(side_effect=RuntimeError("UVTools failed"))
    )
    factory = Mock(return_value=reader)
    monkeypatch.setattr(
        "slicer_engine.engines.prusa_slicer.sla.slicer.UVTools", factory
    )
    engine = PrusaSlicerSLA(slicer_settings=ps_sla_slicer_settings)
    settings = PSSLASliceSettings(
        output=model.parent, misc_options=MiscOptions(sla_archive_format="SL1")
    )
    with pytest.raises(RuntimeError, match="UVTools failed"):
        await engine.slice(model, settings=settings)
    archive = reader.print_properties.await_args.args[0]
    assert archive.is_file() and " " not in archive.name
    assert isinstance(engine._ps_slicer, PSSLASlicer)
    assert engine._ps_slicer.uvtools is reader
    factory.assert_called_once()
