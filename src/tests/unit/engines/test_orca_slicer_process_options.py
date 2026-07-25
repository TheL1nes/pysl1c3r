"""Option overrides are checked against the generated OrcaSlicer definition.

These tests exist because OrcaSlicer itself reports none of these mistakes: an
unknown key is dropped by ``handle_legacy`` without a diagnostic, an option
written into the wrong preset file is never read, and both cases still produce
a successful slice using default values. The only way to catch them is to
compare against the option definition extracted from the OrcaSlicer sources.
"""

from typing import Any

import pytest
from pydantic import ValidationError

from slicer_engine.core.exceptions.orca_slicer import (
    InvalidOrcaOptionValueError,
    OrcaSlicerOptionScopeError,
    UnknownOrcaOptionError,
)
from slicer_engine.core.schema.orca_slicer import BaseOrcaSlicerProcessOptions
from slicer_engine.core.schema.orca_slicer_config import get_orca_slicer_config
from slicer_engine.core.types.orca_slicer.presets import OrcaSlicerPresetType
from slicer_engine.engines.orca_slicer.slice_files import override_preset
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.options import (
    OrcaSlicerMachineOptions,
    OrcaSlicerProcessOptions,
)


def process_options(**options: Any) -> OrcaSlicerProcessOptions:
    """Build the model from untyped kwargs.

    Several tests deliberately pass values the model rejects, which is the
    behaviour under test; going through an untyped dict keeps the static type
    checker from flagging them.
    """
    kwargs: dict[str, Any] = dict(options)
    return OrcaSlicerProcessOptions(**kwargs)


class TestSerialization:
    """Values are rendered the way a preset JSON stores them."""

    def test_only_set_fields_are_emitted(self) -> None:
        # given
        options = OrcaSlicerProcessOptions(wall_loops=3)

        # when
        result = options.to_preset_overrides()

        # then
        assert result == {"wall_loops": "3"}

    def test_bools_become_one_and_zero(self) -> None:
        # given / when
        enabled = OrcaSlicerProcessOptions(enable_support=True)
        disabled = OrcaSlicerProcessOptions(enable_support=False)

        # then
        assert enabled.to_preset_overrides() == {"enable_support": "1"}
        assert disabled.to_preset_overrides() == {"enable_support": "0"}

    def test_percent_options_keep_their_sign(self) -> None:
        """``ConfigOptionPercent::serialize`` always appends ``%``.

        A bare ``"15"`` in a percent field is read as a different value.
        """
        # given / when
        from_number = process_options(sparse_infill_density=15)
        from_string = process_options(sparse_infill_density="15%")

        # then
        assert from_number.to_preset_overrides() == {
            "sparse_infill_density": "15%"
        }
        assert from_string.to_preset_overrides() == {
            "sparse_infill_density": "15%"
        }

    def test_vector_options_serialize_as_lists_of_strings(self) -> None:
        # given
        options = OrcaSlicerMachineOptions(retraction_length=[0.5, 0.8])

        # when
        result = options.to_preset_overrides()

        # then
        assert result == {"retraction_length": ["0.5", "0.8"]}

    def test_nothing_set_means_no_overrides(self) -> None:
        # given
        options = OrcaSlicerProcessOptions()

        # then
        assert options.has_overrides is False
        assert options.to_preset_overrides() == {}


class TestRejectsMistakesOrcaSlicerWouldSwallow:
    def test_unknown_option_is_rejected(self) -> None:
        """``fuzzy_skin_point_dist`` never existed; the key is ``..._distance``."""
        # when / then
        with pytest.raises(ValidationError, match="fuzzy_skin_point_dist"):
            process_options(fuzzy_skin_point_dist=0.3)

    def test_correct_name_is_accepted(self) -> None:
        # when
        options = OrcaSlicerProcessOptions(fuzzy_skin_point_distance=0.3)

        # then
        assert options.to_preset_overrides() == {
            "fuzzy_skin_point_distance": "0.3"
        }

    def test_value_above_upstream_maximum_is_rejected(self) -> None:
        # given: upstream declares max = 5 for this option
        # when / then
        with pytest.raises(ValidationError):
            process_options(fuzzy_skin_point_distance=9)

    def test_percent_above_maximum_is_rejected(self) -> None:
        # when / then
        with pytest.raises(InvalidOrcaOptionValueError):
            process_options(sparse_infill_density=120)

    @pytest.mark.parametrize(
        ("option", "value"),
        [
            ("skirt_type", "draft_shield"),
            ("top_surface_pattern", "monotonic_line"),
            ("wall_sequence", "inner/outer/inner"),
        ],
    )
    def test_invalid_enum_values_are_rejected(
        self, option: str, value: str
    ) -> None:
        # when / then
        with pytest.raises(ValidationError):
            process_options(**{option: value})

    @pytest.mark.parametrize(
        ("option", "value"),
        [
            ("skirt_type", "combined"),
            ("top_surface_pattern", "monotonicline"),
            ("wall_sequence", "inner-outer-inner wall"),
            ("sparse_infill_pattern", "zigzag"),
        ],
    )
    def test_upstream_enum_values_are_accepted(
        self, option: str, value: str
    ) -> None:
        # when
        options = process_options(**{option: value})

        # then
        assert options.to_preset_overrides() == {option: value}

    def test_machine_scoped_option_is_not_a_process_field(self) -> None:
        """Retraction lives in ``extruder_option_keys``, i.e. the machine preset."""
        # when / then
        with pytest.raises(ValidationError, match="retraction_length"):
            process_options(retraction_length=[0.5])

    def test_same_option_is_accepted_on_the_machine_model(self) -> None:
        # when
        options = OrcaSlicerMachineOptions(retraction_length=[0.5])

        # then
        assert options.to_preset_overrides() == {"retraction_length": ["0.5"]}


