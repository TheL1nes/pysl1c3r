import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSliceSettings,
)
from slicer_engine.utils import (
    generate_cli_args_for_slicer,
)


def test_settings_serialize_cli_flags_and_metadata():
    metadata = {"name": "Resin with spaces", "exposure": 2.5, "enabled": False}
    args = generate_cli_args_for_slicer(
        DragonfruitSliceSettings(
            layer_height=0.05,
            mirror_x=True,
            mirror_y=False,
            metadata_json=metadata,
            source_width_px=1920,
        )
    )
    assert "--layer-height=0.05" in args
    assert "--source-width-px=1920" in args
    assert "--mirror-x" in args
    assert not any(arg.startswith("--mirror-y") for arg in args)
    assert json.loads(args[args.index("--metadata-json") + 1]) == metadata
    assert generate_cli_args_for_slicer(DragonfruitSliceSettings()) == []


def test_job_rejects_explicit_default_slicing_flags(tmp_path: Path):
    job = tmp_path / "job.json"
    job.write_text("{}")
    with pytest.raises(ValidationError, match="cannot be combined"):
        DragonfruitSliceSettings(job=job, mirror_x=False)


@pytest.fixture
def quote_settings():
    from slicer_engine.schemas.engines.dragonfruit import (
        DragonfruitEstimateSettings,
    )

    return DragonfruitEstimateSettings(
        material_density_g_ml=1.1,
        exposure_time_s=2,
        bottom_exposure_time_s=30,
        bottom_layer_count=2,
        lift_distance_mm=5,
        lift_speed_mm_min=60,
        retract_speed_mm_min=120,
    )


@pytest.fixture
def engine(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from slicer_engine import DragonfruitSlicer
    from slicer_engine.schemas.engines.dragonfruit import (
        DragonfruitSlicerSettings,
    )

    slicer = DragonfruitSlicer(
        slicer_settings=DragonfruitSlicerSettings(slicer_path=Path("/bin/true"))
    )
    monkeypatch.setattr(
        slicer._model_info,
        "info",
        AsyncMock(return_value=[SimpleNamespace(min_z=0)]),
    )
    return slicer


async def test_invalid_inputs_are_rejected_before_running_cli(
    engine, quote_settings, tmp_path
):
    model = tmp_path / "model.stl"
    model.touch()
    with pytest.raises(ValueError, match="At least one input"):
        await engine.estimate()
    with pytest.raises(ValueError, match="exactly one"):
        await engine.slice(model, model)
    with pytest.raises(ValueError, match="stl output"):
        await engine.estimate(
            model, settings=quote_settings, output_mesh=tmp_path / "out.obj"
        )
    with pytest.raises(FileNotFoundError):
        await engine.estimate(
            model,
            settings=quote_settings,
            output_mesh=tmp_path / "missing/out.stl",
        )
    with pytest.raises(ValueError, match="3mf output"):
        await engine.export_project(
            model, output_file_path=tmp_path / "out.obj"
        )
    with pytest.raises(FileNotFoundError):
        await engine.export_project(
            model, output_file_path=tmp_path / "missing/out.3mf"
        )
    with pytest.raises(ValueError, match="at least 1"):
        await engine.preview_layer(
            model, layer=0, output_file_path=tmp_path / "preview.png"
        )
    with pytest.raises(ValueError, match="At least one layer"):
        await engine.preview_layers(model, layers=[], output_directory=tmp_path)
    with pytest.raises(ValidationError):
        await engine.preview_layers(
            model, layers=[1, 0], output_directory=tmp_path
        )


@pytest.mark.parametrize(
    ("operation", "responses", "steps"),
    [
        ("slice", [(2, "", "slice failed")], ["slice", "run"]),
        ("export", [(2, "", "read failed")], ["mesh", "read-stl"]),
        (
            "export",
            [(0, "", ""), (2, "", "export failed")],
            ["mesh", "export-3mf"],
        ),
        ("preview", [(2, "", "preview failed")], ["slice", "preview-layer"]),
    ],
)
async def test_command_failures_keep_exit_code_and_context(
    engine, operation, responses, steps, tmp_path, monkeypatch
):
    from unittest.mock import AsyncMock

    from slicer_engine.core import DragonfruitSlicerError

    model = tmp_path / "model.stl"
    model.touch()
    run = AsyncMock(side_effect=responses)
    module = "project_exporter" if operation == "export" else "slicer"
    monkeypatch.setattr(
        f"slicer_engine.engines.dragonfruit.{module}.run_exec", run
    )
    monkeypatch.setattr("slicer_engine.engines.dragonfruit.mesh.run_exec", run)
    with pytest.raises(DragonfruitSlicerError) as error:
        if operation == "slice":
            await engine.slice(model)
        elif operation == "export":
            await engine.export_project(
                model, output_file_path=tmp_path / "out.3mf"
            )
        else:
            await engine.preview_layer(
                model, layer=1, output_file_path=tmp_path / "preview.png"
            )
    assert error.value.status_code == 2
    assert error.value.slicer_steps == steps
    assert error.value.detail == responses[-1][2]


async def test_success_without_exported_file_is_an_error(
    engine, tmp_path, monkeypatch
):
    from unittest.mock import AsyncMock

    run = AsyncMock(return_value=(0, "", ""))
    monkeypatch.setattr(
        "slicer_engine.engines.dragonfruit.project_exporter.run_exec", run
    )
    monkeypatch.setattr(
        "slicer_engine.engines.dragonfruit.slicer.run_exec", run
    )
    positions = tmp_path / "positions.bin"
    positions.touch()
    with pytest.raises(FileNotFoundError):
        await engine.export_project(
            positions, output_file_path=tmp_path / "out.3mf"
        )
    assert run.await_args is not None
    assert run.await_args.args[1:3] == ("mesh", "export-3mf")
    with pytest.raises(FileNotFoundError):
        await engine.preview_layer(
            positions, layer=1, output_file_path=tmp_path / "out.png"
        )


@pytest.mark.parametrize(
    "change", [{"support_spacing_mm": 1}, {"object_elevation_mm": 0}]
)
def test_support_geometry_cannot_overlap_or_have_zero_height(
    quote_settings, change
):
    with pytest.raises(ValidationError):
        type(quote_settings).model_validate(
            {**quote_settings.model_dump(), **change}
        )


def test_inconsistent_material_totals_fail():
    from slicer_engine.schemas.engines.dragonfruit import DragonfruitEstimate

    with pytest.raises(ValidationError, match="model plus supports"):
        DragonfruitEstimate.model_validate(
            dict(
                material_g=5,
                material_ml=5,
                model_material_g=1,
                model_material_ml=1,
                support_material_g=2,
                support_material_ml=2,
                estimated_print_time=60,
                layers=10,
                support_count=2,
                support_strategy="columns_v1",
                calculation_time=0.01,
            )
        )
