import hashlib
import inspect
import json
import lzma
import math
import struct
import subprocess
import sys
import zlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from importlib.metadata import distribution
from importlib.resources import files
from importlib.util import find_spec
from pathlib import Path
from threading import Event
from typing import Literal
from zipfile import ZipFile

import pytest
from pydantic import ValidationError

from pysl1c3r import (
    DragonfruitSlicer,
    OrcaSlicer,
    PrusaSlicer,
    PrusaSlicerSLA,
)
from pysl1c3r.core import (
    BuildPlateExceededError,
    Export3MFError,
    LayerPreviewError,
    ModelReadError,
    ModelToSmallError,
    ModelWriteError,
    SliceArchiveError,
    SupportCollisionError,
    UnsupportedCtbTimingError,
)
from pysl1c3r.engines.dragonfruit import bindings as dragonfruit_bindings
from pysl1c3r.engines.orca_slicer import orca
from pysl1c3r.engines.prusa_slicer import prusa
from pysl1c3r.schemas.engines.dragonfruit import EstimateSettings, SliceJob
from pysl1c3r.schemas.engines.dragonfruit import (
    output as dragonfruit_output,
)
from pysl1c3r.schemas.engines.dragonfruit.settings import (
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSliceSettings,
    OrcaSlicerPrusaSlicerSettings,
    OrcaSlicerPrusaSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer import output as orca_output
from pysl1c3r.schemas.engines.orca_slicer.input import (
    PrintOptions as OrcaOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.filament_options import (
    OrcaSlicerFilamentOptions,
    TemperatureOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    InfillOptions as OrcaInfill,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    LayersAndPerimetersOptions as OrcaLayers,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.transform_options import (
    TransformOptions as OrcaTransforms,
)
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer import output as prusa_output
from pysl1c3r.schemas.engines.prusa_slicer.input import (
    PrintOptions as PrusaOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options.fff_options import (
    InfillOptions,
    LayersAndPerimetersOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options.fff_options.bed_misc_options import (
    BedMiscOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options.transform_options import (
    TransformOptions as PrusaTransforms,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []

pytestmark = pytest.mark.native_slicer


@pytest.mark.parametrize("version", ["v4", "v5"])
def test_dragonfruit_ctb_uses_effective_timing_and_material(
    tmp_path: Path, version: str
):
    # given
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (3, 3, 0.4))
    )
    settings = DragonfruitSliceSettings(
        output=tmp_path,
        estimate=EstimateSettings(
            auto_supports=False,
            layer_height_mm=0.05,
            wait_before_exposure_s=0.5,
            wait_after_exposure_s=0.2,
        ),
        job=SliceJob(
            output_format=".ctb",
            format_version=version,
            source_width_px=64,
            source_height_px=64,
            width_px=64,
            height_px=64,
            build_width_mm=20,
            build_depth_mm=20,
            metadata_json=json.dumps(
                {
                    "ctb": {
                        "bottomLayerCount": 2,
                        "transitionLayerCount": 2,
                        "bottomExposureSec": 20,
                        "normalExposureSec": 4,
                    }
                }
            ),
        ),
    )

    # when
    engine = DragonfruitSlicer()
    estimate = engine.estimate(model, settings=settings)
    result = engine.slice(model, settings=settings)
    data = result.output_path.read_bytes()
    parameters = struct.unpack_from("<I", data, 84)[0]

    # then
    assert result.estimate.estimated_print_time == pytest.approx(144.8)
    assert estimate.estimated_print_time == pytest.approx(
        result.estimate.estimated_print_time
    )
    assert struct.unpack_from("<I", data, 76)[0] == 145
    assert struct.unpack_from("<f", data, parameters + 8)[0] == pytest.approx(6)
    assert struct.unpack_from("<f", data, parameters + 20)[0] == pytest.approx(
        result.estimate.material_ml
    )
    assert struct.unpack_from("<f", data, parameters + 24)[0] == pytest.approx(
        result.estimate.material_g
    )

    # CTB v2 cannot encode the requested wait after exposure.
    settings.job.format_version = "v2"
    output_mesh = tmp_path / "existing.stl"
    output_mesh.write_bytes(b"existing")
    with pytest.raises(UnsupportedCtbTimingError, match="waits after exposure"):
        engine.estimate(model, settings=settings, output_mesh=output_mesh)
    assert output_mesh.read_bytes() == b"existing"


def test_dragonfruit_info_checks_vertex_manifoldness(tmp_path: Path):
    # given
    model = tmp_path / "touching.stl"
    first = box_triangles((0, 0, 0), (1, 1, 1))
    second = box_triangles((1, 1, 1), (2, 2, 2))
    engine = DragonfruitSlicer()
    model.write_bytes(bytes(80) + struct.pack("<I", 12) + first)

    # when
    closed = engine.info(model)[0]
    model.write_bytes(bytes(80) + struct.pack("<I", 24) + first + second)
    touching = engine.info(model)[0]

    # then
    assert closed.manifold
    assert not touching.manifold
    assert closed.number_of_parts == 1
    assert touching.number_of_parts == 2


@pytest.mark.parametrize("count", [1, 2, 3])
@pytest.mark.parametrize("interleaved", [False, True])
def test_dragonfruit_info_counts_disconnected_parts(
    tmp_path: Path, count: int, interleaved: bool
) -> None:
    # given
    boxes = [
        box_triangles((3 * i, 0, 0), (3 * i + 1, 1, 1)) for i in range(count)
    ]
    if interleaved:
        triangles = b"".join(
            box[offset : offset + 50]
            for offset in range(0, len(boxes[0]), 50)
            for box in boxes
        )
    else:
        triangles = b"".join(boxes)
    model = tmp_path / "disconnected.stl"
    model.write_bytes(bytes(80) + struct.pack("<I", 12 * count) + triangles)

    # when
    info = DragonfruitSlicer().info(model)[0]

    # then
    assert info.number_of_parts == count


def test_dragonfruit_info_detects_a_pinched_connected_mesh(tmp_path: Path):
    # given
    facets = []
    for x in range(3):
        cube = box_triangles((x, 0, 0), (x + 1, 1, 1))
        for side in range(6):
            if (side == 3 and x < 2) or (side == 5 and x > 0):
                continue
            facets.extend(
                struct.iter_unpack("<12fH", cube[side * 100 : side * 100 + 100])
            )
    triangles = []
    for facet in facets:
        values = list(facet)
        for index in (3, 6, 9):
            if tuple(values[index : index + 3]) == (3, 1, 1):
                values[index : index + 3] = [0, 0, 0]
        triangles.append(struct.pack("<12fH", *values))
    model = tmp_path / "pinched.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", len(triangles)) + b"".join(triangles)
    )

    # when
    info = DragonfruitSlicer().info(model)[0]

    # then
    assert info.number_of_parts == 1
    assert not info.manifold


def test_distribution_contains_renamed_native_bindings():
    # given
    installed = distribution("pysl1c3r")

    # when
    files = installed.files

    # then
    assert files is not None
    assert all(path.parts[0] != "slicer_engine" for path in files)
    assert all(path.name not in {"V7_6_1.zip", "V8_0_1.zip"} for path in files)
    assert all(
        module.__name__.startswith("pysl1c3r.")
        for module in (prusa, orca, dragonfruit_bindings)
    )


@pytest.mark.skipif(
    sys.platform != "linux", reason="readelf inspects Linux ELF libraries."
)
@pytest.mark.parametrize("engine", ["prusa", "orca"])
def test_linux_native_dependencies_are_dynamic(engine: str):
    # given
    spec = find_spec(f"pysl1c3r.engines.{engine}_slicer.{engine}")
    assert spec is not None and spec.origin is not None
    binding = Path(spec.origin)
    core = binding.parent / f"libpysl1c3r_{engine}.so"

    # when
    dependencies = subprocess.check_output(
        ["readelf", "-d", str(core)], text=True
    )

    # then
    assert f"libpysl1c3r_{engine}_nest.so" in dependencies
    assert (binding.parent / f"libpysl1c3r_{engine}_nest.so").is_file()
    if engine == "orca":
        assert "libTKernel.so" in dependencies
        assert "libTKDESTEP.so" in dependencies


@pytest.mark.skipif(
    sys.platform != "darwin", reason="otool inspects macOS Mach-O libraries."
)
@pytest.mark.parametrize("engine", ["prusa", "orca"])
def test_macos_native_dependencies_are_dynamic(engine: str):
    # given
    spec = find_spec(f"pysl1c3r.engines.{engine}_slicer.{engine}")
    assert spec is not None and spec.origin is not None
    binding = Path(spec.origin)
    native_library = binding.parent / f"libpysl1c3r_{engine}.dylib"

    # when
    dependencies = subprocess.check_output(
        ["otool", "-L", str(native_library)], text=True
    )
    symbols = subprocess.check_output(["nm", str(native_library)], text=True)

    # then
    step_library = "TKSTEP" if engine == "prusa" else "TKDESTEP"
    libraries = (
        "gmp",
        "mpfr",
        "nlopt",
        "TKernel",
        "tbb",
        "tbbmalloc",
        step_library,
    )
    if engine == "orca":
        libraries += ("noise",)
    nest_name = f"libpysl1c3r_{engine}_nest.dylib"
    assert f"@loader_path/{nest_name}" in dependencies
    nest_dependencies = subprocess.check_output(
        ["otool", "-L", str(binding.parent / nest_name)], text=True
    )
    for library in ("tbb", "tbbmalloc"):
        assert any(
            "@loader_path/" in line and f"/lib{library}." in line
            for line in nest_dependencies.splitlines()
        )
    for library in libraries:
        assert any(
            "@loader_path/" in line and f"/lib{library}." in line
            for line in dependencies.splitlines()
        )
    for line in symbols.splitlines():
        parts = line.split()
        if len(parts) >= 3:
            assert not parts[-1].startswith(
                (
                    "___gmp",
                    "_mpfr_",
                    "_nlopt_",
                    "__ZN5noise15GradientNoise3D",
                    "__ZN5noise6module11RidgedMulti",
                )
            )
            assert "libnest2d" not in parts[-1]


@pytest.mark.skipif(
    sys.platform != "darwin", reason="These sources accompany macOS libraries."
)
@pytest.mark.parametrize(
    ("name", "sha256"),
    [
        (
            "gmp-6.2.1.tar.bz2",
            "eae9326beb4158c386e39a356818031bd28f3124cf915f8c5b1dc4c7a36b4d7c",
        ),
        (
            "mpfr-4.2.1.tar.bz2",
            "b9df93635b20e4089c29623b19420c4ac848a1b29df1cfd59f26cab0d2666aa0",
        ),
        (
            "nlopt-2.5.0.tar.gz",
            "c6dd7a5701fff8ad5ebb45a3dc8e757e61d52658de3918e38bab233e7fd3b4ae",
        ),
        (
            "libnoise-1.0.zip",
            "96ffd6cc47898dd8147aab53d7d1b1911b507d9dbaecd5613ca2649468afd8b6",
        ),
    ],
)
def test_macos_dependency_sources_are_packaged(name: str, sha256: str):
    # given
    source = files("pysl1c3r").joinpath("sources", "macos", name)

    # when / then
    assert hashlib.sha256(source.read_bytes()).hexdigest() == sha256


@pytest.mark.parametrize("supports", [False, True])
def test_dragonfruit_estimate_matches_analytic_box(tmp_path, supports):
    # given
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (1, 1, 2))
    )
    settings = DragonfruitSlicerSettings(
        auto_supports=supports,
        object_elevation_mm=5,
        support_base_height_mm=0.8,
        support_head_height_mm=1,
        support_base_diameter_mm=3,
        support_pillar_diameter_mm=1,
        support_tip_diameter_mm=0.4,
        layer_height_mm=0.05,
        material_density_g_ml=1.13,
        exposure_time_s=2,
        bottom_exposure_time_s=30,
        bottom_layer_count=5,
        lift_distance_mm=8,
        lift_speed_mm_min=360,
        retract_speed_mm_min=360,
        wait_before_exposure_s=0.5,
        wait_after_exposure_s=1.25,
    )

    # when
    result = DragonfruitSlicer(slicer_settings=settings).estimate(model)
    layers = 140 if supports else 40
    support_mm3 = (
        math.pi
        * (
            0.8 / 3 * (1.5**2 + 1.5 * 0.5 + 0.5**2)
            + 3.2 * 0.5**2
            + (0.5**2 + 0.5 * 0.2 + 0.2**2) / 3
        )
        if supports
        else 0
    )
    total_ml = (2 + support_mm3) / 1000
    expected_time = (
        5 * 30 + (layers - 5) * 2 + layers * (8 / 360 * 60 * 2 + 0.5 + 1.25)
    )

    # then
    assert result.layers == layers
    assert result.support_count == int(supports)
    assert result.model_material_ml == pytest.approx(0.002)
    assert result.support_material_ml == pytest.approx(support_mm3 / 1000)
    assert result.material_ml == pytest.approx(total_ml)
    assert result.material_g == pytest.approx(total_ml * 1.13)
    assert result.estimated_print_time == pytest.approx(expected_time)
    assert isinstance(result.calculation_time, float)
    assert result.output_mesh is None
    assert set(tmp_path.iterdir()) == {model}


def test_core_one_prusament_profiles(model: Path, tmp_path: Path) -> None:
    # given
    settings = PSFDMSliceSettings(
        output=tmp_path,
        printer_profile="Prusa CORE One 0.4 nozzle",
        print_profile="0.20mm SPEED @COREONE 0.4",
        material_profile="Prusament PLA @COREONE",
    )
    # when
    result = PrusaSlicer().slice(model, settings=settings)
    # then
    assert result.settings.bed_shape == [(0, 0), (250, 0), (250, 220), (0, 220)]
    assert result.settings.max_print_height == 270
    assert result.settings.nozzle_diameter == [0.4]
    assert result.settings.filament_density == [1.24]
    assert result.settings.temperature == [225]
    assert result.settings.bed_temperature == [60]
    assert result.settings.filament_spool_weight == [278]
    assert result.settings.filament_unloading_speed == [40]
    assert result.settings.layer_height == 0.2
    assert result.settings.fill_pattern == "grid"
    assert result.settings.support_material is True
    assert result.settings.support_material_auto is False


def test_orca_core_one_prusament_profiles(model: Path, tmp_path: Path) -> None:
    # given
    settings = OrcaSlicerPrusaSlicerSettings(
        printer="Prusa CORE One 0.4 nozzle",
        process="0.20mm SPEED @CORE One 0.4",
        filaments=["Prusament PLA @CORE One"],
    )
    # when
    result = OrcaSlicer(slicer_settings=settings).slice(
        model, settings=OrcaSlicerPrusaSliceSettings(outputdir=tmp_path)
    )
    # then
    assert result.settings.printable_area == [
        (0, 0),
        (250, 0),
        (250, 220),
        (0, 220),
    ]
    assert result.settings.printable_height == 270
    assert result.settings.nozzle_diameter == [0.4]
    assert result.settings.filament_density == [1.24]
    assert result.settings.nozzle_temperature == [225]
    assert result.settings.hot_plate_temp == [60]
    assert result.settings.layer_height == 0.2
    assert result.settings.sparse_infill_pattern == "crosshatch"
    assert result.settings.support_threshold_angle == 35


def test_orca_slices_with_perlin_fuzzy_skin(
    model: Path, tmp_path: Path
) -> None:
    # given
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        options=OrcaOptions(
            fuzzy_skin="external", fuzzy_skin_noise_type="perlin"
        ),
    )

    # when
    result = OrcaSlicer().slice(model, settings=settings)

    # then
    assert result.settings.fuzzy_skin_noise_type == "perlin"
    assert "G1 " in result.output_path.read_text()


