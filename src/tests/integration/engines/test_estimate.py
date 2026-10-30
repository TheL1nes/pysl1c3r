import configparser
import struct
from pathlib import Path
from unittest.mock import Mock
from zipfile import ZipFile

import pytest

from slicer_engine import OrcaSlicer, PrusaSlicer, PrusaSlicerSLA
from slicer_engine.engines.prusa_slicer.sla.slicer_run_result import (
    PSSLARunResult,
)
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
    SkirtBrimRaftOptions,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.options.fff_options import (
    SupportMaterialOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.options.sla_options import (
    MiscOptions,
    PadOptions,
    SupportsOptions,
)
from slicer_engine.utils import monitor_process
from tests.fixtures.meshes import box_triangles

pytestmark = pytest.mark.native_slicer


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
