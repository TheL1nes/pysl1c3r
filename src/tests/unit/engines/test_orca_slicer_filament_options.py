"""Filament overrides, checked against the generated OrcaSlicer definition.

Filament options are per-extruder vectors upstream, so they serialise as lists
of strings even for a single filament, and the same override set is applied to
every filament preset OrcaSlicer is given.
"""

from typing import Any

import pytest
from pydantic import ValidationError

from slicer_engine.core.exceptions.orca_slicer import (
    OrcaSlicerOptionScopeError,
)
from slicer_engine.core.schema.orca_slicer import (
    BaseOrcaSlicerFilamentOptions,
)
from slicer_engine.core.schema.orca_slicer_config import get_orca_slicer_config
from slicer_engine.core.types.orca_slicer.presets import OrcaSlicerPresetType
from slicer_engine.engines.orca_slicer.slice_files import override_preset
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.options import (
    OrcaSlicerFilamentOptions,
)


def filament_options(**options: Any) -> OrcaSlicerFilamentOptions:
    """Build the model from untyped kwargs (see the process-option twin)."""
    kwargs: dict[str, Any] = dict(options)
    return OrcaSlicerFilamentOptions(**kwargs)


class TestSerialization:
    def test_values_serialize_as_lists_of_strings(self) -> None:
        # given
        options = OrcaSlicerFilamentOptions(
            nozzle_temperature=[220],
            filament_flow_ratio=[0.98],
        )

        # when
        result = options.to_preset_overrides()

        # then
        assert result == {
            "nozzle_temperature": ["220"],
            "filament_flow_ratio": ["0.98"],
        }

    def test_bool_vectors_become_one_and_zero(self) -> None:
        # given
        options = OrcaSlicerFilamentOptions(slow_down_for_layer_cooling=[True])

        # when
        result = options.to_preset_overrides()

        # then
        assert result == {"slow_down_for_layer_cooling": ["1"]}

    def test_multiple_extruders_keep_their_order(self) -> None:
        # given
        options = OrcaSlicerFilamentOptions(nozzle_temperature=[220, 240])

        # when
        result = options.to_preset_overrides()

        # then
        assert result == {"nozzle_temperature": ["220", "240"]}

    def test_nothing_set_means_no_overrides(self) -> None:
        # given
        options = OrcaSlicerFilamentOptions()

        # then
        assert options.has_overrides is False
        assert options.to_preset_overrides() == {}


class TestValidation:
    def test_temperature_above_upstream_maximum_is_rejected(self) -> None:
        # given: upstream caps nozzle_temperature at max_temp = 1500
        # when / then
        with pytest.raises(ValidationError):
            filament_options(nozzle_temperature=[9000])

    def test_process_scoped_option_is_not_a_filament_field(self) -> None:
        # when / then
        with pytest.raises(ValidationError, match="layer_height"):
            filament_options(layer_height=0.2)

    def test_filament_prefixed_retraction_override_is_accepted(self) -> None:
        """Upstream exposes retraction at filament level as ``filament_*``.

        These are the nullable overrides generated in ``init_fff_params``; the
        unprefixed keys belong to the machine preset instead.
        """
        # when
        options = OrcaSlicerFilamentOptions(filament_retraction_length=[0.6])

        # then
        assert options.to_preset_overrides() == {
            "filament_retraction_length": ["0.6"]
        }

    def test_fields_match_the_definition(self) -> None:
        # given
        config_def = get_orca_slicer_config()

        # when
        declared = set(OrcaSlicerFilamentOptions.model_fields)

        # then
        assert declared == set(
            config_def.overridable_keys_of(OrcaSlicerPresetType.FILAMENT)
        )

    def test_subclass_declaring_a_process_option_is_rejected(self) -> None:
        # given
        class Options(BaseOrcaSlicerFilamentOptions):
            layer_height: float | None = None

        # when / then
        with pytest.raises(OrcaSlicerOptionScopeError):
            Options(layer_height=0.2)


class TestApplyFilamentOverrides:
    def test_no_options_leaves_the_presets_untouched(self) -> None:
        # given
        presets = [{"filament_type": "PLA"}]
        settings = OrcaSlicerBBLSliceSettings()

        # when
        result = [
            override_preset(preset, settings.filament_options)
            for preset in presets
        ]

        # then
        assert result == presets

    def test_overrides_are_applied_to_every_filament(self) -> None:
        # given
        presets = [{"filament_type": "PLA"}, {"filament_type": "PETG"}]
        settings = OrcaSlicerBBLSliceSettings(
            filament_options=OrcaSlicerFilamentOptions(nozzle_temperature=[230])
        )

        # when
        result = [
            override_preset(preset, settings.filament_options)
            for preset in presets
        ]

        # then
        assert result == [
            {"filament_type": "PLA", "nozzle_temperature": ["230"]},
            {"filament_type": "PETG", "nozzle_temperature": ["230"]},
        ]

    def test_input_is_not_mutated(self) -> None:
        # given
        presets = [{"filament_type": "PLA"}]
        settings = OrcaSlicerBBLSliceSettings(
            filament_options=OrcaSlicerFilamentOptions(nozzle_temperature=[230])
        )

        # when
        [
            override_preset(preset, settings.filament_options)
            for preset in presets
        ]

        # then
        assert presets == [{"filament_type": "PLA"}]