def test_orca_core_one_support_estimate() -> None:
    # given
    model = (
        Path(__file__).parents[2]
        / "test_data/raw_data/fdm_stls/75mm_frances (1).stl"
    )
    slicer = OrcaSlicer(
        slicer_settings=OrcaSlicerPrusaSlicerSettings(
            printer="Prusa CORE One 0.4 nozzle",
            process="0.20mm SPEED @CORE One 0.4",
            filaments=["Prusament PLA @CORE One"],
            threads=1,
        )
    )

    # when
    estimate = slicer.estimate(
        model,
        settings=OrcaSlicerPrusaSliceSettings(
            options=OrcaOptions(enable_support=True)
        ),
    )
    old_estimate = slicer.estimate(
        model,
        settings=OrcaSlicerPrusaSliceSettings(
            options=OrcaOptions(enable_support=True, support_threshold_angle=40)
        ),
    )

    # then
    assert estimate.support_material_g == pytest.approx(2.6626, rel=0.001)
    assert old_estimate.support_material_g - estimate.support_material_g > 0.005


@dataclass
class Case:
    engine: PrusaSlicer | PrusaSlicerSLA | OrcaSlicer | DragonfruitSlicer
    settings: (
        PSFDMSliceSettings
        | PSSLASliceSettings
        | OrcaSlicerBBLSliceSettings
        | DragonfruitSliceSettings
    )


