import pytest
from pydantic import TypeAdapter, ValidationError

from slicer_engine.core.utils.strings import FloatListType
from slicer_engine.engines.orca_slicer.slice_files import (
    _apply_process_overrides,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSliceSettings,
    OrcaSliceSliceResultSettings,
)
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    FuzzySkinOptions,
    OrcaSlicerProcessOptions,
    SupportOptions,
)


@pytest.mark.parametrize("by_alias", [False, True])
def test_fuzzy_distance_overrides_native_key_after_job_roundtrip(
    by_alias: bool,
) -> None:
    options = OrcaSlicerProcessOptions(
        fuzzy_skin=FuzzySkinOptions(fuzzy_skin_point_dist=0.4)
    )
    restored = OrcaSlicerProcessOptions.model_validate_json(
        options.model_dump_json(by_alias=by_alias)
    )
    assert restored.fuzzy_skin is not None
    assert restored.fuzzy_skin.fuzzy_skin_point_dist == 0.4
    profile = {"fuzzy_skin_point_distance": "0.8", "other": "unchanged"}
    assert _apply_process_overrides(
        profile, OrcaSlicerBBLSliceSettings(process_options=restored)
    ) == {"fuzzy_skin_point_distance": "0.4", "other": "unchanged"}
    assert FuzzySkinOptions().to_dict() == {}


@pytest.mark.parametrize(
    "value, expected",
    [
        ([0, 280.0], [0.0, 280.0]),
        ([15.0], [15.0]),
        ([], []),
        ("0,280", [0.0, 280.0]),
        ("15", [15.0]),
        ("0", []),
        ("", []),
    ],
)
def test_numeric_settings_accept_lists_and_legacy_text(
    value: object, expected: list[float]
) -> None:
    adapter = TypeAdapter(FloatListType)
    assert adapter.validate_python(value) == expected


@pytest.mark.parametrize("value", [["invalid"], {"value": 1}, None])
def test_invalid_numeric_settings_remain_invalid(value: object) -> None:
    with pytest.raises(ValidationError):
        TypeAdapter(FloatListType).validate_python(value)


@pytest.mark.parametrize(
    "deviation", ["0.01", "0.01,0.01", "0.01x0.01", (0.01, 0.01)]
)
def test_orca_24_result_fields_do_not_require_removed_settings(
    deviation: object,
) -> None:
    # Exercise the actual schema without inventing hundreds of unrelated values.
    # Required unrelated settings must still fail, while these fields validate.
    values = {
        "machine_max_junction_deviation": deviation,
        "flush_volumes_matrix": [0.0, 280.0],
        "flush_volumes_vector": [140.0],
        "wipe_tower_x": [15.0],
        "wipe_tower_y": [220.0],
        "wiping_volumes_extruders": [70.0],
    }
    with pytest.raises(ValidationError) as captured:
        OrcaSliceSliceResultSettings.model_validate(values)
    defaults = {
        "solid_infill_filament",
        "sparse_infill_filament",
        "tree_support_adaptive_layer_height",
        "wall_filament",
    }
    for error in captured.value.errors():
        assert error["type"] == "missing"
        assert error["loc"][0] not in values.keys() | defaults


def test_native_bed_option_survives_serialization_and_process_merge() -> None:
    options = OrcaSlicerProcessOptions(
        bed_type="Textured PEI Plate",
        support=SupportOptions(enable_support=True),
    )
    restored = OrcaSlicerProcessOptions.model_validate_json(
        options.model_dump_json()
    )
    assert restored.to_dict() == {
        "curr_bed_type": "Textured PEI Plate",
        "enable_support": "1",
    }
    process = {"curr_bed_type": "old", "other": "unchanged"}
    merged = _apply_process_overrides(
        process, OrcaSlicerBBLSliceSettings(process_options=restored)
    )
    assert merged == {
        "curr_bed_type": "Textured PEI Plate",
        "enable_support": "1",
        "other": "unchanged",
    }
    assert OrcaSlicerProcessOptions().to_dict() == {}


def test_removed_settings_defaults_and_explicit_values_are_not_overwritten() -> (
    None
):
    defaults = {
        "solid_infill_filament": True,
        "sparse_infill_filament": True,
        "tree_support_adaptive_layer_height": False,
        "wall_filament": 1,
    }
    for name, default in defaults.items():
        assert (
            OrcaSliceSliceResultSettings.model_fields[name].default == default
        )
    with pytest.raises(ValidationError) as captured:
        OrcaSliceSliceResultSettings.model_validate(
            {"wall_filament": "invalid"}
        )
    assert any(
        error["loc"] == ("wall_filament",) and error["type"] == "int_parsing"
        for error in captured.value.errors()
    )
