import inspect
import lzma
import math
import struct
import zlib
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from threading import Event
from typing import Literal
from zipfile import ZipFile

import pytest
from PIL import Image, ImageChops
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
)
from pysl1c3r.engines.dragonfruit import bindings as dragonfruit_bindings
from pysl1c3r.engines.orca_slicer import orca
from pysl1c3r.engines.prusa_slicer import prusa
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitEstimateResult,
    EstimateSettings,
    SliceJob,
)
from pysl1c3r.schemas.engines.dragonfruit import (
    output as dragonfruit_output,
)
from pysl1c3r.schemas.engines.dragonfruit.profiles import (
    photon_mono_m7_max_standard_resin,
)
from pysl1c3r.schemas.engines.dragonfruit.settings import (
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from pysl1c3r.schemas.engines.orca_slicer import output as orca_output
from pysl1c3r.schemas.engines.orca_slicer.estimate import OrcaEstimateResult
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
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer import output as prusa_output
from pysl1c3r.schemas.engines.prusa_slicer.estimate import PrusaEstimateResult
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


@pytest.mark.parametrize("supports", [False, True])
def test_dragonfruit_estimate_matches_analytic_box(
    tmp_path: Path, supports: bool
):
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


def test_photon_profile_after_exposure_wait_affects_estimate(tmp_path: Path):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (2, 2, 2))
    )
    before = photon_mono_m7_max_standard_resin(
        material_density_g_ml=1.13,
        wait_before_exposure_s=0.5,
        wait_after_exposure_s=0,
    )
    after = photon_mono_m7_max_standard_resin(
        material_density_g_ml=1.13,
        wait_before_exposure_s=0.5,
        wait_after_exposure_s=1.25,
    )
    baseline = DragonfruitSlicer(slicer_settings=before).estimate(model)
    result = DragonfruitSlicer(slicer_settings=after).estimate(model)
    assert result.layers == baseline.layers
    assert result.material_g == pytest.approx(baseline.material_g)
    assert (
        result.estimated_print_time - baseline.estimated_print_time
        == pytest.approx(result.layers * 1.25)
    )


@pytest.mark.parametrize("backend", ["prusa-fdm", "prusa-sla", "orca"])
@pytest.mark.parametrize("release_memory", [False, True])
def test_native_job_recovers_after_configuration_error(
    tmp_path: Path, backend: str, release_memory: bool
):
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 5))
    )
    binding = orca if backend == "orca" else prusa
    technology = "sla" if backend == "prusa-sla" else "fdm"
    with pytest.raises(ValueError, match="Profile does not exist"):
        binding.run(
            [str(model)],
            "{}",
            [str(tmp_path / "missing.ini")],
            "{}",
            technology,
            "",
            "",
            2,
            release_memory,
        )
    engine = (
        OrcaSlicer()
        if backend == "orca"
        else PrusaSlicerSLA()
        if backend == "prusa-sla"
        else PrusaSlicer()
    )
    assert engine.estimate(model).material_g > 0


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
    assert isinstance(
        estimate,
        PrusaEstimateResult | OrcaEstimateResult | DragonfruitEstimateResult,
    )
    assert estimate.calculation_time > 0
    assert (
        type(estimate).model_validate_json(estimate.model_dump_json())
        == estimate
    )
    if isinstance(case.engine, PrusaSlicer | PrusaSlicerSLA | OrcaSlicer):
        assert isinstance(estimate, PrusaEstimateResult | OrcaEstimateResult)
        assert isinstance(
            estimate.model_dump(mode="json")["calculation_time"], float
        )
        assert estimate.settings == sliced.settings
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