@pytest.fixture(params=["prusa-fdm", "orca-fdm", "prusa-sla", "dragonfruit"])
def case(request, tmp_path):
    if request.param == "prusa-fdm":
        return Case(
            PrusaSlicer(),
            PSFDMSliceSettings(
                output=tmp_path,
                bed_misc_options=BedMiscOptions(
                    bed_shape="0x0,100x0,100x100,0x100"
                ),
                options=PrusaOptions(layer_height=0.25, binary_gcode=False),
            ),
        )
    if request.param == "orca-fdm":
        return Case(
            OrcaSlicer(),
            OrcaSlicerBBLSliceSettings(
                outputdir=tmp_path, options=OrcaOptions(layer_height=0.25)
            ),
        )
    if request.param == "prusa-sla":
        return Case(
            PrusaSlicerSLA(),
            PSSLASliceSettings(
                output=tmp_path,
                options=PrusaOptions(
                    layer_height=0.25,
                    initial_layer_height=0.25,
                    display_pixels_x=128,
                    display_pixels_y=128,
                    hollowing_enable=False,
                    pad_enable=False,
                    supports_enable=False,
                    sla_archive_format="SL1",
                ),
            ),
        )

    settings = DragonfruitSlicerSettings(
        auto_supports=False, layer_height_mm=0.25
    )
    return Case(
        DragonfruitSlicer(slicer_settings=settings),
        DragonfruitSliceSettings(
            output=tmp_path,
            job=SliceJob(
                source_width_px=128,
                source_height_px=128,
                width_px=128,
                height_px=128,
            ),
        ),
    )


@pytest.fixture
def model(tmp_path):
    file = tmp_path / "elevated model with spaces.stl"
    file.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((-2, -2, 5), (2, 2, 7))
    )
    return file


def test_orca_extruder_printable_area_roundtrip(model, tmp_path):
    # given
    areas = [[[0, 0], [200, 0], [200, 200], [0, 200]], []]

    # when
    result = orca.run(
        [str(model)],
        json.dumps(
            {
                "extruder_printable_area": areas,
                "layer_change_gcode": "G92 E0",
                "filament_density": [1.24],
            }
        ),
        [],
        "{}",
        "fdm",
        str(tmp_path / "output.gcode"),
        "",
        1,
        False,
    )

    # then
    assert json.loads(result.settings_json)["extruder_printable_area"] == areas


def test_orca_converts_legacy_setting(model, tmp_path):
    # given
    options = {
        "wipe_tower_width": 77,
        "solid_infill_filament": 1,
        "layer_change_gcode": "G92 E0",
        "filament_density": [1.24],
    }

    # when
    result = orca.run(
        [str(model)],
        json.dumps(options),
        [],
        "{}",
        "fdm",
        str(tmp_path / "output.gcode"),
        "",
        1,
        False,
    )

    # then
    result_settings = json.loads(result.settings_json)
    assert result_settings["prime_tower_width"] == 77
    assert result_settings["internal_solid_filament_id"] == 0


@pytest.fixture
def native_output_contract(case, monkeypatch):
    if isinstance(case.engine, DragonfruitSlicer):
        native_info = dragonfruit_bindings.info
        native_estimate = dragonfruit_bindings.estimate

        def validate_dragonfruit_info(*args):
            result = native_info(*args)
            dragonfruit_output.ModelInfo.model_validate_json(result)
            return result

        def validate_estimate(*args):
            result = native_estimate(*args)
            dragonfruit_output.Estimate.model_validate_json(result)
            return result

        monkeypatch.setattr(
            dragonfruit_bindings, "info", validate_dragonfruit_info
        )
        monkeypatch.setattr(dragonfruit_bindings, "estimate", validate_estimate)
    else:
        binding = orca if isinstance(case.engine, OrcaSlicer) else prusa
        output_schema = (
            orca_output if isinstance(case.engine, OrcaSlicer) else prusa_output
        )
        native_info = binding.info
        native_run = binding.run

        def validate_info(*args):
            result = native_info(*args)
            output_schema.ModelInfo.model_validate(result)
            return result

        def validate_run(*args):
            result = native_run(*args)
            output_schema.Result.model_validate(result)
            return result

        monkeypatch.setattr(binding, "info", validate_info)
        monkeypatch.setattr(binding, "run", validate_run)


