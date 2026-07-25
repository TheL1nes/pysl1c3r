"""The settings a slice reports back are the same options, read backwards.

They are generated from the registry rather than hand-listed, which is what
previously left 91 of 540 fields carrying a type the OrcaSlicer sources
contradict (``alternate_extra_wall`` declared ``int`` for a ``coBool``,
``brim_width`` declared ``int`` for a ``coFloat``, and so on).
"""

import pytest

from slicer_engine.core.schema.orca_slicer_config import get_orca_slicer_config
from slicer_engine.core.types.orca_slicer.presets import OrcaSlicerPresetType
from slicer_engine.schemas.engines.orca_slicer.options import (
    OrcaSlicerSliceResultSettings,
)


class TestParsingWhatOrcaSlicerReports:
    """Every value arrives as a C++-serialised string from the G-code."""

    @pytest.mark.parametrize(
        ("key", "reported", "expected"),
        [
            ("layer_height", "0.2", 0.2),
            ("wall_loops", "3", 3),
            ("spiral_mode", "0", False),
            ("enable_support", "1", True),
            ("sparse_infill_density", "15%", 15.0),
            ("small_perimeter_speed", "50%", 50.0),
            ("seam_position", "aligned", "aligned"),
        ],
    )
    def test_scalar_values(
        self, key: str, reported: str, expected: object
    ) -> None:
        # when
        settings = OrcaSlicerSliceResultSettings.model_validate({key: reported})

        # then
        assert getattr(settings, key) == expected

    def test_per_extruder_values_are_comma_joined(self) -> None:
        """A second extruder is what broke the hand-written scalar fields."""
        # when
        settings = OrcaSlicerSliceResultSettings.model_validate(
            {"nozzle_temperature": "220,215", "retraction_length": "0.8,0.5"}
        )

        # then
        assert settings.nozzle_temperature == [220.0, 215.0]
        assert settings.retraction_length == [0.8, 0.5]

    def test_nil_becomes_none(self) -> None:
        # when
        settings = OrcaSlicerSliceResultSettings.model_validate(
            {"before_layer_change_gcode": "nil"}
        )

        # then
        assert settings.before_layer_change_gcode is None

    def test_unset_options_are_absent_rather_than_invented(self) -> None:
        # when
        settings = OrcaSlicerSliceResultSettings.model_validate(
            {"layer_height": "0.2"}
        )

        # then
        assert settings.to_dict() == {"layer_height": 0.2}
        assert settings.wall_loops is None

    def test_an_option_from_a_newer_version_does_not_fail_the_slice(
        self,
    ) -> None:
        """The slice already succeeded; an extra comment is not a reason to fail."""
        # when
        settings = OrcaSlicerSliceResultSettings.model_validate(
            {"layer_height": "0.2", "option_added_after_2_3_1": "whatever"}
        )

        # then
        assert settings.layer_height == 0.2


class TestFieldsComeFromTheSources:
    def test_types_match_the_registry(self) -> None:
        """Spot-checks of the options the hand-written model got wrong."""
        # given
        config_def = get_orca_slicer_config()

        # then
        assert config_def.options["alternate_extra_wall"].value_kind == "bool"
        assert config_def.options["brim_width"].value_kind == "float"
        assert config_def.options["enforce_support_layers"].value_kind == "int"

    @pytest.mark.parametrize(
        ("key", "reported", "expected"),
        [
            ("alternate_extra_wall", "1", True),
            ("brim_width", "5.5", 5.5),
            ("enforce_support_layers", "2", 2),
        ],
    )
    def test_those_options_now_parse_as_the_sources_declare(
        self, key: str, reported: str, expected: object
    ) -> None:
        # when
        settings = OrcaSlicerSliceResultSettings.model_validate({key: reported})

        # then
        assert getattr(settings, key) == expected

    def test_every_field_is_an_option_orca_slicer_knows(self) -> None:
        # given
        config_def = get_orca_slicer_config()

        # when
        declared = set(OrcaSlicerSliceResultSettings.model_fields)

        # then
        assert declared <= set(config_def.options)

    def test_the_overridable_options_can_all_be_read_back(self) -> None:
        """Whatever a caller may set must survive the round trip.

        An option that can be written but not read back would make a slice
        result silently incomplete.
        """
        # given
        config_def = get_orca_slicer_config()
        overridable = set[str]().union(
            *(
                config_def.overridable_keys_of(preset_type)
                for preset_type in OrcaSlicerPresetType
            )
        )

        # then
        assert overridable <= set(OrcaSlicerSliceResultSettings.model_fields)
