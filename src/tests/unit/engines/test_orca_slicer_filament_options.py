"""Unit tests for OrcaSlicer filament options — conversion and merging logic."""

from slicer_engine.engines.orca_slicer.slice_files import (
    _apply_filament_overrides,
)
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.options.filament_options import (
    CoolingFanOptions,
    ExhaustFanOptions,
    FilamentFlowOptions,
    FilamentPropertiesOptions,
    FilamentRetractionOptions,
    OrcaSlicerFilamentOptions,
    TemperatureOptions,
)


class TestFilamentCategoriesToDict:
    """Tests that each filament option category converts to correct OrcaSlicer JSON keys."""

    def test_cooling_fan(self) -> None:
        # given / when
        result = CoolingFanOptions(
            fan_min_speed=30,
            fan_max_speed=100,
            slow_down_for_layer_cooling=True,
        ).to_dict()

        # then
        assert result == {
            "fan_min_speed": "30",
            "fan_max_speed": "100",
            "slow_down_for_layer_cooling": "1",
        }

    def test_exhaust_fan(self) -> None:
        # given / when
        result = ExhaustFanOptions(
            activate_air_filtration=True, during_print_exhaust_fan_speed=70
        ).to_dict()

        # then
        assert result == {
            "activate_air_filtration": "1",
            "during_print_exhaust_fan_speed": "70",
        }

    def test_temperature_single_extruder(self) -> None:
        # given / when
        result = TemperatureOptions(
            nozzle_temperature=[210], hot_plate_temp=[60]
        ).to_dict()

        # then
        assert result == {
            "nozzle_temperature": ["210"],
            "hot_plate_temp": ["60"],
        }

    def test_temperature_multi_extruder(self) -> None:
        # given / when
        result = TemperatureOptions(nozzle_temperature=[210, 220]).to_dict()

        # then
        assert result["nozzle_temperature"] == ["210", "220"]

    def test_filament_flow(self) -> None:
        # given / when
        result = FilamentFlowOptions(
            filament_flow_ratio=[0.98], filament_max_volumetric_speed=[15.0]
        ).to_dict()

        # then
        assert result == {
            "filament_flow_ratio": ["0.98"],
            "filament_max_volumetric_speed": ["15.0"],
        }

    def test_filament_retraction_bool_in_list(self) -> None:
        # given / when
        result = FilamentRetractionOptions(
            filament_retraction_length=[0.8], filament_wipe=[True]
        ).to_dict()

        # then
        assert result == {
            "filament_retraction_length": ["0.8"],
            "filament_wipe": ["1"],
        }

    def test_filament_properties_string_in_list(self) -> None:
        # given / when
        result = FilamentPropertiesOptions(
            filament_type=["PLA"], filament_density=[1.24]
        ).to_dict()

        # then
        assert result == {
            "filament_type": ["PLA"],
            "filament_density": ["1.24"],
        }


class TestCombinedFilamentOptions:
    """Tests for OrcaSlicerFilamentOptions aggregator."""

    def test_merges_categories(self) -> None:
        # given
        opts = OrcaSlicerFilamentOptions(
            cooling_fan=CoolingFanOptions(fan_max_speed=100),
            temperature=TemperatureOptions(nozzle_temperature=[215]),
            filament_flow=FilamentFlowOptions(filament_flow_ratio=[0.95]),
        )

        # when
        result = opts.to_dict()

        # then
        assert result == {
            "fan_max_speed": "100",
            "nozzle_temperature": ["215"],
            "filament_flow_ratio": ["0.95"],
        }

    def test_empty_returns_empty_dict(self) -> None:
        # given / when / then
        assert OrcaSlicerFilamentOptions().to_dict() == {}

    def test_has_overrides(self) -> None:
        # given / when / then
        assert (
            OrcaSlicerFilamentOptions(
                cooling_fan=CoolingFanOptions(fan_max_speed=100)
            ).has_overrides
            is True
        )
        assert OrcaSlicerFilamentOptions().has_overrides is False

    def test_all_categories(self) -> None:
        """All 6 filament option categories should contribute to merged dict."""
        # given
        opts = OrcaSlicerFilamentOptions(
            cooling_fan=CoolingFanOptions(fan_max_speed=100),
            exhaust_fan=ExhaustFanOptions(activate_air_filtration=True),
            temperature=TemperatureOptions(nozzle_temperature=[210]),
            filament_flow=FilamentFlowOptions(filament_flow_ratio=[1.0]),
            filament_retraction=FilamentRetractionOptions(
                filament_retraction_length=[0.8]
            ),
            filament_properties=FilamentPropertiesOptions(
                filament_type=["PLA"]
            ),
        )

        # when
        result = opts.to_dict()

        # then
        assert len(result) == 6