def test_native_lifecycle_without_subprocess(
    case, model, tmp_path, monkeypatch, native_output_contract
):
    def reject_process(*args, **kwargs):
        raise AssertionError("The native API must not start a subprocess")

    monkeypatch.setattr("subprocess.Popen", reject_process)
    assert all(
        not inspect.iscoroutinefunction(getattr(case.engine, name))
        for name in ("info", "estimate", "slice", "export_project")
    )
    geometry = case.engine.info(model)[0]
    assert geometry.volume == pytest.approx(32, rel=1e-6)
    assert geometry.min_z == 5
    before = set(tmp_path.iterdir())
    settings = case.settings
    estimate = case.engine.estimate(model, settings=settings)
    assert set(tmp_path.iterdir()) == before
    assert estimate.material_g > 0
    assert estimate.estimated_print_time > 0
    assert isinstance(
        estimate.model_dump(mode="json")["estimated_print_time"], float
    )
    assert estimate.support_material_g == 0
    with pytest.raises(ValueError, match="3MF"):
        case.engine.export_project(
            model, output_file_path=tmp_path / "invalid.stl"
        )
    sliced = case.engine.slice(model, settings=case.settings)
    assert sliced.output_path.stat().st_size > 100
    assert sliced.estimate.material_g == pytest.approx(
        estimate.material_g, rel=1e-6
    )
    assert sliced.estimate.estimated_print_time == pytest.approx(
        estimate.estimated_print_time, rel=1e-3, abs=0.01
    )
    if isinstance(case.engine, PrusaSlicer | PrusaSlicerSLA | OrcaSlicer):
        assert isinstance(
            sliced.model_dump(mode="json")["calculation_time"], float
        )
        expected_options = (
            OrcaOptions if isinstance(case.engine, OrcaSlicer) else PrusaOptions
        )
        assert isinstance(sliced.settings, expected_options)
        assert sliced.settings.layer_height == 0.25
        assert not isinstance(sliced.settings, dict)
        if isinstance(sliced.settings, PrusaOptions):
            assert all(
                isinstance(value, bool) for value in sliced.settings.cooling
            )
            assert all(
                isinstance(point, tuple) for point in sliced.settings.bed_shape
            )
            if not isinstance(case.engine, PrusaSlicerSLA):
                assert sliced.settings.bed_shape == [
                    (0, 0),
                    (100, 0),
                    (100, 100),
                    (0, 100),
                ]
        with pytest.raises(ValidationError):
            expected_options.model_validate({"layer_height": "invalid"})
    if sliced.output_path.suffix == ".gcode":
        assert "G1 " in sliced.output_path.read_text()
    elif sliced.output_path.suffix == ".sl1":
        with ZipFile(sliced.output_path) as archive:
            assert any(name.endswith(".png") for name in archive.namelist())
    else:
        assert isinstance(case.engine, DragonfruitSlicer)
        assert isinstance(
            sliced.model_dump(mode="json")["estimate"]["calculation_time"],
            float,
        )
        assert isinstance(
            estimate.model_dump(mode="json")["calculation_time"], float
        )
        previews = case.engine.preview_layers(sliced.output_path, range(1, 3))
        assert all(data.startswith(b"\x89PNG") for data in previews.values())
        native_previews = dragonfruit_bindings.preview_layers(
            sliced.output_path, [1, 2]
        )
        assert all(isinstance(data, bytes) for data in native_previews)
        png = previews[1]
        width, height, bit_depth, color = struct.unpack(">IIBB", png[16:26])
        assert (width, height, bit_depth, color) == (128, 128, 8, 0)
        compressed = bytearray()
        offset = 8
        while offset < len(png):
            size = struct.unpack(">I", png[offset : offset + 4])[0]
            if png[offset + 4 : offset + 8] == b"IDAT":
                compressed.extend(png[offset + 8 : offset + 8 + size])
            offset += size + 12
        pixels = zlib.decompress(compressed)
        assert len(pixels) == (width + 1) * height
        assert any(value for i, value in enumerate(pixels) if i % (width + 1))
        thicker = case.engine.slice(
            model,
            settings=case.settings.model_copy(
                update={
                    "job": case.settings.job.model_copy(
                        update={"layer_height_mm": 0.5}
                    )
                }
            ),
        )
        assert thicker.settings.layer_height_mm == 0.5
        assert thicker.estimate.layers * 2 == sliced.estimate.layers
        assert thicker.estimate.material_g == sliced.estimate.material_g
    project = case.engine.export_project(
        model, output_file_path=tmp_path / "project.3mf"
    )
    with ZipFile(project) as archive:
        mesh = archive.read("3D/3dmodel.model")
        assert b"<triangle " in mesh
    if not isinstance(case.engine, DragonfruitSlicer):
        assert case.engine.info(project)[0].volume == pytest.approx(
            32, rel=1e-6
        )
    with pytest.raises(FileNotFoundError):
        case.engine.export_project(
            model, output_file_path=tmp_path / "missing" / "out.3mf"
        )


def test_multiple_input_files_preserve_model_material(case, model, tmp_path):
    if isinstance(case.settings, PSFDMSliceSettings | PSSLASliceSettings):
        case.settings.transform_options = PrusaTransforms(merge=True)
    elif isinstance(case.settings, OrcaSlicerBBLSliceSettings):
        case.settings.transform_options = OrcaTransforms(arrange=1)
    settings = case.settings
    single = case.engine.estimate(model, settings=settings)
    second = tmp_path / "second.stl"
    second.write_bytes(model.read_bytes())
    multiple = case.engine.estimate(model, second, settings=settings)
    assert multiple.model_material_g == pytest.approx(
        2 * single.model_material_g, rel=0.05
    )


def test_failure_does_not_poison_native_engine(case, model, tmp_path):
    settings = case.settings
    with pytest.raises(FileNotFoundError):
        case.engine.estimate(tmp_path / "missing.stl", settings=settings)
    with pytest.raises(ValueError):
        case.engine.estimate(settings=settings)
    with pytest.raises(ValueError, match="Not allowed"):
        case.engine.estimate(tmp_path / "unsupported.txt", settings=settings)
    tiny = tmp_path / "tiny.stl"
    tiny.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (0.4, 0.4, 0.4))
    )
    with pytest.raises(ModelToSmallError, match="to small"):
        case.engine.estimate(tiny, settings=settings)
    with pytest.raises(ModelToSmallError):
        case.engine.slice(tiny, settings=case.settings)
    if not isinstance(case.engine, DragonfruitSlicer):
        broken_step = tmp_path / "broken.step"
        broken_step.write_text("not a STEP file")
        with pytest.raises(ModelReadError) as error:
            case.engine.info(broken_step)
        assert isinstance(error.value.__cause__, RuntimeError)
    broken_stl = tmp_path / "broken.stl"
    broken_stl.write_bytes(b"invalid STL")
    with pytest.raises(ModelReadError) as error:
        case.engine.estimate(broken_stl, settings=settings)
    assert isinstance(error.value.__cause__, RuntimeError | ValueError)
    with pytest.raises(Export3MFError) as error:
        case.engine.export_project(
            broken_stl, output_file_path=tmp_path / "broken.3mf"
        )
    assert isinstance(error.value.__cause__, RuntimeError | ValueError)
    assert case.engine.estimate(model, settings=settings).material_g > 0


def test_mixed_engines_recover_after_invalid_models(
    model: Path, tmp_path: Path
) -> None:
    # given
    broken = tmp_path / "broken.stl"
    broken.write_bytes(b"invalid STL")
    engines = (
        PrusaSlicer(),
        OrcaSlicer(),
        PrusaSlicerSLA(),
        DragonfruitSlicer(),
    )

    # when / then
    for _ in range(2):
        for engine in engines:
            with pytest.raises(ModelReadError):
                engine.estimate(broken)
            assert engine.estimate(model).material_g > 0


def test_concurrent_estimates_keep_results_and_errors_independent(
    case, model, tmp_path
):
    invalid = tmp_path / "broken.stl"
    invalid.write_bytes(b"not an STL")
    expected = case.engine.estimate(model, settings=case.settings)
    with ThreadPoolExecutor(max_workers=3) as pool:
        good = [
            pool.submit(case.engine.estimate, model, settings=case.settings)
            for _ in range(3)
        ]
        bad = pool.submit(case.engine.estimate, invalid, settings=case.settings)
        with pytest.raises(ModelReadError):
            bad.result(timeout=30)
        for result in good:
            estimate = result.result(timeout=30)
            assert estimate.material_g == pytest.approx(
                expected.material_g, rel=1e-6
            )
            assert estimate.estimated_print_time == pytest.approx(
                expected.estimated_print_time,
                rel=1e-3,
                abs=0.01,
            )
    assert case.engine.estimate(
        model, settings=case.settings
    ).material_g == pytest.approx(expected.material_g)