def test_project_export_does_not_overwrite_input(case, model, tmp_path):
    original = model.read_bytes()
    other = tmp_path / "other.stl"
    other.write_bytes(original)
    alias = tmp_path / "alias.3mf"
    alias.hardlink_to(model)
    with pytest.raises(ValueError, match="differ from every input"):
        case.engine.export_project(other, model, output_file_path=alias)
    assert model.read_bytes() == original
    assert alias.read_bytes() == original

    output = tmp_path / "existing.3mf"
    output.write_bytes(b"old project")
    result = case.engine.export_project(model, output_file_path=output)
    with ZipFile(result) as archive:
        assert "3D/3dmodel.model" in archive.namelist()
    assert model.read_bytes() == original
    with pytest.raises(Export3MFError):
        case.engine.export_project(
            tmp_path / "missing.stl", output_file_path=output
        )

    if not isinstance(case.engine, DragonfruitSlicer):
        project = case.engine.export_project(
            model, output_file_path=tmp_path / "source.3mf"
        )
        original_project = project.read_bytes()
        link = tmp_path / "link.3mf"
        link.symlink_to(project)
        for output in (project, link):
            with pytest.raises(ValueError, match="differ from every input"):
                case.engine.export_project(project, output_file_path=output)
            assert project.read_bytes() == original_project


def test_binary_stl_with_ascii_range_bytes(case: Case, tmp_path: Path):
    model = tmp_path / "binary.stl"
    data = (
        b"solid binary".ljust(80, b"\0")
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (8, 8, 2))
    )
    assert all(byte < 128 for byte in data[84:212])
    model.write_bytes(data)
    assert case.engine.info(model)[0].volume == pytest.approx(128, rel=1e-5)
    assert case.engine.estimate(model).material_g > 0
    a, b, c, d = (0, 0, 0), (2, 0, 0), (0, 2, 0), (0, 0, 2)
    faces = ((a, c, b), (a, b, d), (b, c, d), (c, a, d))
    tetrahedron = b"".join(
        struct.pack("<12fH", 0, 0, 0, *first, *second, *third, 0)
        for first, second, third in faces
    )
    model.write_bytes(bytes(80) + struct.pack("<I", 4) + tetrahedron)
    assert case.engine.info(model)[0].volume == pytest.approx(4 / 3, rel=1e-5)
    if not isinstance(case.engine, DragonfruitSlicer):
        ascii_model = tmp_path / "ascii.stl"
        facets = "".join(
            "facet normal 0 0 0\nouter loop\n"
            + "".join(f"vertex {x} {y} {z}\n" for x, y, z in face)
            + "endloop\nendfacet\n"
            for face in faces
        )
        ascii_model.write_text(
            f"solid tetrahedron\n{facets}endsolid tetrahedron\n"
        )
        assert case.engine.info(ascii_model)[0].volume == pytest.approx(
            4 / 3, rel=1e-5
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


def test_concurrent_estimates_keep_results_and_errors_independent(
    case, model, tmp_path
):
    invalid = tmp_path / "broken.stl"
    invalid.write_bytes(b"not an STL")
    other = tmp_path / "other.stl"
    other.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (12, 9, 5))
    )
    second_engine = type(case.engine)(
        slicer_settings=case.engine.slicer_settings.model_copy(deep=True)
    )
    expected = case.engine.estimate(model, settings=case.settings)
    expected_other = second_engine.estimate(other, settings=case.settings)
    assert expected_other.material_g > expected.material_g
    with ThreadPoolExecutor(max_workers=3) as pool:
        good = [
            (
                pool.submit(
                    case.engine.estimate, model, settings=case.settings
                ),
                expected,
            ),
            (
                pool.submit(
                    second_engine.estimate, other, settings=case.settings
                ),
                expected_other,
            ),
            (
                pool.submit(
                    second_engine.estimate, model, settings=case.settings
                ),
                expected,
            ),
        ]
        bad = pool.submit(case.engine.estimate, invalid, settings=case.settings)
        with pytest.raises(ModelReadError):
            bad.result(timeout=30)
        for result, reference in good:
            estimate = result.result(timeout=30)
            assert estimate.material_g == pytest.approx(
                reference.material_g, rel=1e-6
            )
            assert estimate.estimated_print_time == pytest.approx(
                reference.estimated_print_time,
                rel=1e-3,
                abs=0.01,
            )
    assert case.engine.estimate(
        model, settings=case.settings
    ).material_g == pytest.approx(expected.material_g)