class TestApplyFilamentOverrides:
    """Tests for _apply_filament_overrides merging logic."""

    def test_noop_when_no_options(self) -> None:
        # given
        dicts = [{"nozzle_temperature": ["200"]}]
        settings = OrcaSlicerBBLSliceSettings(filament_options=None)

        # when / then
        assert _apply_filament_overrides(dicts, settings) == dicts

    def test_noop_when_no_overrides(self) -> None:
        # given
        dicts = [{"nozzle_temperature": ["200"]}]
        settings = OrcaSlicerBBLSliceSettings(
            filament_options=OrcaSlicerFilamentOptions()
        )

        # when / then
        assert _apply_filament_overrides(dicts, settings) == dicts

    def test_adds_new_keys(self) -> None:
        # given
        dicts = [{"nozzle_temperature": ["200"]}]
        settings = OrcaSlicerBBLSliceSettings(
            filament_options=OrcaSlicerFilamentOptions(
                cooling_fan=CoolingFanOptions(fan_max_speed=80),
            )
        )

        # when
        result = _apply_filament_overrides(dicts, settings)

        # then
        assert result[0]["nozzle_temperature"] == ["200"]
        assert result[0]["fan_max_speed"] == "80"

    def test_applied_to_all_filaments(self) -> None:
        # given
        dicts = [{"filament_type": ["PLA"]}, {"filament_type": ["ABS"]}]
        settings = OrcaSlicerBBLSliceSettings(
            filament_options=OrcaSlicerFilamentOptions(
                cooling_fan=CoolingFanOptions(fan_max_speed=50),
            )
        )

        # when
        result = _apply_filament_overrides(dicts, settings)

        # then
        assert len(result) == 2
        assert result[0]["fan_max_speed"] == "50"
        assert result[1]["fan_max_speed"] == "50"

    def test_does_not_mutate_input(self) -> None:
        # given
        dicts = [{"nozzle_temperature": ["200"]}]
        original = [d.copy() for d in dicts]
        settings = OrcaSlicerBBLSliceSettings(
            filament_options=OrcaSlicerFilamentOptions(
                cooling_fan=CoolingFanOptions(fan_max_speed=100),
            )
        )

        # when
        _apply_filament_overrides(dicts, settings)

        # then
        assert dicts == original


class TestSettingsIntegration:
    """Integration: filament_options wired into OrcaSlicerBBLSliceSettings."""

    def test_settings_accepts_filament_options(self) -> None:
        # given
        settings = OrcaSlicerBBLSliceSettings(
            filament_options=OrcaSlicerFilamentOptions(
                cooling_fan=CoolingFanOptions(fan_max_speed=80),
                temperature=TemperatureOptions(nozzle_temperature=[215]),
            ),
        )

        # when / then
        assert settings.filament_options is not None
        assert settings.filament_options.cooling_fan is not None
        assert settings.filament_options.cooling_fan.fan_max_speed == 80

    def test_settings_defaults_to_none(self) -> None:
        # given / when / then
        assert OrcaSlicerBBLSliceSettings().filament_options is None

    def test_to_dict_via_settings(self) -> None:
        # given
        settings = OrcaSlicerBBLSliceSettings(
            filament_options=OrcaSlicerFilamentOptions(
                cooling_fan=CoolingFanOptions(
                    fan_min_speed=20, fan_max_speed=100
                ),
                exhaust_fan=ExhaustFanOptions(activate_air_filtration=True),
            ),
        )

        # when
        assert settings.filament_options is not None
        result = settings.filament_options.to_dict()

        # then
        assert result == {
            "fan_min_speed": "20",
            "fan_max_speed": "100",
            "activate_air_filtration": "1",
        }

    def test_temperature_override_with_profiles(self) -> None:
        """Temperature override with full profiles produces correct dict."""
        # given
        settings = OrcaSlicerBBLSliceSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle",
            process="0.20mm Standard @BBL X1C",
            filaments=["Bambu PLA Basic @BBL X1C"],
            filament_options=OrcaSlicerFilamentOptions(
                temperature=TemperatureOptions(nozzle_temperature=[230]),
            ),
        )

        # when
        assert settings.filament_options is not None
        result = settings.filament_options.to_dict()

        # then
        assert result == {"nozzle_temperature": ["230"]}

    def test_cooling_override_with_profiles(self) -> None:
        """Cooling fan override with full profiles produces correct dict."""
        # given
        settings = OrcaSlicerBBLSliceSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle",
            process="0.20mm Standard @BBL X1C",
            filaments=["Bambu PLA Basic @BBL X1C"],
            filament_options=OrcaSlicerFilamentOptions(
                cooling_fan=CoolingFanOptions(
                    fan_min_speed=60, fan_max_speed=100
                ),
            ),
        )

        # when
        assert settings.filament_options is not None
        result = settings.filament_options.to_dict()

        # then
        assert result == {"fan_min_speed": "60", "fan_max_speed": "100"}

    def test_combined_filament_override_with_profiles(self) -> None:
        """Combined temperature + cooling override produces correct dict."""
        # given
        settings = OrcaSlicerBBLSliceSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle",
            process="0.20mm Standard @BBL X1C",
            filaments=["Bambu PLA Basic @BBL X1C"],
            filament_options=OrcaSlicerFilamentOptions(
                temperature=TemperatureOptions(nozzle_temperature=[220]),
                cooling_fan=CoolingFanOptions(fan_max_speed=80),
            ),
        )

        # when
        assert settings.filament_options is not None
        result = settings.filament_options.to_dict()

        # then
        assert result == {
            "nozzle_temperature": ["220"],
            "fan_max_speed": "80",
        }