def test_running_estimate_survives_timeout_and_cancel(case, tmp_path):
    # given
    fixture = (
        Path(__file__).parents[2]
        / "test_data/models/Sapphos_Head_Refined.positions.bin.xz"
    )
    positions = lzma.decompress(fixture.read_bytes())
    model = tmp_path / "sappho.stl"
    with model.open("wb") as stream:
        stream.write(bytes(80) + struct.pack("<I", len(positions) // 36))
        for start in range(0, len(positions), 36):
            stream.write(bytes(12) + positions[start : start + 36] + bytes(2))
    started = Event()

    def estimate():
        started.set()
        return case.engine.estimate(model, settings=case.settings)

    # when
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(estimate)
        assert started.wait(timeout=30)
        with pytest.raises(TimeoutError):
            future.result(timeout=0.02)
        assert not future.cancel()
        result = future.result(timeout=120)

    # then
    assert result.material_g > 0


@pytest.mark.parametrize(
    "case", ["prusa-fdm", "prusa-sla", "orca-fdm"], indirect=True
)
def test_step_with_unicode_path(case, tmp_path, monkeypatch):
    def reject_process(*args, **kwargs):
        raise AssertionError("STEP import must run in the native library")

    monkeypatch.setattr("subprocess.Popen", reject_process)
    model = tmp_path / "część żółć.step"
    fixture = Path(__file__).parents[2] / "test_data" / "models" / "box.step"
    model.write_bytes(fixture.read_bytes())
    slicer = case.engine
    geometry = slicer.info(model)[0]
    assert geometry.volume == pytest.approx(24)
    assert (geometry.max_x, geometry.max_y, geometry.max_z) == pytest.approx(
        (2, 3, 4)
    )
    settings = case.settings
    estimate = slicer.estimate(model, settings=settings)
    assert estimate.material_g > 0
    result = slicer.slice(model, settings=settings)
    assert result.estimate.material_g == pytest.approx(estimate.material_g)
    if result.output_path.suffix == ".gcode":
        assert "G1 " in result.output_path.read_text()
    else:
        with ZipFile(result.output_path) as archive:
            assert any(name.endswith(".png") for name in archive.namelist())
    output_directory = tmp_path / "żółć"
    output_directory.mkdir()
    project = slicer.export_project(
        model, output_file_path=output_directory / "część żółć.3mf"
    )
    assert slicer.info(project)[0].volume == pytest.approx(24)


@pytest.mark.skipif(
    sys.platform != "linux", reason="This exercises the Linux OCCT wrapper."
)
@pytest.mark.parametrize("preload_prusa", [False, True])
def test_linux_step_backends_share_process(preload_prusa: bool):
    # given
    spec = find_spec("pysl1c3r.engines.prusa_slicer.prusa")
    assert spec is not None and spec.origin is not None
    wrapper = Path(spec.origin).parent / "OCCTWrapper.so"
    model = Path(__file__).parents[2] / "test_data" / "models" / "box.step"
    code = """
import ctypes
import sys
from pathlib import Path

if sys.argv[3] == '1':
    prusa_wrapper = ctypes.CDLL(sys.argv[2], mode=ctypes.RTLD_GLOBAL)
from pysl1c3r import OrcaSlicer, PrusaSlicer

for engine in (PrusaSlicer(), OrcaSlicer(), PrusaSlicer()):
    assert abs(engine.info(Path(sys.argv[1]))[0].volume - 24) < 1e-6
"""

    # when / then
    subprocess.run(
        [
            sys.executable,
            "-c",
            code,
            str(model),
            str(wrapper),
            str(int(preload_prusa)),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )


@pytest.mark.parametrize("case", ["prusa-fdm", "orca-fdm"], indirect=True)
def test_painted_support_enforcers_and_blockers(case, tmp_path):
    # given
    model = tmp_path / "overhang.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((8, 8, 0), (12, 12, 5))
        + box_triangles((0, 0, 5), (20, 20, 7))
    )
    source = case.engine.export_project(
        model, output_file_path=tmp_path / "source.3mf"
    )
    attribute = (
        "slic3rpe:custom_supports"
        if isinstance(case.engine, PrusaSlicer)
        else "paint_supports"
    )
    faces = (
        b'<triangle v1="8" v2="9" v3="10"',
        b'<triangle v1="8" v2="11" v3="9"',
    )
    projects: dict[str, Path] = {}
    # Native 3MF support paint uses 4 for enforcement and 8 for blocking.
    for name, code in (("plain", ""), ("enforcer", "4"), ("blocker", "8")):
        project = tmp_path / f"{name}.3mf"
        with ZipFile(source) as original, ZipFile(project, "w") as output:
            for item in original.infolist():
                data = original.read(item)
                if item.filename == "3D/3dmodel.model" and code:
                    for face in faces:
                        assert face in data
                        data = data.replace(
                            face, face + f' {attribute}="{code}"'.encode()
                        )
                output.writestr(item, data)
        projects[name] = project

    # when
    amounts: list[float] = []
    for name, automatic in (
        ("plain", False),
        ("enforcer", False),
        ("plain", True),
        ("blocker", True),
    ):
        if isinstance(case.engine, PrusaSlicer):
            settings = PSFDMSliceSettings(
                output=tmp_path,
                options=PrusaOptions(
                    support_material=True, support_material_auto=automatic
                ),
            )
            estimate = case.engine.estimate(projects[name], settings=settings)
        else:
            orca_settings = OrcaSlicerBBLSliceSettings(
                outputdir=tmp_path,
                options=OrcaOptions(
                    enable_support=True,
                    support_type="normal(auto)"
                    if automatic
                    else "normal(manual)",
                ),
            )
            estimate = case.engine.estimate(
                projects[name], settings=orca_settings
            )
        amounts.append(estimate.support_material_g)

    # then
    assert amounts[0] == amounts[3] == 0
    assert amounts[1] > 0 and amounts[2] > 0


def test_supports_for_disconnected_resin_islands(tmp_path):
    # given
    file = tmp_path / "nearby islands.stl"
    file.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((0, 0, 5), (1, 1, 7))
        + box_triangles((1.5, 0, 5), (2.5, 1, 7))
    )
    prusa = PrusaSlicerSLA()
    settings = PSSLASliceSettings(
        output=tmp_path,
        options=PrusaOptions(
            supports_enable=True,
            hollowing_enable=False,
            pad_enable=False,
            layer_height=0.1,
            initial_layer_height=0.1,
            display_pixels_x=128,
            display_pixels_y=128,
        ),
    )
    # when
    estimate = prusa.estimate(file, settings=settings)
    sliced = prusa.slice(file, settings=settings).estimate

    # then
    assert estimate.support_material_g > 0
    assert sliced.support_material_g == pytest.approx(
        estimate.support_material_g
    )
    assert sliced.model_material_g == pytest.approx(estimate.model_material_g)
    assert sliced.estimated_print_time == pytest.approx(
        estimate.estimated_print_time, rel=1e-3, abs=0.01
    )


def test_prusa_default_supports_repeat_across_thread_counts(tmp_path: Path):
    # given
    model = Path(__file__).parents[2] / "test_data/raw_data/fdm_stls/cap.stl"
    result_path = tmp_path / "volumes.txt"
    script = """
import sys
from pathlib import Path
from pysl1c3r import PrusaSlicerSLA
from pysl1c3r.schemas.engines.prusa_slicer import PSSLASlicerSettings, PSSLASliceSettings
from pysl1c3r.schemas.engines.prusa_slicer.input import PrintOptions

model, result = map(Path, sys.argv[1:])
settings = PSSLASliceSettings(output=result.parent, options=PrintOptions(
    sla_archive_format="SL1", display_pixels_x=256, display_pixels_y=256,
    supports_enable=True, support_tree_type="default", pad_enable=True,
))
volumes = [
    PrusaSlicerSLA(slicer_settings=PSSLASlicerSettings(threads=threads))
    .estimate(model, settings=settings).support_material_ml
    for threads in (2, 1)
]
result.write_text(" ".join(str(volume) for volume in volumes))
"""

    # when
    subprocess.run(
        [sys.executable, "-c", script, str(model), str(result_path)],
        check=True,
    )
    volumes = [float(value) for value in result_path.read_text().split()]

    # then
    assert volumes[0] > 0
    assert volumes[0] == pytest.approx(volumes[1], rel=0, abs=1e-8)


def test_prusa_branching_supports_repeat_between_estimate_and_export(tmp_path):
    # given
    model = tmp_path / "branching-overhang.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((8, 8, 0), (12, 12, 5))
        + box_triangles((0, 0, 5), (20, 20, 7))
    )
    settings = PSSLASliceSettings(
        output=tmp_path,
        options=PrusaOptions(
            sla_archive_format="SL1",
            display_pixels_x=256,
            display_pixels_y=256,
            supports_enable=True,
            support_tree_type="branching",
            pad_enable=True,
        ),
    )
    slicer = PrusaSlicerSLA(slicer_settings=PSSLASlicerSettings(threads=1))

    # when
    estimates = [slicer.estimate(model, settings=settings) for _ in range(3)]
    exports = []
    layers = []
    for threads in (1, 1, 2, 4):
        slicer = PrusaSlicerSLA(
            slicer_settings=PSSLASlicerSettings(threads=threads)
        )
        result = slicer.slice(model, settings=settings)
        exports.append(result.estimate.support_material_ml)
        with ZipFile(result.output_path) as archive:
            layers.append(
                [
                    archive.read(name)
                    for name in sorted(archive.namelist())
                    if name.endswith(".png")
                ]
            )

    # then
    support_volumes = [estimate.support_material_ml for estimate in estimates]
    assert support_volumes[0] is not None and support_volumes[0] > 0
    assert support_volumes == pytest.approx(
        [support_volumes[0]] * 3, rel=0, abs=1e-8
    )
    assert exports == pytest.approx(
        [support_volumes[0]] * len(exports), rel=0, abs=1e-8
    )
    assert layers[0] and all(layer == layers[0] for layer in layers[1:])