def test_native_thread_settings(case, model):
    settings_type = type(case.engine.slicer_settings)
    with pytest.raises(ValidationError):
        settings_type(threads=0)
    case.engine.slicer_settings.threads = 1
    single = case.engine.estimate(model, settings=case.settings)
    case.engine.slicer_settings.threads = 2
    parallel = case.engine.estimate(model, settings=case.settings)
    assert parallel.material_g == pytest.approx(single.material_g, rel=1e-5)
    assert parallel.estimated_print_time == pytest.approx(
        single.estimated_print_time, rel=1e-5
    )


def test_timeout_does_not_cancel_started_estimate(case, model, monkeypatch):
    if isinstance(case.engine, DragonfruitSlicer):
        binding, name = dragonfruit_bindings, "estimate"
    elif isinstance(case.engine, OrcaSlicer):
        binding, name = orca, "run"
    else:
        binding, name = prusa, "run"
    original = getattr(binding, name)
    entered, release = Event(), Event()

    def controlled(*args, **kwargs):
        entered.set()
        if not release.wait(timeout=30):
            raise TimeoutError("Test did not release the native call")
        return original(*args, **kwargs)

    monkeypatch.setattr(binding, name, controlled)
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(
            lambda: case.engine.estimate(model, settings=case.settings)
        )
        try:
            assert entered.wait(timeout=30)
            with pytest.raises(TimeoutError):
                future.result(timeout=0)
            assert not future.cancel()
        finally:
            release.set()
        assert future.result(timeout=30).material_g > 0


@pytest.mark.parametrize("suffix", [".glb", ".gltf", ".fbx"])
def test_orca_headless_rejects_gui_texture_formats(
    tmp_path: Path, suffix: str
) -> None:
    model = tmp_path / f"model{suffix}"
    model.write_bytes(b"not a model")
    with pytest.raises(ModelReadError, match="requires the OrcaSlicer GUI"):
        OrcaSlicer().info(model)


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
    project = slicer.export_project(
        model, output_file_path=tmp_path / "część żółć.3mf"
    )
    assert slicer.info(project)[0].volume == pytest.approx(24)


@pytest.mark.parametrize("case", ["prusa-fdm", "orca-fdm"], indirect=True)
def test_painted_support_enforcers_and_blockers(case, tmp_path):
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
    projects = {}
    # The native 3MF paint codes 4 and 8 denote an enforcer and a blocker.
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
    amounts = []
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
            assert isinstance(case.engine, OrcaSlicer)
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
    assert amounts[0] == amounts[3] == 0
    assert amounts[1] > 0 and amounts[2] > 0


@pytest.mark.parametrize("support_tree_type", ["default", "branching"])
def test_supports_for_disconnected_resin_islands(
    tmp_path: Path, support_tree_type: Literal["default", "branching"]
):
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
            support_tree_type=support_tree_type,
            hollowing_enable=False,
            pad_enable=False,
            layer_height=0.1,
            initial_layer_height=0.1,
            sla_archive_format="SL1",
            bed_shape=[(0, 0), (20, 0), (20, 20), (0, 20)],
            display_width=20,
            display_height=20,
            display_pixels_x=400,
            display_pixels_y=400,
            support_object_elevation=5,
        ),
    )
    estimate = prusa.estimate(file, settings=settings)
    assert estimate.support_material_g > 0
    result = prusa.slice(file, settings=settings)
    sliced = result.estimate
    with ZipFile(result.output_path) as archive:
        layers = sorted(
            name for name in archive.namelist() if name.endswith(".png")
        )
        assert len(layers) == 70
        support_layer = Image.open(BytesIO(archive.read(layers[49]))).convert(
            "L"
        )
        model_layer = Image.open(BytesIO(archive.read(layers[50]))).convert("L")
        contact = ImageChops.multiply(support_layer, model_layer)
        assert contact.crop((0, 0, 200, 400)).getbbox() is not None
        assert contact.crop((200, 0, 400, 400)).getbbox() is not None
    assert sliced.support_material_g > 0
    if support_tree_type == "default":
        assert sliced.support_material_g == pytest.approx(
            estimate.support_material_g
        )
    assert sliced.model_material_g == pytest.approx(estimate.model_material_g)
    assert sliced.estimated_print_time == pytest.approx(
        estimate.estimated_print_time, rel=1e-3, abs=0.01
    )


