import inspect
import json
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from zipfile import ZipFile

import pytest
from pydantic import ValidationError

from pysl1c3r import (
    DragonfruitSlicer,
    OrcaSlicer,
    PrusaSlicer,
    PrusaSlicerSLA,
)
from pysl1c3r.core import ModelToSmallError
from pysl1c3r.engines.base import (
    BaseFDMSlicerEngine,
    BaseRunResult,
    BaseSLASlicerEngine,
)
from pysl1c3r.engines.configuration import (
    native_transforms,
)
from pysl1c3r.engines.dragonfruit import bindings
from pysl1c3r.engines.orca_slicer import orca
from pysl1c3r.engines.prusa_slicer import prusa
from pysl1c3r.schemas.engines.dragonfruit import (
    Estimate,
    EstimateSettings,
    SliceJob,
)
from pysl1c3r.schemas.engines.dragonfruit.settings import (
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
)
from pysl1c3r.schemas.engines.estimate import PrintEstimate
from pysl1c3r.schemas.engines.model_info import (
    ModelInfo as NativeModelInfo,
)
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
    OrcaSlicerPrusaSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.input import (
    PrintOptions as OrcaOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.model_info import (
    OrcaPreparedMesh,
)
from pysl1c3r.schemas.engines.orca_slicer.options.filament_options import (
    OrcaSlicerFilamentOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    LayersAndPerimetersOptions as OrcaLayers,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.transform_options import (
    TransformOptions as OrcaTransformOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.slicer_result import (
    OrcaSlicerSlicerResult,
)
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSFDMSliceSettings,
    PSSLASlicerSettings,
    PSSLASliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.input import (
    PrintOptions as PrusaOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options import TransformOptions
from pysl1c3r.schemas.engines.prusa_slicer.options.fff_options import (
    LayersAndPerimetersOptions as PrusaLayers,
)

__all__: list[str] = []


def test_orca_mesh_builder_is_lazy_and_preserves_order(monkeypatch):
    # given
    engine = OrcaSlicer()
    save = Mock(return_value=Mock(spec=OrcaPreparedMesh))
    monkeypatch.setattr(engine.slicer, "save_prepared_mesh", save)
    source, output = Path("model.stl"), Path("prepared.stl")

    # when
    builder = engine.prepare_mesh(source).rotate_z(45).auto_orient().center()
    save.assert_not_called()
    # then
    assert builder.save(output) is save.return_value
    save.assert_called_once_with(
        source,
        output,
        [("rotate_z", 45), ("auto_orient", None), ("center", None)],
    )


@pytest.fixture
def geometry():
    return NativeModelInfo(
        min_x=0,
        min_y=0,
        min_z=0,
        max_x=1,
        max_y=1,
        max_z=1,
        volume=1,
        number_of_facets=12,
        number_of_parts=1,
        manifold=True,
    )


@pytest.fixture
def estimate():
    return PrintEstimate(
        material_g=1.2,
        material_ml=1,
        estimated_print_time=60.0,
        model_material_g=1,
        model_material_ml=0.8,
        support_material_g=0.2,
        support_material_ml=0.2,
    )


@pytest.mark.parametrize(
    ("engine_type", "engine_settings", "slice_settings", "native_mode"),
    [
        (PrusaSlicer, PSFDMSlicerSettings, PSFDMSliceSettings, "fdm"),
        (PrusaSlicerSLA, PSSLASlicerSettings, PSSLASliceSettings, "sla"),
    ],
)
def test_prusa_calls_library_with_profiles_and_overrides(
    engine_type,
    engine_settings,
    slice_settings,
    native_mode,
    estimate,
    geometry,
    tmp_path,
    monkeypatch,
):
    def run(*args):
        if args[5]:
            Path(args[5]).touch()
        return SimpleNamespace(
            estimate=estimate,
            output_path=args[5],
            settings_json=args[1],
            calculation_time=0.1,
        )

    driver = Mock(run=Mock(side_effect=run), info=Mock(return_value=geometry))
    (tmp_path / "model.stl").touch()

    monkeypatch.setattr(prusa, "run", driver.run)
    monkeypatch.setattr(prusa, "info", driver.info)
    monkeypatch.setattr(prusa, "export_project", driver.export_project)

    engine = engine_type(
        slicer_settings=engine_settings(
            threads=3, options=PrusaOptions(layer_height=0.2)
        )
    )
    assert isinstance(engine.slicer_settings, engine_settings)
    if native_mode == "fdm":
        assert isinstance(engine, BaseFDMSlicerEngine)
        assert not isinstance(engine, BaseSLASlicerEngine)
    else:
        assert isinstance(engine, BaseSLASlicerEngine)
        assert not isinstance(engine, BaseFDMSlicerEngine | PrusaSlicer)
    assert engine.estimate(tmp_path / "model.stl").material_g == 1.2
    assert driver.run.call_args.args[4] == native_mode
    assert json.loads(driver.run.call_args.args[1]) == {"layer_height": 0.2}
    assert all(
        profile.is_file() for profile in map(Path, driver.run.call_args.args[2])
    )
    settings = slice_settings(
        output=tmp_path, options=PrusaOptions(layer_height=0.1)
    )
    engine.estimate(tmp_path / "model.stl", settings=settings)
    assert json.loads(driver.run.call_args.args[1]) == {"layer_height": 0.1}
    sliced = engine.slice(tmp_path / "model.stl", settings=settings)
    assert isinstance(sliced.settings, PrusaOptions)
    assert sliced.settings.layer_height == 0.1
    assert Path(driver.run.call_args.args[5]).parent == tmp_path
    assert driver.run.call_args.args[7] == 3
    assert not inspect.iscoroutinefunction(engine.estimate)
    model = tmp_path / "model.stl"
    model.touch()
    assert engine.info(model)[0].volume == 1
    engine.export_project(model, output_file_path=tmp_path / "project.3mf")
    driver.export_project.assert_called_once_with(
        [str(model.resolve())], str(tmp_path / "project.3mf")
    )
    with pytest.raises(ValidationError, match="print_profile"):
        engine.slicer_settings.print_profile = "missing profile"
    assert isinstance(engine, PrusaSlicer | PrusaSlicerSLA)
    monkeypatch.setattr(
        type(engine.slicer), "profile_directories", (tmp_path,) * 3
    )
    with pytest.raises(FileNotFoundError):
        engine.estimate(model)
    calls = driver.run.call_count
    driver.info.return_value = geometry.model_copy(update={"volume": 0.01})
    with pytest.raises(ModelToSmallError):
        engine.slice(model, settings=settings)
    assert driver.run.call_count == calls


def test_orca_resolves_native_profiles_and_releases_temporary_files(
    estimate, geometry, tmp_path, monkeypatch
):
    profiles = []

    def capture(*args):
        current = list(map(Path, args[2]))
        profiles.extend(current)
        assert all(path.is_file() for path in current)
        assert json.loads(current[0].read_text())["type"] == "machine"
        assert json.loads(args[1])["layer_height"] == 0.15
        if args[5]:
            if str(args[5]).endswith(".3mf"):
                with ZipFile(args[5], "w") as archive:
                    archive.writestr(
                        "Metadata/slice_info.config",
                        '<config><plate><metadata key="index" value="1"/>'
                        '<warning msg="bed_temperature_too_high_than_filament" level="3" error_code="1000C001"/>'
                        '<warning msg="other" level="2" error_code="OTHER"/>'
                        '<warning msg="other" level="2" error_code="OTHER"/>'
                        '</plate><plate><metadata key="index" value="2"/>'
                        '<warning msg="bed_temperature_too_high_than_filament" level="3" error_code="1000C001"/>'
                        "</plate></config>",
                    )
            else:
                Path(args[5]).touch()
        return SimpleNamespace(
            estimate=SimpleNamespace(
                **estimate.model_dump(),
                filaments=[],
                warnings=[
                    SimpleNamespace(
                        source="native",
                        message="bed_temperature_too_high_than_filament",
                        level=3,
                        code="1000C001",
                    )
                ],
            ),
            output_path=args[5],
            settings_json=args[1],
            calculation_time=0.1,
        )

    driver = Mock(
        run=Mock(side_effect=capture), info=Mock(return_value=geometry)
    )
    (tmp_path / "model.stl").touch()

    monkeypatch.setattr(orca, "run", driver.run)
    monkeypatch.setattr(orca, "info", driver.info)

    engine = OrcaSlicer()
    settings = OrcaSlicerBBLSliceSettings(
        options=OrcaOptions(layer_height=0.15), outputdir=tmp_path
    )
    assert (
        engine.estimate(tmp_path / "model.stl", settings=settings).material_g
        == 1.2
    )
    assert all(not path.exists() for path in profiles)
    sliced = engine.slice(tmp_path / "model.stl", settings=settings)
    assert sliced.warnings == sliced.estimate.warnings
    assert sliced.warnings[0].code == "1000C001"
    assert sliced.warnings[0].plate_id == 1
    assert isinstance(sliced.settings, OrcaOptions)
    assert sliced.settings.layer_height == 0.15
    assert Path(driver.run.call_args.args[5]).parent == tmp_path
    engine.estimate(tmp_path / "model.stl", settings=settings)
    # when
    archive_settings = settings.model_copy(update={"gcode_3mf": True})
    archived = engine.slice(tmp_path / "model.stl", settings=archive_settings)
    # then
    assert len(archived.warnings) == 3
    assert archived.warnings[0].sources == ["native", "slice_info"]
    assert archived.estimate.warnings[0].sources == ["native"]
    assert archived.warnings[1].code == "OTHER"
    assert archived.warnings[2].plate_id == 2


def test_typed_options_and_transforms_preserve_values():
    options = PrusaOptions(
        cooling=[False, True],
        bed_shape=[(0, 0), (10, 0), (10, 10)],
        filament_type=["PLA", "PETG"],
        layer_height=0.1,
        extrusion_width="100%",
        seam_position="nearest",
    )
    assert json.loads(options.model_dump_json(exclude_unset=True)) == {
        "cooling": [False, True],
        "bed_shape": [[0, 0], [10, 0], [10, 10]],
        "filament_type": ["PLA", "PETG"],
        "layer_height": 0.1,
        "extrusion_width": "100%",
        "seam_position": "nearest",
    }
    assert json.loads(native_transforms(None)) == {}
    assert json.loads(
        native_transforms(TransformOptions(scale=2, ensure_on_bed=False))
    ) == {
        "scale": 2,
        "ensure_on_bed": False,
    }
    for values in (
        {"unknown_setting": 1},
        {"layer_height": "invalid"},
        {"layer_height": "0.1"},
        {"cooling": ["false"]},
        {"extrusion_width": "invalid"},
        {"bed_temperature": [-10]},
    ):
        with pytest.raises(ValidationError):
            PrusaOptions.model_validate(values)
    assert json.loads(native_transforms(OrcaTransformOptions(orient=1))) == {
        "orient": 1
    }
    with pytest.raises(ValueError, match="not supported"):
        native_transforms(OrcaTransformOptions(assemble=True))


def test_result_contracts_forward_runtime_events_and_empty_plate_totals():
    class RecordingResult(BaseRunResult):
        def __init__(self):
            super().__init__()
            self.lines: list[str] = []

        def _handle_init(self):
            self._start_time = 5

        def _handle_runtime(self, line: str):
            self.lines.append(line)

        def _handle_finish(self, status_code: int, stderr: str | None = None):
            self._finish_time = 8

    result = RecordingResult()
    result._handle_init()
    result("ready")
    result._handle_finish(0)
    assert result.lines == ["ready"]
    assert result.processing_time == 3
    empty = OrcaSlicerSlicerResult(
        plates=[],
        slicer_run_steps=[],
        slicer_run_warnings={},
        slice_time=timedelta(),
    )
    assert empty.total_estimated_time is None
    assert empty.total_model_printing_time is None
    assert empty.total_estimated_first_layer_printing_time_normal_mode is None
    assert empty.total_filament_used_cm3 is None
    assert empty.total_filament_used_mm is None
    assert empty.total_filament_used_g is None
    assert empty.total_filament_cost_value is None


@pytest.fixture
def payload() -> dict[str, float]:
    return {
        "material_g": 12.5,
        "model_material_g": 10,
        "support_material_g": 2.5,
        "estimated_print_time": 90.5,
    }


@pytest.mark.parametrize(
    "field",
    [
        "material_g",
        "model_material_g",
        "support_material_g",
        "estimated_print_time",
    ],
)
def test_weights_and_time_are_required(payload, field):
    for invalid in (
        {**payload, field: None},
        {k: v for k, v in payload.items() if k != field},
    ):
        with pytest.raises(ValidationError, match=field):
            PrintEstimate.model_validate(invalid)


def test_volumes_may_be_null(payload):
    result = PrintEstimate.model_validate(
        {
            **payload,
            "material_ml": None,
            "model_material_ml": None,
            "support_material_ml": None,
        }
    )
    assert result.estimated_print_time == 90.5
    assert result.model_dump(mode="json")["estimated_print_time"] == 90.5
    assert (
        result.material_ml,
        result.model_material_ml,
        result.support_material_ml,
    ) == (None, None, None)


def test_dragonfruit_default_settings_and_sync_delegation(
    estimate, geometry, tmp_path, monkeypatch
):
    payload = json.dumps(
        {
            **estimate.model_dump(mode="json"),
            "layers": 2,
            "model_triangle_count": 12,
            "support_count": 1,
            "support_strategy": "columns_v1",
            "calculation_time": 0.1,
        }
    )

    def slice_to_file(files, settings, job, output):
        output.touch()
        return payload

    driver = Mock(
        estimate=Mock(return_value=payload),
        slice=Mock(side_effect=slice_to_file),
        info=Mock(return_value=geometry.model_dump_json()),
    )

    monkeypatch.setattr(bindings, "estimate", driver.estimate)
    monkeypatch.setattr(bindings, "slice", driver.slice)
    monkeypatch.setattr(bindings, "info", driver.info)
    monkeypatch.setattr(bindings, "export_project", driver.export_project)
    engine = DragonfruitSlicer(
        slicer_settings=DragonfruitSlicerSettings(
            exposure_time_s=3, material_density_g_ml=1.3, threads=3
        )
    )
    override = DragonfruitSliceSettings(
        estimate=EstimateSettings(exposure_time_s=4)
    )
    model = tmp_path / "model.stl"
    model.touch()
    assert engine.estimate(model, settings=override).material_g == 1.2
    files, serialized, output_mesh, job = driver.estimate.call_args.args
    assert files == [model.resolve()]
    assert json.loads(serialized)["exposure_time_s"] == 4
    assert json.loads(serialized)["material_density_g_ml"] == 1.3
    assert json.loads(serialized)["threads"] == 3
    assert output_mesh is None
    assert json.loads(job)["output_format"] == ".ctb"
    result = engine.slice(
        model, settings=DragonfruitSliceSettings(output=tmp_path)
    )
    assert json.loads(driver.slice.call_args.args[1])["exposure_time_s"] == 3
    assert (
        json.loads(driver.slice.call_args.args[2])["metadata_json"]
        == result.settings.metadata_json
    )
    assert result.estimate.calculation_time == 0.1
    assert result.estimate.model_dump(mode="json")["calculation_time"] == 0.1
    assert result.output_path.suffix == ".ctb"
    driver.info.return_value = json.dumps(
        {
            "min_x": 0,
            "min_y": 0,
            "min_z": 0,
            "max_x": 1,
            "max_y": 1,
            "max_z": 1,
            "volume": 1,
            "number_of_facets": 12,
            "number_of_parts": 1,
            "manifold": True,
        }
    )
    assert engine.info(model)[0].volume == 1
    project = tmp_path / "file.3mf"
    assert engine.export_project(model, output_file_path=project) == project
    assert driver.export_project.call_args.args[0] == [model.resolve()]
    assert driver.export_project.call_args.args[2] == project

    engine.slicer_settings.exposure_time_s = 5
    engine.estimate(model)
    assert json.loads(driver.estimate.call_args.args[1])["exposure_time_s"] == 5
    engine.slice(model, settings=DragonfruitSliceSettings(output=tmp_path))
    assert json.loads(driver.slice.call_args.args[1])["exposure_time_s"] == 5
    engine.export_project(model, output_file_path=project)
    assert (
        json.loads(driver.export_project.call_args.args[1])["exposure_time_s"]
        == 5
    )
    with pytest.raises(ValueError, match="material metadata"):
        engine.slice(
            model,
            settings=DragonfruitSliceSettings(
                output=tmp_path,
                job=SliceJob(metadata_json='{"material":"invalid"}'),
            ),
        )
    with pytest.raises(ValueError, match="start at one"):
        engine.preview_layers(tmp_path / "print.ctb", range(0, 1))
    prepared = tmp_path / "prepared.stl"
    prepared.touch()
    monkeypatch.setattr(
        engine.slicer,
        "_before_slice",
        Mock(return_value=((prepared,), None)),
    )
    engine.estimate(model)
    assert driver.estimate.call_args.args[0] == [prepared.resolve()]


def test_resin_estimate_rejects_inconsistent_totals_and_support_geometry(
    estimate,
):
    for schema in (EstimateSettings, DragonfruitSlicerSettings):
        for values in (
            {"support_tip_diameter_mm": 2},
            {"object_elevation_mm": 0},
            {"threads": 33},
        ):
            with pytest.raises(ValidationError):
                schema.model_validate(values)
    payload = {
        **estimate.model_dump(),
        "layers": 1,
        "model_triangle_count": 12,
        "support_count": 1,
        "support_strategy": "columns_v1",
        "calculation_time": 0.0,
        "material_ml": None,
        "model_material_ml": None,
        "support_material_ml": None,
    }
    assert Estimate.model_validate(payload).material_g == estimate.material_g
    with pytest.raises(ValidationError, match="model plus supports"):
        Estimate.model_validate({**payload, "material_g": 2})


@pytest.mark.parametrize(
    ("kind", "engine_type", "runtime_type", "call_type"),
    [
        ("prusa-fdm", PrusaSlicer, PSFDMSlicerSettings, PSFDMSliceSettings),
        ("prusa-sla", PrusaSlicerSLA, PSSLASlicerSettings, PSSLASliceSettings),
        (
            "orca",
            OrcaSlicer,
            OrcaSlicerBBLSlicerSettings,
            OrcaSlicerBBLSliceSettings,
        ),
        (
            "dragonfruit",
            DragonfruitSlicer,
            DragonfruitSlicerSettings,
            DragonfruitSliceSettings,
        ),
    ],
)
def test_partial_settings_preserve_instance_values(
    kind, engine_type, runtime_type, call_type, tmp_path
):
    if kind == "dragonfruit":
        engine = DragonfruitSlicer(
            slicer_settings=DragonfruitSlicerSettings(
                layer_height_mm=0.1,
                exposure_time_s=4,
                auto_supports=True,
                wait_before_exposure_s=2,
            )
        )
        overrides = DragonfruitSliceSettings(
            estimate=EstimateSettings(
                auto_supports=False,
                wait_before_exposure_s=0,
                layer_height_mm=0.2,
            ),
            job=SliceJob(layer_height_mm=0.15),
        )
        original = overrides.model_dump_json()
        effective = engine.slicer.configuration(overrides)
        assert effective.layer_height_mm == 0.15
        assert effective.exposure_time_s == 4
        assert effective.auto_supports is False
        assert effective.wait_before_exposure_s == 0
        assert overrides.model_dump_json() == original
        assert (
            engine.slicer.configuration(
                DragonfruitSliceSettings(estimate=None)
            ).auto_supports
            is True
        )
        return

    if kind == "orca":
        engine = OrcaSlicer(
            slicer_settings=OrcaSlicerBBLSlicerSettings(
                options=OrcaOptions(
                    layer_height=0.1,
                    enable_support=True,
                    top_shell_layers=3,
                    filament_retraction_length=[1.0, 2.0],
                ),
                process_options=OrcaSlicerProcessOptions(
                    layers_and_perimeters=OrcaLayers(
                        layer_height=0.2, wall_loops=4
                    )
                ),
                transform_options=OrcaTransformOptions(scale=2, rotate=45),
            )
        )
        overrides = OrcaSlicerBBLSliceSettings(
            printer=None,
            options=OrcaOptions(
                enable_support=False,
                top_shell_layers=0,
                filament_retraction_length=[None],
            ),
            process_options=OrcaSlicerProcessOptions(
                layers_and_perimeters=OrcaLayers(
                    layer_height=0.15, wall_loops=None
                )
            ),
            transform_options=OrcaTransformOptions(
                rotate=0, ensure_on_bed=False
            ),
        )
        original = (
            engine.slicer_settings.model_dump_json(),
            overrides.model_dump_json(),
        )
        effective = engine.slicer.resolve_settings(overrides)
        assert effective.printer == engine.slicer_settings.printer
        assert effective.process_options is not None
        assert effective.process_options.layers_and_perimeters is not None
        assert effective.options is not None
        assert effective.process_options.layers_and_perimeters.wall_loops == 4
        assert (
            effective.process_options.layers_and_perimeters.layer_height == 0.15
        )
        assert effective.options.filament_retraction_length == [None]
        assert effective.transform_options.scale == 2
        assert effective.transform_options.rotate == 0
        assert effective.transform_options.ensure_on_bed is False
        options = json.loads(engine.slicer.options_configuration(overrides))
        assert options["layer_height"] == "0.15"
        assert engine.slicer.priority_profiles((None, None, None), None) == []
        assert options["enable_support"] is False
        assert options["top_shell_layers"] == 0
        assert options["filament_retraction_length"] == [None]
        assert (
            engine.slicer_settings.model_dump_json(),
            overrides.model_dump_json(),
        ) == original
        with pytest.raises(ValueError, match="profile family"):
            engine.slicer.resolve_settings(OrcaSlicerPrusaSliceSettings())
        assert (
            engine.slicer.resolve_settings(None).model_dump()
            == engine.slicer_settings.model_dump()
        )
        assigned = OrcaSlicerBBLSliceSettings()
        assigned.transform_options.rotate = 0
        assigned.transform_options.ensure_on_bed = False
        effective = engine.slicer.resolve_settings(assigned)
        assert effective.transform_options.scale == 2
        assert effective.transform_options.rotate == 0
        assert effective.transform_options.ensure_on_bed is False
        return

    engine = engine_type(
        slicer_settings=runtime_type(
            options=PrusaOptions(
                layer_height=0.2,
                cooling=[True],
                filament_retract_length=[1.0, 2.0],
            ),
            transform_options=TransformOptions(scale=2, rotate=45),
        )
    )
    overrides = call_type(
        output=tmp_path,
        print_profile=None,
        options=PrusaOptions(cooling=[False], filament_retract_length=[None]),
        transform_options=TransformOptions(rotate=0, ensure_on_bed=False),
    )
    original = (
        engine.slicer_settings.model_dump_json(),
        overrides.model_dump_json(),
    )
    profiles, serialized = engine.slicer.configuration(overrides)
    assert len(profiles) == 3
    assert json.loads(serialized) == {
        "layer_height": 0.2,
        "cooling": [False],
        "filament_retract_length": [None],
    }
    assert json.loads(engine.slicer.transform_configuration(overrides)) == {
        "scale": 2,
        "rotate": 0,
        "ensure_on_bed": False,
    }
    assert (
        engine.slicer_settings.model_dump_json(),
        overrides.model_dump_json(),
    ) == original
    assert engine.slicer.configuration(None)[0] == profiles
    if kind == "prusa-fdm":
        engine.slicer_settings.layers_and_perimeters_options = PrusaLayers(
            perimeters=4,
            layer_height=0.3,
        )
        group_override = PSFDMSliceSettings(
            output=tmp_path,
            layers_and_perimeters_options=PrusaLayers(layer_height=0.15),
        )
        assert (
            json.loads(engine.slicer.configuration(group_override)[1])[
                "perimeters"
            ]
            == 4
        )
        assert (
            json.loads(engine.slicer.configuration(group_override)[1])[
                "layer_height"
            ]
            == 0.15
        )


@pytest.mark.parametrize(
    "transform",
    [
        TransformOptions(cut=0),
        TransformOptions(split=True),
    ],
)
def test_unsupported_transforms_fail_instead_of_silently_disappearing(
    transform,
):
    with pytest.raises(ValueError, match="not supported"):
        native_transforms(transform)


def test_disabled_split_is_a_noop():
    assert json.loads(native_transforms(TransformOptions(split=False))) == {}


@pytest.mark.parametrize(
    "settings_type",
    [
        OrcaSlicerBBLSliceSettings,
        OrcaSlicerBBLSlicerSettings,
        OrcaSlicerProcessOptions,
        OrcaSlicerFilamentOptions,
        OrcaTransformOptions,
        PSFDMSliceSettings,
        PSSLASliceSettings,
        DragonfruitSliceSettings,
    ],
)
def test_unknown_input_rejected(settings_type):
    # given
    invalid = {"unknown_setting": True}
    # when / then
    with pytest.raises(ValidationError, match="unknown_setting"):
        settings_type.model_validate(invalid)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("allow_multicolor_oneplate", True),
        ("convert_unit", True),
        ("assemble", True),
        ("repetitions", 1),
        ("skip_objects", [1]),
        ("clone_objects", [1]),
        ("scale", -2),
        ("scale", 0),
    ],
)
def test_invalid_orca_transform_names_field(field: str, value: int | list[int]):
    # given
    values = {field: value}
    # when / then
    with pytest.raises(ValidationError) as error:
        OrcaTransformOptions.model_validate(values)
    assert error.value.errors()[0]["loc"] == (field,)


def test_support_group_and_assignment():
    # given
    values = {"enable_support": True, "support_type": "tree(auto)"}
    # when
    options = OrcaSlicerProcessOptions.model_validate({"support": values})
    # then
    assert options.to_dict() == {
        "enable_support": "1",
        "support_type": "tree(auto)",
    }
    with pytest.raises(
        ValidationError, match=r"process_options\.support\.enable_support"
    ):
        OrcaSlicerProcessOptions.model_validate(values)
    assert options.support is not None
    with pytest.raises(ValidationError, match="support_threshold_angle"):
        options.support.support_threshold_angle = 91
    assert options.support.support_threshold_angle is None


@pytest.mark.parametrize(
    ("group", "field"),
    [
        ("advanced", "adaptive_layer_height"),
        ("advanced", "smooth_coefficient"),
        ("advanced", "internal_bridge_support_thickness"),
        ("speed", "overhang_totally_speed"),
        ("support", "support_threshold_angle"),
    ],
)
def test_invalid_process_option(group: str, field: str):
    # given
    values = {group: {field: 1.5}}
    # when / then
    with pytest.raises(ValidationError) as error:
        OrcaSlicerProcessOptions.model_validate(values)
    assert error.value.errors()[0]["loc"] == (group, field)