class TestScopePartitioning:
    """Each generated model covers exactly its preset type's key space."""

    @pytest.mark.parametrize(
        ("model", "preset_type"),
        [
            (OrcaSlicerProcessOptions, OrcaSlicerPresetType.PROCESS),
            (OrcaSlicerMachineOptions, OrcaSlicerPresetType.MACHINE),
        ],
    )
    def test_fields_match_the_definition(self, model, preset_type) -> None:
        # given
        config_def = get_orca_slicer_config()

        # when
        declared = set(model.model_fields)

        # then
        assert declared == set(config_def.overridable_keys_of(preset_type))

    def test_overridable_scopes_do_not_overlap(self) -> None:
        """Only structural keys (``inherits``, compatibility) are shared.

        Every other option belongs to exactly one preset type, so an override
        can never be ambiguous about which file it must be written into.
        """
        # given
        config_def = get_orca_slicer_config()

        # when
        process = config_def.overridable_keys_of(OrcaSlicerPresetType.PROCESS)
        filament = config_def.overridable_keys_of(OrcaSlicerPresetType.FILAMENT)
        machine = config_def.overridable_keys_of(OrcaSlicerPresetType.MACHINE)

        # then
        assert not process & filament
        assert not process & machine
        assert not filament & machine


class TestApplyProcessOverrides:
    def test_no_options_leaves_the_preset_untouched(self) -> None:
        # given
        preset = {"layer_height": "0.2"}
        settings = OrcaSlicerBBLSliceSettings()

        # when
        result = override_preset(preset, settings.process_options)

        # then
        assert result == preset

    def test_overrides_win_over_the_resolved_preset(self) -> None:
        # given
        preset = {"layer_height": "0.2", "wall_loops": "2"}
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(wall_loops=4)
        )

        # when
        result = override_preset(preset, settings.process_options)

        # then
        assert result == {"layer_height": "0.2", "wall_loops": "4"}

    def test_input_is_not_mutated(self) -> None:
        # given
        preset = {"wall_loops": "2"}
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(wall_loops=4)
        )

        # when
        override_preset(preset, settings.process_options)

        # then
        assert preset == {"wall_loops": "2"}


class TestApplyMachineOverrides:
    def test_machine_overrides_land_in_the_printer_preset(self) -> None:
        # given
        preset = {"printer_model": "X1C", "retraction_length": ["0.8"]}
        settings = OrcaSlicerBBLSliceSettings(
            machine_options=OrcaSlicerMachineOptions(retraction_length=[0.5])
        )

        # when
        result = override_preset(preset, settings.machine_options)

        # then
        assert result == {
            "printer_model": "X1C",
            "retraction_length": ["0.5"],
        }

    def test_no_machine_options_leaves_the_preset_untouched(self) -> None:
        # given
        preset = {"printer_model": "X1C"}
        settings = OrcaSlicerBBLSliceSettings()

        # when
        result = override_preset(preset, settings.machine_options)

        # then
        assert result == preset


class TestSettingsIntegration:
    def test_option_models_default_to_none(self) -> None:
        # given / when
        settings = OrcaSlicerBBLSliceSettings()

        # then
        assert settings.process_options is None
        assert settings.filament_options is None
        assert settings.machine_options is None

    def test_settings_accept_all_three_override_channels(self) -> None:
        # given / when
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(wall_loops=3),
            machine_options=OrcaSlicerMachineOptions(z_hop=[0.4]),
        )

        # then
        assert settings.process_options is not None
        assert settings.machine_options is not None
        assert settings.machine_options.to_preset_overrides() == {
            "z_hop": ["0.4"]
        }


class TestHandWrittenSubclassesAreChecked:
    """The generated models cannot express these mistakes; subclasses can.

    A model declaring an option that does not exist, or one belonging to a
    different preset file, is caught when it is constructed rather than
    producing a slice that silently used the default.
    """

    def test_option_that_does_not_exist(self) -> None:
        # given
        class Options(BaseOrcaSlicerProcessOptions):
            not_a_real_option: int | None = None

        # when / then
        with pytest.raises(UnknownOrcaOptionError):
            Options(not_a_real_option=1)

    def test_option_belonging_to_another_preset(self) -> None:
        # given
        class Options(BaseOrcaSlicerProcessOptions):
            retraction_length: list[float] | None = None

        # when / then
        with pytest.raises(OrcaSlicerOptionScopeError):
            Options(retraction_length=[0.5])

    def test_structural_key_cannot_be_overridden(self) -> None:
        # given
        class Options(BaseOrcaSlicerProcessOptions):
            inherits: str | None = None

        # when / then
        with pytest.raises(UnknownOrcaOptionError):
            Options(inherits="fdm_process_bbl_0.20")