def test_prusa_core_one_manufacturer_profile(tmp_path: Path):
    model = tmp_path / "overhang.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((8, 8, 0), (12, 12, 5))
        + box_triangles((0, 0, 5), (20, 20, 7))
    )
    slicer = PrusaSlicer(slicer_settings=PSFDMSlicerSettings(threads=1))
    settings = PSFDMSliceSettings(
        output=tmp_path,
        printer_profile="Prusa CORE One 0.4 nozzle",
        print_profile="0.20mm SPEED @COREONE 0.4",
        material_profile="Prusament PLA @COREONE",
        options=PrusaOptions(binary_gcode=False),
    )
    assert slicer.validate_configuration(settings=settings).valid
    estimate = slicer.estimate(model, settings=settings)
    assert estimate.material_g == pytest.approx(1.04, abs=0.0051)
    assert estimate.material_ml == pytest.approx(0.84, abs=0.0051)
    assert estimate.estimated_print_time == pytest.approx(189, abs=1.01)
    result = slicer.slice(model, settings=settings)
    assert result.settings.bed_shape == [(0, 0), (250, 0), (250, 220), (0, 220)]
    assert result.settings.max_print_height == 270
    assert result.settings.nozzle_diameter == [0.4]
    assert result.settings.filament_diameter == [1.75]
    assert result.settings.filament_density == [1.24]
    assert result.settings.first_layer_temperature == [230]
    assert result.settings.temperature == [225]
    assert result.settings.first_layer_bed_temperature == [60]
    assert result.settings.bed_temperature == [60]
    assert result.settings.layer_height == 0.2
    assert result.settings.perimeters == 2
    assert result.settings.fill_density == 15
    assert result.settings.fill_pattern == "grid"
    assert result.estimate.material_g == pytest.approx(estimate.material_g)
    assert result.estimate.estimated_print_time == pytest.approx(
        estimate.estimated_print_time
    )
    footer = next(
        line
        for line in result.output_path.read_text().splitlines()
        if line.startswith("; filament used [g] = ")
    )
    assert estimate.material_g == pytest.approx(
        float(footer.split("=", 1)[1]), abs=0.0051
    )


def test_prusa_filament_compensation_matches_gcode(model, tmp_path):
    slicer = PrusaSlicer()
    settings = PSFDMSliceSettings(
        output=tmp_path,
        options=PrusaOptions(
            layer_height=0.25,
            binary_gcode=False,
            used_filament_compensation=1.5,
        ),
    )
    compensated = slicer.estimate(model, settings=settings)
    assert settings.options is not None
    settings.options.used_filament_compensation = 1.0
    baseline = slicer.estimate(model, settings=settings)
    assert baseline.model_material_ml is not None
    assert compensated.model_material_ml == pytest.approx(
        baseline.model_material_ml * 1.5
    )
    settings.options.used_filament_compensation = 1.5
    result = slicer.slice(model, settings=settings)
    footer = next(
        line
        for line in result.output_path.read_text().splitlines()
        if line.startswith("; filament used [g] = ")
    )
    mass = sum(float(value) for value in footer.split("=", 1)[1].split(","))
    assert compensated.material_g == pytest.approx(mass, abs=0.01)


