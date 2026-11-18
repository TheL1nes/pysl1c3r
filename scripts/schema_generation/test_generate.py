import runpy

import pytest
from pydantic import ValidationError

from pysl1c3r.schemas.engines.dragonfruit import EstimateSettings, SliceJob
from pysl1c3r.schemas.engines.dragonfruit.input import Settings, SliceJobV3
from pysl1c3r.schemas.engines.orca_slicer.output import (
    PreviewObject as OrcaPreviewObject,
)
from pysl1c3r.schemas.engines.orca_slicer.output import (
    PreviewPart as OrcaPreviewPart,
)
from pysl1c3r.schemas.engines.prusa_slicer.output import (
    PreviewObject as PrusaPreviewObject,
)
from pysl1c3r.schemas.engines.prusa_slicer.output import (
    PreviewPart as PrusaPreviewPart,
)

from .generate import (
    ROOT,
    FieldDefinition,
    NativeOption,
    cpp_models,
    cpp_outputs,
    render_model,
    rust_models,
    rust_type,
    write_models,
)

__all__: list[str] = []


@pytest.mark.parametrize("slicer", ["prusa_slicer", "orca_slicer"])
def test_checked_in_cpp_outputs_match_native_header(tmp_path, slicer):
    generated = tmp_path / "output.py"
    write_models(
        generated, cpp_outputs((ROOT / "src/native/api.hpp").read_text())
    )
    checked_in = ROOT / "src/pysl1c3r/schemas/engines" / slicer / "output.py"
    assert checked_in.read_bytes() == generated.read_bytes()


@pytest.mark.parametrize(
    ("object_model", "part_model"),
    [
        (PrusaPreviewObject, PrusaPreviewPart),
        (OrcaPreviewObject, OrcaPreviewPart),
    ],
)
def test_cpp_output_types_match_native_header(
    tmp_path, object_model, part_model
):
    header = (ROOT / "src/native/api.hpp").read_text()
    output = tmp_path / "output.py"
    write_models(output, cpp_outputs(header))
    models = runpy.run_path(str(output))
    assert (
        models["MaterialAssignment"](
            object_index=0, part_index=None, filament_slot=1
        ).filament_slot
        == 1
    )
    assert models["ProfileCompatibility"](
        errors=[("printer", "incompatible")], checked=True
    ).errors == [("printer", "incompatible")]
    with pytest.raises(ValidationError):
        models["GCodeMove"](
            layer=0, tool=0, extrusion=True, start=(0, 0), end=(0, 0, 0)
        )
    part = part_model(part_index=0, name="none", role="none")
    item = object_model(
        object_index=0, name="none", instance_count=1, parts=[part]
    )
    assert item.name == item.parts[0].name == item.parts[0].role == "none"


@pytest.mark.parametrize("engine", ["prusaslicer", "orcaslicer"])
def test_cpp_registry_defaults_bounds_vectors_and_literal_none(
    engine, tmp_path
):
    metadata = {
        "shortcut": NativeOption(
            kind="int", vector=False, nullable=False, has_default=False
        ),
        "height": NativeOption(
            kind="float",
            vector=False,
            nullable=False,
            has_default=True,
            default=0.2,
            minimum=0,
        ),
        "profile": NativeOption(
            kind="str",
            vector=False,
            nullable=False,
            has_default=True,
            default="none",
        ),
        "mode": NativeOption(
            kind="enum",
            vector=False,
            nullable=False,
            has_default=True,
            default="a",
            enum=["a", "b"],
        ),
        "offsets": NativeOption(
            kind="point2",
            vector=True,
            nullable=False,
            has_default=True,
            default=[[1, 2]],
            default_vector=True,
        ),
        "areas": NativeOption(
            kind="point2_group",
            vector=True,
            nullable=False,
            has_default=True,
            default=[[[0, 0], [10, 0], [10, 10]]],
            default_vector=True,
        ),
        "groups": NativeOption(
            kind="int_group",
            vector=True,
            nullable=False,
            has_default=True,
            default=[[1, 2], [3]],
            default_vector=True,
        ),
        "retraction": NativeOption(
            kind="float",
            vector=True,
            nullable=True,
            has_default=True,
            default=[None],
            default_vector=True,
        ),
    }
    models, _ = cpp_models(
        metadata, "struct Estimate { double material_g = 0; };", engine
    )
    output = tmp_path / "input.py"
    write_models(output, models)
    schema = runpy.run_path(str(output))["PrintOptions"]
    settings = schema()
    assert settings.shortcut is None
    assert schema(shortcut=2).shortcut == 2
    assert settings.height == 0.2
    assert settings.profile == "none"
    assert settings.offsets == [(1, 2)]
    assert settings.areas == [[(0, 0), (10, 0), (10, 10)]]
    assert settings.groups == [[1, 2], [3]]
    assert settings.retraction == [None]
    for invalid in (
        {"height": -1},
        {"mode": "unknown"},
        {"offsets": [(1, 2, 3)]},
        {"height": None},
    ):
        with pytest.raises(ValidationError):
            schema(**invalid)
    before = output.read_bytes()
    write_models(output, models)
    assert output.read_bytes() == before


def test_rust_native_types_defaults_aliases_and_required_fields(tmp_path):
    inputs, outputs = rust_models(ROOT / "src/native/dragonfruit")
    path = tmp_path / "input.py"
    write_models(path, inputs)
    models = runpy.run_path(str(path))
    settings = models["Settings"].model_validate_json(
        EstimateSettings().model_dump_json()
    )
    assert (
        Settings.model_validate_json(
            EstimateSettings().model_dump_json()
        ).model_dump()
        == settings.model_dump()
    )
    assert settings.material_density_g_ml == 1.1
    with pytest.raises(ValidationError):
        models["Settings"]()
    job = models["SliceJobV3"].model_validate_json(SliceJob().model_dump_json())
    assert (
        SliceJobV3.model_validate_json(
            SliceJob().model_dump_json()
        ).model_dump()
        == job.model_dump()
    )
    assert job.x_packing_mode == "none"
    assert job.anti_aliasing_level == "Off"
    assert job.blur_brush_sigma_x == 0.5
    values = job.model_dump()
    del values["blur_brush_sigma_x"]
    assert (
        models["SliceJobV3"](**values, blur_brush_sigma=1.5).blur_brush_sigma_x
        == 1.5
    )
    for invalid in (
        {"source_width_px": 2**32},
        {"z_blend_custom_lut": [256]},
        {"source_width_px": -1},
    ):
        with pytest.raises(ValidationError):
            models["SliceJobV3"].model_validate({**job.model_dump(), **invalid})
    write_models(tmp_path / "output.py", outputs)
    assert set(runpy.run_path(str(tmp_path / "output.py"))["__all__"]) == {
        "Estimate",
        "ModelInfo",
    }
    with pytest.raises(ValueError, match="Unsupported native Rust"):
        rust_type("HashMap<String, Value>")


def test_native_output_preserves_empty_strings_and_nullable_values(tmp_path):
    fields = [
        FieldDefinition("path", "str"),
        FieldDefinition("mesh", "Path | None"),
    ]
    path = tmp_path / "output.py"
    write_models(path, [render_model("Result", fields, "BaseSlicerResult")])
    model = runpy.run_path(str(path))["Result"]
    assert model(path="", mesh=None).path == ""
    with pytest.raises(ValidationError):
        model(path="")