def test_prusa_sla_support_density_changes_material(tmp_path):
    # given
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (15, 15, 3))
    )
    slicer = PrusaSlicerSLA()
    weights = []

    # when
    for density in (0, 50, 150):
        settings = PSSLASliceSettings(
            output=tmp_path,
            options=PrusaOptions(
                supports_enable=density > 0,
                support_tree_type="default",
                support_points_density_relative=max(density, 50),
                pad_enable=False,
            ),
        )
        weights.append(
            slicer.estimate(model, settings=settings).support_material_g
        )

    # then
    assert weights[0] == 0 < weights[1] < weights[2]


@pytest.mark.parametrize("case", ["prusa-fdm", "orca-fdm"], indirect=True)
def test_fdm_support_estimate_matches_exported_gcode(case, tmp_path):
    # given
    model = tmp_path / "overhang.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((8, 8, 0), (12, 12, 5))
        + box_triangles((0, 0, 5), (20, 20, 7))
    )
    if isinstance(case.engine, PrusaSlicer):
        settings = PSFDMSliceSettings(
            output=tmp_path,
            options=PrusaOptions(
                support_material=True,
                support_material_auto=True,
                binary_gcode=False,
                use_relative_e_distances=True,
                filament_diameter=[1.75],
            ),
        )
        estimate = case.engine.estimate(model, settings=settings)
        result = case.engine.slice(model, settings=settings)
        feature_marker, support_marker = ";TYPE:", ";TYPE:Support material"
    else:
        orca_settings = OrcaSlicerBBLSliceSettings(
            outputdir=tmp_path,
            options=OrcaOptions(
                enable_support=True,
                support_type="normal(auto)",
                use_relative_e_distances=True,
                filament_diameter=[1.75],
            ),
        )
        estimate = case.engine.estimate(model, settings=orca_settings)
        result = case.engine.slice(model, settings=orca_settings)
        feature_marker, support_marker = "; FEATURE:", "; FEATURE: Support"

    # when
    support = False
    extrusion_mm = 0.0
    for line in result.output_path.read_text().splitlines():
        if line.startswith(feature_marker):
            support = line.startswith(support_marker)
        command = line.split(";", 1)[0].split()
        if support and command and command[0] in {"G0", "G1", "G2", "G3"}:
            extrusion_mm += sum(
                float(word[1:]) for word in command[1:] if word.startswith("E")
            )
    volume_ml = extrusion_mm * math.pi * (1.75 / 2) ** 2 / 1000

    # then
    assert estimate.support_material_ml is not None
    assert estimate.support_material_ml > 0
    assert result.estimate.support_material_ml == pytest.approx(
        estimate.support_material_ml, rel=1e-5
    )
    assert volume_ml == pytest.approx(estimate.support_material_ml, rel=0.005)


def test_prusa_filament_compensation_matches_gcode(model, tmp_path):
    # given
    slicer = PrusaSlicer()
    settings = PSFDMSliceSettings(
        output=tmp_path,
        options=PrusaOptions(
            layer_height=0.25,
            binary_gcode=False,
            used_filament_compensation=1.5,
        ),
    )
    # when
    compensated = slicer.estimate(model, settings=settings)
    assert settings.options is not None
    settings.options.used_filament_compensation = 1.0
    baseline = slicer.estimate(model, settings=settings)
    settings.options.used_filament_compensation = 1.5
    result = slicer.slice(model, settings=settings)
    footer = next(
        line
        for line in result.output_path.read_text().splitlines()
        if line.startswith("; filament used [g] = ")
    )
    mass = sum(float(value) for value in footer.split("=", 1)[1].split(","))

    # then
    assert baseline.model_material_ml is not None
    assert compensated.model_material_ml == pytest.approx(
        baseline.model_material_ml * 1.5
    )
    assert compensated.material_g == pytest.approx(mass, abs=0.01)


def test_dragonfruit_rejects_colliding_supports_and_recovers(tmp_path):
    file = tmp_path / "narrow support clearance.stl"
    file.write_bytes(
        bytes(80)
        + struct.pack("<I", 60)
        + box_triangles((-2, -1, 0), (-0.1, 3, 6))
        + box_triangles((0.7, -1, 0), (2.7, 3, 6))
        + box_triangles((0, 0, 5), (0.6, 2, 6))
        + box_triangles((-1.9, -0.9, 0), (2.6, -0.1, 6))
        + box_triangles((-1.9, 2.1, 0), (2.6, 2.9, 6))
    )
    engine = DragonfruitSlicer()
    supported = tmp_path / "supported.stl"
    with pytest.raises(SupportCollisionError, match="collision-free") as error:
        engine.estimate(file, output_mesh=supported)
    assert isinstance(error.value.__cause__, ValueError)
    assert not supported.exists()
    estimate = engine.estimate(
        file,
        settings=DragonfruitSliceSettings(
            estimate=EstimateSettings(
                support_pillar_diameter_mm=0.3,
                support_tip_diameter_mm=0.2,
                support_base_diameter_mm=0.5,
            )
        ),
        output_mesh=supported,
    )
    assert estimate.support_count >= 3
    assert supported.is_file()