def test_dragonfruit_rejects_colliding_supports_and_recovers(tmp_path):
    file = tmp_path / "narrow support clearance.stl"
    boxes = (
        ((-2, -1, 0), (-0.1, 3, 6)),
        ((0.7, -1, 0), (2.7, 3, 6)),
        ((0, 0, 5), (0.6, 2, 6)),
        ((-1.9, -0.9, 0), (2.6, -0.1, 6)),
        ((-1.9, 2.1, 0), (2.6, 2.9, 6)),
    )
    file.write_bytes(
        bytes(80)
        + struct.pack("<I", 60)
        + b"".join(box_triangles(low, high) for low, high in boxes)
    )
    engine = DragonfruitSlicer()
    supported = tmp_path / "supported.stl"
    with pytest.raises(SupportCollisionError, match="collision-free") as error:
        engine.estimate(file, output_mesh=supported)
    assert isinstance(error.value.__cause__, ValueError)
    assert not supported.exists()
    support_settings = EstimateSettings(
        support_pillar_diameter_mm=0.3,
        support_tip_diameter_mm=0.2,
        support_base_diameter_mm=0.5,
    )
    estimate = engine.estimate(
        file,
        settings=DragonfruitSliceSettings(estimate=support_settings),
        output_mesh=supported,
    )
    assert estimate.support_count >= 3
    facets = list(struct.iter_unpack("<12fH", supported.read_bytes()[84:]))
    support_facets = facets[estimate.model_triangle_count :]
    assert support_facets
    geometry = engine.info(file)[0]
    center_x = (geometry.min_x + geometry.max_x) / 2
    center_y = (geometry.min_y + geometry.max_y) / 2
    contact = support_settings.support_tip_diameter_mm / 2 + 1e-4
    for facet in support_facets:
        triangle = [
            (
                facet[i] + center_x,
                facet[i + 1] + center_y,
                facet[i + 2] - support_settings.object_elevation_mm,
            )
            for i in (3, 6, 9)
        ]
        for low, high in boxes:
            # Clip the entire face, including edges that cross an obstacle.
            polygon = triangle
            for axis, margin in enumerate((1e-4, 1e-4, contact)):
                for bound, direction in (
                    (low[axis] + margin, 1),
                    (high[axis] - margin, -1),
                ):
                    clipped = []
                    for start, end in zip(
                        polygon, polygon[1:] + polygon[:1], strict=True
                    ):
                        start_distance = direction * (start[axis] - bound)
                        end_distance = direction * (end[axis] - bound)
                        if start_distance >= 0:
                            clipped.append(start)
                        if (start_distance >= 0) != (end_distance >= 0):
                            ratio = start_distance / (
                                start_distance - end_distance
                            )
                            clipped.append(
                                tuple(
                                    a + ratio * (b - a)
                                    for a, b in zip(start, end, strict=True)
                                )
                            )
                    polygon = clipped
            assert not polygon


def test_dragonfruit_distinguishes_inverted_solids_from_cavities(tmp_path):
    file = tmp_path / "shells.stl"
    outer = box_triangles((0, 0, 0), (10, 10, 10))
    inverted = box_triangles((12, 0, 0), (14, 2, 2), inward=True)
    header = bytes(80) + struct.pack("<I", 24)
    engine = DragonfruitSlicer(
        slicer_settings=DragonfruitSlicerSettings(auto_supports=False)
    )
    file.write_bytes(header + outer + inverted)
    with pytest.raises(ModelReadError, match="inconsistent orientation"):
        engine.estimate(file)

    cavity = box_triangles((2, 2, 2), (8, 8, 8), inward=True)
    file.write_bytes(header + outer + cavity)
    assert engine.estimate(file).model_material_ml == pytest.approx(0.784)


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


def support_tip_distances(
    data: bytes, model_count: int, support_count: int
) -> list[float]:
    facets = memoryview(data)[84:]
    support_facets = len(facets) // 50 - model_count
    assert support_facets % support_count == 0
    facets_per_support = support_facets // support_count
    points = []
    for index in range(support_count):
        start = (model_count + index * facets_per_support) * 50
        end = start + facets_per_support * 50
        vertices = [
            record[offset : offset + 3]
            for record in struct.iter_unpack("<12fH", facets[start:end])
            for offset in (3, 6, 9)
        ]
        top = max(vertex[2] for vertex in vertices)
        tip = [vertex for vertex in vertices if abs(vertex[2] - top) < 1e-6]
        points.append(
            (
                (
                    min(vertex[0] for vertex in tip)
                    + max(vertex[0] for vertex in tip)
                )
                / 2,
                (
                    min(vertex[1] for vertex in tip)
                    + max(vertex[1] for vertex in tip)
                )
                / 2,
                top,
            )
        )

    cells: defaultdict[
        tuple[int, int], list[tuple[int, float, float, float]]
    ] = defaultdict(list)
    for index, (x, y, z) in enumerate(points):
        cells[(math.floor(x), math.floor(y))].append((index, x, y, z))
    distances = [math.inf] * support_count
    for facet in struct.iter_unpack("<12fH", facets[: model_count * 50]):
        ax, ay, az, bx, by, bz, cx, cy, cz = facet[3:12]
        xmin, xmax = min(ax, bx, cx), max(ax, bx, cx)
        ymin, ymax = min(ay, by, cy), max(ay, by, cy)
        determinant = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(determinant) < 1e-14:
            continue
        for cell_x in range(math.floor(xmin), math.floor(xmax) + 1):
            for cell_y in range(math.floor(ymin), math.floor(ymax) + 1):
                for index, x, y, z in cells.get((cell_x, cell_y), ()):
                    if not (xmin <= x <= xmax and ymin <= y <= ymax):
                        continue
                    u = (
                        (by - cy) * (x - cx) + (cx - bx) * (y - cy)
                    ) / determinant
                    v = (
                        (cy - ay) * (x - cx) + (ax - cx) * (y - cy)
                    ) / determinant
                    w = 1 - u - v
                    if min(u, v, w) >= -1e-6:
                        distances[index] = min(
                            distances[index], abs(u * az + v * bz + w * cz - z)
                        )
    return distances


