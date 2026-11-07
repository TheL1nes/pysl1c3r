import configparser
import struct
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from zipfile import ZipFile

import pytest

from slicer_engine import OrcaSlicer, PrusaSlicer, PrusaSlicerSLA
from slicer_engine.engines.prusa_slicer.sla import PSSLASlicer
from slicer_engine.engines.prusa_slicer.sla.slicer_run_result import (
    PSSLARunResult,
)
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
    SkirtBrimRaftOptions,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.options.fff_options import (
    InfillOptions,
    LayersAndPerimetersOptions,
    SupportMaterialOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.options.sla_options import (
    MiscOptions,
    PadOptions,
    SupportsOptions,
)
from slicer_engine.utils import monitor_process
from tests.fixtures.meshes import box_triangles

__all__ = [
    "BaseTestEstimate",
    "TestOrcaEstimate",
    "TestPrusaFDMEstimate",
    "TestPrusaSLAEstimate",
    "cube",
    "model",
    "test_info_returns_geometry_for_each_input",
    "test_invalid_mesh_raises_error",
    "test_orca_totals_include_every_plate",
    "test_project_export_and_missing_destination",
    "test_prusa_sla_propagates_property_reader_failure",
    "test_slice_applies_overrides",
]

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


async def test_slice_applies_overrides(engine, model):
    if isinstance(engine, PrusaSlicer):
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
        baseline_time = baseline.estimated_printing_time_normal_mode
        overridden_time = overridden.estimated_printing_time_normal_mode
    else:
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
        baseline_time = baseline.total_estimated_time
        overridden_time = overridden.total_estimated_time
    assert overridden.total_filament_used_g is not None
    assert baseline.total_filament_used_g is not None
    assert overridden.total_filament_used_g > baseline.total_filament_used_g > 0
    assert baseline_time is not None
    assert overridden_time is not None
    assert overridden_time > baseline_time


async def test_orca_totals_include_every_plate(model, orca_slicer_settings):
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


@pytest.fixture
def cube(tmp_path: Path) -> Path:
    path = tmp_path / "box with spaces.stl"
    path.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((-2, -2, 0), (2, 2, 2))
    )
    return path


class BaseTestEstimate:
    engine_class: type
    slicer_settings_fixture: str
    volume_field: str
    time_field: str
    material_tolerance = 0.005
    time_tolerance = 1
    model_volume_tolerance = 0.02

    @pytest.fixture
    def engine(self, request):
        return self.engine_class(
            slicer_settings=request.getfixturevalue(
                self.slicer_settings_fixture
            )
        )

    @pytest.fixture
    def settings(self, cube, supports):
        raise NotImplementedError

    async def slice_totals(self, engine, cube, settings):
        sliced = await engine.slice(cube, settings=settings)
        return (
            sliced.total_filament_used_g,
            getattr(sliced, self.volume_field),
            getattr(sliced, self.time_field).total_seconds(),
        )

    @pytest.mark.parametrize("supports", [False, True])
    async def test_estimate_matches_slice_without_export(
        self, engine, cube, settings, supports
    ):
        estimate = await engine.estimate(cube, settings=settings)
        assert list(cube.parent.iterdir()) == [cube]
        grams, milliliters, seconds = await self.slice_totals(
            engine, cube, settings
        )
        assert estimate.material_g == pytest.approx(
            grams, abs=self.material_tolerance
        )
        assert estimate.material_ml == pytest.approx(
            milliliters, abs=self.material_tolerance
        )
        assert estimate.estimated_print_time.total_seconds() == pytest.approx(
            seconds, abs=self.time_tolerance
        )
        assert estimate.material_g > 0
        assert estimate.material_ml > 0
        assert estimate.model_material_ml == pytest.approx(
            0.032, abs=self.model_volume_tolerance
        )
        assert estimate.model_material_g > 0
        assert (estimate.support_material_ml > 0) == supports
        assert (estimate.support_material_g > 0) == supports
        density = estimate.material_g / estimate.material_ml
        assert estimate.model_material_g == pytest.approx(
            estimate.model_material_ml * density
        )
        assert estimate.support_material_g == pytest.approx(
            estimate.support_material_ml * density
        )


class TestPrusaFDMEstimate(BaseTestEstimate):
    engine_class = PrusaSlicer
    slicer_settings_fixture = "ps_fdm_slicer_settings"
    volume_field = "filament_used_cm3"
    time_field = "estimated_printing_time_normal_mode"

    @pytest.fixture
    def settings(self, cube, supports):
        return PSFDMSliceSettings(
            output=cube.parent,
            support_material=SupportMaterialOptions(
                raft_layers=3 if supports else 0
            ),
        )

    async def test_estimate_includes_every_input(self, engine, cube):
        second = cube.with_name("second.stl")
        second.write_bytes(cube.read_bytes())
        single = await engine.estimate(cube)
        combined = await engine.estimate(cube, second)
        assert combined.material_g == pytest.approx(single.material_g * 2)
        assert combined.material_ml == pytest.approx(single.material_ml * 2)
        assert combined.estimated_print_time == single.estimated_print_time * 2
        assert set(cube.parent.iterdir()) == {cube, second}


class TestOrcaEstimate(BaseTestEstimate):
    engine_class = OrcaSlicer
    slicer_settings_fixture = "orca_slicer_settings"
    volume_field = "total_filament_used_cm3"
    time_field = "total_estimated_time"

    @pytest.fixture
    def settings(self, cube, supports):
        return OrcaSlicerBBLSliceSettings(
            outputdir=cube.parent,
            process_options=OrcaSlicerProcessOptions(
                skirt_brim_raft=SkirtBrimRaftOptions(
                    raft_layers=3 if supports else 0
                )
            ),
        )


class TestPrusaSLAEstimate(BaseTestEstimate):
    engine_class = PrusaSlicerSLA
    slicer_settings_fixture = "ps_sla_slicer_settings"
    material_tolerance = 1e-6
    time_tolerance = 1e-6
    model_volume_tolerance = 0.002

    @pytest.fixture
    def settings(self, cube, supports, monkeypatch):
        monkeypatch.setattr(
            "slicer_engine.engines.prusa_slicer.sla.slicer.UVTools",
            Mock(
                side_effect=AssertionError(
                    "Estimate must not initialize UVTools"
                )
            ),
        )
        return PSSLASliceSettings(
            output=cube.parent,
            supports_options=SupportsOptions(supports_enable=supports),
            pad_options=PadOptions(pad_enable=False),
            misc_options=MiscOptions(
                material_density=1.3 if supports else 1.0,
                sla_archive_format="SL1",
            ),
        )

    async def slice_totals(self, engine, cube, settings):
        result = PSSLARunResult()
        await monitor_process(
            engine.slicer_settings.slicer_path,
            *(
                await engine._ps_slicer._generate_cli_args(
                    cube, settings=settings
                )
            ),
            handle_init_process=result._handle_init,
            handle_readline=result._handle_runtime,
            handle_finish_process=result._handle_finish,
        )
        with ZipFile(result.slicing_path_result) as archive:
            config = configparser.ConfigParser()
            config.read_string(
                "[print]\n" + archive.read("config.ini").decode()
            )
        milliliters = config["print"].getfloat("usedMaterial")
        return (
            milliliters * settings.misc_options.material_density,
            milliliters,
            config["print"].getfloat("printTime"),
        )