def test_dragonfruit_scans_small_components_locally(tmp_path):
    file = tmp_path / "small component.stl"
    file.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((0, 0, 0), (2, 2, 2))
        + box_triangles((6, 0, 0), (6.1, 0.1, 0.2))
    )
    engine = DragonfruitSlicer()
    estimate = engine.estimate(file)
    assert estimate.support_count >= 2


@pytest.mark.parametrize("thin", [False, True])
def test_dragonfruit_scans_large_or_thin_models(tmp_path, thin):
    file = tmp_path / "model.stl"
    dimensions = (70.71068, 0.0002, 10.0) if thin else (140.0, 100.0, 70.0)
    data = bytearray(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), dimensions)
    )
    if thin:
        factor = math.sqrt(0.5)
        for offset in range(84, len(data), 50):
            for vertex in range(3):
                position = offset + 12 + vertex * 12
                x, y, z = struct.unpack_from("<3f", data, position)
                struct.pack_into(
                    "<3f", data, position, (x - y) * factor, (x + y) * factor, z
                )
    file.write_bytes(data)
    settings = DragonfruitSlicerSettings(
        build_width_mm=330, build_depth_mm=185, layer_height_mm=0.05
    )
    estimate = DragonfruitSlicer(slicer_settings=settings).estimate(file)
    assert estimate.layers == (300 if thin else 1500)
    if thin:
        assert 20 <= estimate.support_count <= 30
    else:
        assert estimate.support_count > 1000


def test_dragonfruit_reports_invalid_preview_archive(tmp_path):
    archive = tmp_path / "invalid.ctb"
    archive.write_bytes(b"invalid")
    with pytest.raises(LayerPreviewError):
        DragonfruitSlicer().preview_layers(archive, range(1, 2))


def test_dragonfruit_reports_output_errors(model, tmp_path):
    engine = DragonfruitSlicer()
    with pytest.raises(ModelWriteError):
        engine.estimate(model, output_mesh=tmp_path)
    with pytest.raises(SliceArchiveError):
        engine.slice(
            model,
            settings=DragonfruitSliceSettings(
                output=tmp_path,
                job=SliceJob(output_format=".unsupported"),
            ),
        )


def test_dragonfruit_scan_resolution_does_not_limit_model_size(model):
    engine = DragonfruitSlicer()
    estimate = engine.estimate(model)
    fine = engine.estimate(
        model,
        settings=DragonfruitSliceSettings(
            estimate=EstimateSettings(scan_pixel_size_mm=0.0001)
        ),
    )
    assert fine.support_count == estimate.support_count
    assert fine.material_g == estimate.material_g
    assert fine.layers == estimate.layers
    with pytest.raises(BuildPlateExceededError):
        engine.estimate(
            model,
            settings=DragonfruitSliceSettings(
                estimate=EstimateSettings(build_width_mm=0.5)
            ),
        )


def test_dragonfruit_sappho_supports_estimate_and_export_agree(tmp_path):
    fixture = (
        Path(__file__).parents[2]
        / "test_data/models/Sapphos_Head_Refined.positions.bin.xz"
    )
    model = tmp_path / "Sapphos_Head_Refined.bin"
    # Exact STL triangle coordinates; omitted normals and attributes do not affect slicing.
    model.write_bytes(lzma.decompress(fixture.read_bytes()))
    engine = DragonfruitSlicer()
    supported = tmp_path / "supported.stl"
    estimate = engine.estimate(model, output_mesh=supported)
    assert estimate.model_triangle_count == 498_018
    assert estimate.model_material_ml == pytest.approx(0.2633156, rel=1e-6)
    assert estimate.support_count > 0
    assert estimate.support_material_g > 0
    assert supported.is_file()
    supported_info = engine.info(supported)[0]
    assert supported_info.manifold
    assert estimate.model_material_ml is not None
    support_mesh_ml = supported_info.volume / 1000 - estimate.model_material_ml
    assert support_mesh_ml == pytest.approx(
        estimate.support_material_ml, rel=0.02
    )
    result = engine.slice(
        model,
        settings=DragonfruitSliceSettings(
            output=tmp_path,
            job=SliceJob(
                source_width_px=128,
                source_height_px=128,
                width_px=128,
                height_px=128,
                build_width_mm=20,
                build_depth_mm=20,
            ),
        ),
    )
    assert result.estimate.material_g == pytest.approx(
        estimate.material_g, rel=1e-6
    )
    assert result.estimate.support_count == estimate.support_count
    assert result.estimate.estimated_print_time == estimate.estimated_print_time
    assert engine.preview_layers(result.output_path, range(1, 2))[1].startswith(
        b"\x89PNG"
    )


@pytest.mark.parametrize("case", ["prusa-fdm", "orca-fdm"], indirect=True)
def test_slice_applies_profile_overrides(case, tmp_path):
    model = tmp_path / "box with spaces.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (20, 20, 4))
    )
    baseline = case.engine.slice(model, settings=case.settings)
    if isinstance(case.engine, PrusaSlicer):
        case.engine.slicer_settings.options = PrusaOptions(layer_height=0.3)
        prusa_settings = PSFDMSliceSettings(
            output=tmp_path,
            options=PrusaOptions(cooling=[False], skirts=0),
            infill_options=InfillOptions(fill_density=80),
            layers_and_perimeters_options=LayersAndPerimetersOptions(
                layer_height=0.1, perimeters=5
            ),
        )
        overridden = case.engine.slice(model, settings=prusa_settings)
        estimate = case.engine.estimate(model, settings=prusa_settings)
    else:
        case.engine.slicer_settings.options = OrcaOptions(layer_height=0.3)
        orca_settings = OrcaSlicerBBLSliceSettings(
            outputdir=tmp_path,
            options=OrcaOptions(enable_support=False, brim_width=0),
            process_options=OrcaSlicerProcessOptions(
                infill=OrcaInfill(sparse_infill_density="80%"),
                layers_and_perimeters=OrcaLayers(
                    layer_height=0.1, wall_loops=5
                ),
            ),
            filament_options=OrcaSlicerFilamentOptions(
                temperature=TemperatureOptions(nozzle_temperature=[230])
            ),
        )
        overridden = case.engine.slice(model, settings=orca_settings)
        estimate = case.engine.estimate(model, settings=orca_settings)
    assert overridden.settings.layer_height == 0.1
    if isinstance(overridden.settings, PrusaOptions):
        assert overridden.settings.fill_density == 80
        assert overridden.settings.perimeters == 5
        assert overridden.settings.cooling == [False]
        assert overridden.settings.skirts == 0
    else:
        assert overridden.settings.sparse_infill_density == 80
        assert overridden.settings.wall_loops == 5
        assert overridden.settings.nozzle_temperature == [230]
        assert overridden.settings.enable_support is False
        assert overridden.settings.brim_width == 0
    assert estimate.material_g == pytest.approx(
        overridden.estimate.material_g, rel=1e-6
    )
    assert estimate.estimated_print_time == pytest.approx(
        overridden.estimate.estimated_print_time, rel=1e-3, abs=0.01
    )
    assert overridden.estimate.material_g > baseline.estimate.material_g > 0
    assert (
        overridden.estimate.estimated_print_time
        > baseline.estimate.estimated_print_time
    )