def test_dragonfruit_alien_support_tips_reach_model(tmp_path):
    model = Path(__file__).parents[2] / "test_data/raw_data/fdm_stls/Alien.stl"
    supported = tmp_path / "supported.stl"
    estimate = DragonfruitSlicer().estimate(model, output_mesh=supported)
    assert estimate.support_count > 1000
    assert (
        max(
            support_tip_distances(
                supported.read_bytes(),
                estimate.model_triangle_count,
                estimate.support_count,
            )
        )
        < 0.002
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
    assert estimate.support_strategy == "columns_v1"
    assert estimate.support_material_g > 0
    assert supported.is_file()
    assert (
        max(
            support_tip_distances(
                supported.read_bytes(),
                estimate.model_triangle_count,
                estimate.support_count,
            )
        )
        < 0.001
    )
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
        assert overridden.settings.nozzle_temperature == [230] * len(
            overridden.settings.filament_extruder_variant
        )
        assert overridden.settings.enable_support is False
        assert overridden.settings.brim_width == 0
    assert estimate.material_g == pytest.approx(
        overridden.estimate.material_g, rel=1e-6
    )
    if isinstance(case.engine, OrcaSlicer):
        assert estimate.estimated_print_time == pytest.approx(
            overridden.estimate.estimated_print_time, rel=1e-3
        )
    else:
        assert (
            estimate.estimated_print_time
            == overridden.estimate.estimated_print_time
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


@pytest.mark.parametrize("count", [1, 2, 3])
@pytest.mark.parametrize("extension", ["stl", "bin"])
def test_dragonfruit_info_counts_disconnected_meshes(
    tmp_path, count, extension
):
    file = tmp_path / f"disconnected.{extension}"
    triangles = b"".join(
        box_triangles((3 * i, 0, 0), (3 * i + 1, 1, 1)) for i in range(count)
    )
    if extension == "stl":
        file.write_bytes(bytes(80) + struct.pack("<I", 12 * count) + triangles)
    else:
        file.write_bytes(
            b"".join(
                triangles[i + 12 : i + 48] for i in range(0, len(triangles), 50)
            )
        )
    assert DragonfruitSlicer().info(file)[0].number_of_parts == count


def test_dragonfruit_info_detects_non_manifold_vertex(tmp_path):
    file = tmp_path / "vertex-contact.stl"
    first = box_triangles((0, 0, 0), (1, 1, 1))
    touching = box_triangles((1, 1, 1), (2, 2, 2))
    separated = box_triangles((2, 2, 2), (3, 3, 3))
    header = bytes(80) + struct.pack("<I", 24)
    file.write_bytes(header + first + touching)
    assert not DragonfruitSlicer().info(file)[0].manifold
    file.write_bytes(header + first + separated)
    assert DragonfruitSlicer().info(file)[0].manifold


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
            and any(facet[j + 2] < 5 for j in (3, 6, 9))
            for facet in facets
            for i in (3, 6, 9)
        )
