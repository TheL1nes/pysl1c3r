import configparser
import struct
import zipfile
from datetime import timedelta
from pathlib import Path
from unittest.mock import Mock

import pytest

from slicer_engine import OrcaSlicer, PrusaSlicer, PrusaSlicerSLA
from slicer_engine.engines.prusa_slicer.sla import PSSLASlicer
from slicer_engine.engines.prusa_slicer.sla.slicer_run_result import (
    PSSLARunResult,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
)
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
    SkirtBrimRaftOptions,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
    PSSLASlicerSettings,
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


@pytest.mark.parametrize("raft_layers", [0, 3])
async def test_prusa_fdm_estimate_matches_native_slice(
    cube: Path, ps_fdm_slicer_settings: PSFDMSlicerSettings, raft_layers: int
):
    engine = PrusaSlicer(slicer_settings=ps_fdm_slicer_settings)
    settings = PSFDMSliceSettings(
        output=cube.parent,
        support_material=SupportMaterialOptions(raft_layers=raft_layers),
    )
    estimate = await engine.estimate(cube, settings=settings)
    assert list(cube.parent.iterdir()) == [cube]
    sliced = await engine.slice(cube, settings=settings)
    assert estimate.material_g == pytest.approx(
        sliced.total_filament_used_g, abs=0.005
    )
    assert estimate.material_ml == pytest.approx(
        sliced.filament_used_cm3, abs=0.005
    )
    assert estimate.estimated_print_time is not None
    assert estimate.estimated_print_time.total_seconds() == pytest.approx(
        sliced.estimated_printing_time_normal_mode.total_seconds(), abs=1
    )
    assert (
        estimate.model_material_ml is not None
        and estimate.model_material_ml > 0
    )
    assert estimate.model_material_ml < 0.05
    assert estimate.support_material_ml is not None
    assert (estimate.support_material_ml > 0) == bool(raft_layers)
    assert (
        estimate.model_material_g is not None and estimate.model_material_g > 0
    )
    assert estimate.support_material_g is not None
    assert (estimate.support_material_g > 0) == bool(raft_layers)


async def test_prusa_estimate_includes_every_input(
    cube: Path, ps_fdm_slicer_settings: PSFDMSlicerSettings
):
    second = cube.with_name("second.stl")
    second.write_bytes(cube.read_bytes())
    engine = PrusaSlicer(slicer_settings=ps_fdm_slicer_settings)
    single = await engine.estimate(cube)
    combined = await engine.estimate(cube, second)
    assert single.material_g is not None
    assert combined.material_g == pytest.approx(single.material_g * 2)
    assert combined.material_ml == pytest.approx(single.material_ml * 2)
    assert single.estimated_print_time is not None
    assert combined.estimated_print_time == single.estimated_print_time * 2
    assert set(cube.parent.iterdir()) == {cube, second}


@pytest.mark.parametrize(("supports", "density"), [(False, 1.0), (True, 1.3)])
async def test_prusa_sla_estimate_matches_native_archive_without_uvtools(
    cube: Path,
    ps_sla_slicer_settings: PSSLASlicerSettings,
    supports: bool,
    density: float,
    monkeypatch: pytest.MonkeyPatch,
):
    monkeypatch.setattr(
        "slicer_engine.engines.prusa_slicer.sla.slicer.UVTools",
        Mock(
            side_effect=AssertionError("Estimate must not initialize UVTools")
        ),
    )
    engine = PrusaSlicerSLA(slicer_settings=ps_sla_slicer_settings)
    settings = PSSLASliceSettings(
        output=cube.parent,
        supports_options=SupportsOptions(supports_enable=supports),
        pad_options=PadOptions(pad_enable=False),
        misc_options=MiscOptions(
            material_density=density, sla_archive_format="SL1"
        ),
    )
    estimate = await engine.estimate(cube, settings=settings)
    assert list(cube.parent.iterdir()) == [cube]
    component = engine._ps_slicer
    assert isinstance(component, PSSLASlicer)
    result = PSSLARunResult()
    await monitor_process(
        ps_sla_slicer_settings.slicer_path,
        *(await component._generate_cli_args(cube, settings=settings)),
        handle_init_process=result._handle_init,
        handle_readline=result._handle_runtime,
        handle_finish_process=result._handle_finish,
    )
    with zipfile.ZipFile(result.slicing_path_result) as archive:
        config = configparser.ConfigParser()
        config.read_string("[print]\n" + archive.read("config.ini").decode())
    assert estimate.material_ml == pytest.approx(
        config["print"].getfloat("usedMaterial"), abs=1e-6
    )
    assert estimate.estimated_print_time is not None
    assert estimate.estimated_print_time.total_seconds() == pytest.approx(
        config["print"].getfloat("printTime"), abs=1e-6
    )
    assert estimate.model_material_ml is not None
    assert estimate.model_material_ml == pytest.approx(0.032, abs=0.002)
    assert estimate.support_material_ml is not None
    assert (estimate.support_material_ml > 0) == supports
    assert estimate.material_ml == pytest.approx(
        estimate.model_material_ml + estimate.support_material_ml
    )
    assert estimate.material_g == pytest.approx(estimate.material_ml * density)
    assert estimate.support_material_g == pytest.approx(
        estimate.support_material_ml * density
    )


@pytest.mark.parametrize("raft_layers", [0, 3])
async def test_orca_estimate_matches_native_slice(
    cube: Path,
    orca_slicer_settings: OrcaSlicerBBLSlicerSettings,
    raft_layers: int,
):
    engine = OrcaSlicer(slicer_settings=orca_slicer_settings)
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=cube.parent,
        process_options=OrcaSlicerProcessOptions(
            skirt_brim_raft=SkirtBrimRaftOptions(raft_layers=raft_layers)
        ),
    )
    estimate = await engine.estimate(cube, settings=settings)
    assert list(cube.parent.iterdir()) == [cube]
    sliced = await engine.slice(cube, settings=settings)
    assert estimate.material_g == pytest.approx(
        sliced.total_filament_used_g, abs=0.005
    )
    assert estimate.material_ml == pytest.approx(
        sliced.total_filament_used_cm3, abs=0.005
    )
    assert estimate.material_g is not None and estimate.material_g > 0
    assert estimate.material_ml > 0
    assert estimate.estimated_print_time is not None
    assert estimate.estimated_print_time > timedelta(0)
    assert sliced.total_estimated_time is not None
    assert estimate.estimated_print_time.total_seconds() == pytest.approx(
        sliced.total_estimated_time.total_seconds(), abs=1
    )
    assert (
        estimate.model_material_ml is not None
        and estimate.model_material_ml > 0
    )
    assert estimate.model_material_ml < 0.05
    assert estimate.support_material_ml is not None
    assert (estimate.support_material_ml > 0) == bool(raft_layers)
    assert estimate.support_material_g is not None
    assert (estimate.support_material_g > 0) == bool(raft_layers)