def test_info_returns_geometry_for_each_input(case, model, tmp_path):
    second = tmp_path / "second.stl"
    second.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((-1, -1, 0), (1, 1, 2))
    )
    results = {info.file_path: info for info in case.engine.info(model, second)}
    assert set(results) == {model, second}
    assert results[model].volume == pytest.approx(32)
    assert results[second].volume == pytest.approx(8)
    assert (
        results[second].min_x,
        results[second].max_x,
        results[second].max_z - results[second].min_z,
    ) == (-1, 1, 2)


def test_orca_imports_colored_obj_geometry(tmp_path):
    vertices = (
        (0, 0, 0),
        (2, 0, 0),
        (2, 2, 0),
        (0, 2, 0),
        (0, 0, 2),
        (2, 0, 2),
        (2, 2, 2),
        (0, 2, 2),
    )
    faces = (
        (1, 4, 3, 2),
        (5, 6, 7, 8),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 4, 8, 7),
        (4, 1, 5, 8),
    )
    model = tmp_path / "colored.obj"
    model.write_text(
        "".join(
            f"v {x} {y} {z} {int(x == 0)} 0 {int(x > 0)}\n"
            for x, y, z in vertices
        )
        + "".join("f " + " ".join(map(str, face)) + "\n" for face in faces)
    )
    slicer = OrcaSlicer()
    geometry = slicer.info(model)[0]
    assert geometry.volume == pytest.approx(8)
    assert geometry.number_of_facets == 12
    assert slicer.estimate(model).material_g > 0


def test_dragonfruit_supports_for_disconnected_islands(tmp_path):
    file = tmp_path / "nearby islands.stl"
    file.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((0, 0, 5), (1, 1, 7))
        + box_triangles((1.5, 0, 5), (2.5, 1, 7))
    )
    slicer = DragonfruitSlicer()
    mesh = tmp_path / "supported.stl"
    estimate = slicer.estimate(file, output_mesh=mesh)
    assert estimate.support_count >= 2
    assert estimate.model_material_ml == pytest.approx(0.004)
    assert estimate.support_material_g > 0
    assert estimate.material_g == pytest.approx(
        estimate.model_material_g + estimate.support_material_g
    )
    assert slicer.info(mesh)[0].min_z == 0
    geometry = slicer.info(file)[0]
    center_x = (geometry.min_x + geometry.max_x) / 2
    center_y = (geometry.min_y + geometry.max_y) / 2
    facets = list(struct.iter_unpack("<12fH", mesh.read_bytes()[84:]))
    for minimum_x, maximum_x in ((0, 1), (1.5, 2.5)):
        assert any(
            minimum_x < facet[i] + center_x < maximum_x
            and 0 < facet[i + 1] + center_y < 1
            and facet[i + 2] == pytest.approx(5)
            for facet in facets
            for i in (3, 6, 9)
        )


@pytest.mark.parametrize(
    "first,second",
    [("sla", "sla"), ("fdm", "fdm"), ("sla", "fdm"), ("fdm", "sla")],
)
def test_prusa_thread_limit_does_not_persist_between_jobs(
    model: Path,
    first: Literal["fdm", "sla"],
    second: Literal["fdm", "sla"],
) -> None:
    # given
    code = """
import sys
from pathlib import Path
from pysl1c3r import PrusaSlicer, PrusaSlicerSLA
from pysl1c3r.schemas.engines.prusa_slicer import PSFDMSlicerSettings, PSSLASlicerSettings

for technology, threads in zip(sys.argv[2:4], map(int, sys.argv[4:])):
    if technology == "fdm":
        engine = PrusaSlicer(slicer_settings=PSFDMSlicerSettings(threads=threads))
    else:
        engine = PrusaSlicerSLA(slicer_settings=PSSLASlicerSettings(threads=threads))
    assert engine.estimate(Path(sys.argv[1])).material_g > 0
"""

    # when
    runs = [
        subprocess.run(
            [sys.executable, "-c", code, str(model), first, second, *threads],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        for threads in (("2", "1"), ("1", "2"))
    ]

    # then
    assert all(run.returncode == 0 for run in runs), [
        run.stderr for run in runs
    ]
    warning = "number of workers is currently limited to 0"
    assert (warning in runs[1].stderr) == (warning in runs[0].stderr), runs[
        1
    ].stderr


@pytest.mark.skipif(
    sys.platform != "linux",
    reason="The helper uses Linux shared library paths.",
)
@pytest.mark.parametrize("technology", ["fdm", "sla"])
def test_prusa_runs_under_external_tbb_limit(
    model: Path, tmp_path: Path, technology: Literal["fdm", "sla"]
) -> None:
    # given
    helper = tmp_path / "tbb_control.so"
    tbb = distribution("pysl1c3r").locate_file(
        "pysl1c3r/engines/lib/libtbb.so.12"
    )
    subprocess.run(
        [
            "g++",
            "-shared",
            "-fPIC",
            str(Path(__file__).with_name("tbb_control.cpp")),
            str(tbb),
            "-o",
            str(helper),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    code = """
import ctypes
import sys
from pathlib import Path
from pysl1c3r import PrusaSlicer, PrusaSlicerSLA
from pysl1c3r.schemas.engines.prusa_slicer import PSFDMSlicerSettings, PSSLASlicerSettings

helper = ctypes.CDLL(sys.argv[1])
helper.active_workers.restype = ctypes.c_size_t
helper.limit_workers()
assert helper.active_workers() == 1
if sys.argv[3] == 'fdm':
    engine = PrusaSlicer(slicer_settings=PSFDMSlicerSettings(threads=4))
else:
    engine = PrusaSlicerSLA(slicer_settings=PSSLASlicerSettings(threads=4))
assert engine.estimate(Path(sys.argv[2])).material_g > 0
assert helper.active_workers() == 1
"""

    # when
    result = subprocess.run(
        [sys.executable, "-c", code, str(helper), str(model), technology],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )

    # then
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("backend", ["prusa", "orca"])
def test_native_slicer_preserves_caller_locale(
    model: Path, backend: Literal["prusa", "orca"]
) -> None:
    # given
    code = """
import locale
import sys
from pathlib import Path
from pysl1c3r import OrcaSlicer, PrusaSlicer

locale.setlocale(locale.LC_ALL, '' if sys.platform == 'win32' else 'C.UTF-8')
if sys.platform == 'darwin':
    locale.setlocale(locale.LC_NUMERIC, 'pl_PL.UTF-8')
    assert locale.localeconv()['decimal_point'] == ','
ctype_locale = locale.setlocale(locale.LC_CTYPE)
decimal_point = locale.localeconv()['decimal_point']
engine = PrusaSlicer() if sys.argv[2] == 'prusa' else OrcaSlicer()
engine.estimate(Path(sys.argv[1]))
assert locale.setlocale(locale.LC_CTYPE) == ctype_locale
assert locale.localeconv()['decimal_point'] == decimal_point
"""

    # when
    result = subprocess.run(
        [sys.executable, "-c", code, str(model), backend],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )

    # then
    assert result.returncode == 0, result.stderr


@pytest.mark.skipif(
    sys.platform != "linux", reason="CPU affinity is only available on Linux."
)
def test_orca_runs_with_one_available_cpu(model: Path, tmp_path: Path) -> None:
    # given
    code = """
import os
import sys
from pathlib import Path
from pysl1c3r import OrcaSlicer
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings

os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
model, output = map(Path, sys.argv[1:])
engine = OrcaSlicer()
assert engine.estimate(model).material_g > 0
result = engine.slice(model, settings=OrcaSlicerBBLSliceSettings(outputdir=output))
assert result.output_path.stat().st_size > 100
"""

    # when
    result = subprocess.run(
        [sys.executable, "-c", code, str(model), str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )

    # then
    assert result.returncode == 0, result.stderr
