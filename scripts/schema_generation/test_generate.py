import runpy
from typing import ClassVar, get_origin

import pytest
from pydantic import ValidationError

from pysl1c3r.schemas.engines.dragonfruit import EstimateSettings, SliceJob
from pysl1c3r.schemas.engines.dragonfruit.input import Settings, SliceJobV3

from .generate import (
    ROOT,
    FieldDefinition,
    NativeOption,
    cpp_models,
    render_model,
    rust_models,
    rust_type,
    write_models,
)

__all__: list[str] = []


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
        "retraction": NativeOption(
            kind="float",
            vector=True,
            nullable=True,
            has_default=True,
            default=[None],
            default_vector=True,
        ),
        "point_groups": NativeOption(
            kind="point_groups",
            vector=True,
            nullable=False,
            has_default=True,
            default=[[[1, 2], [3, 4]]],
            default_vector=True,
        ),
    }
    models, _ = cpp_models(
        metadata, "struct Estimate { double material_g = 0; };", engine
    )
    output = tmp_path / "input.py"
    write_models(output, models)
    schema = runpy.run_path(str(output))["PrintOptions"]
    assert get_origin(schema.__annotations__["model_config"]) is ClassVar
    settings = schema()
    assert settings.shortcut is None
    assert schema(shortcut=2).shortcut == 2
    assert settings.height == 0.2
    assert settings.profile == "none"
    assert settings.offsets == [(1, 2)]
    assert settings.retraction == [None]
    assert settings.point_groups == [[(1, 2), (3, 4)]]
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
