"""Unit tests for OrcaSlicer process options."""

import pytest
from pydantic import ValidationError

from slicer_engine.core import BaseOrcaSlicerProcessOptions
from slicer_engine.engines.orca_slicer.slice_files import (
    _apply_process_overrides,
)
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    AccelerationOptions,
    AdvancedOptions,
    ExtrusionWidthOptions,
    InfillOptions,
    IroningOptions,
    LayersAndPerimetersOptions,
    OrcaSlicerProcessOptions,
    RetractionOptions,
    SkirtBrimRaftOptions,
    SpeedOptions,
    SupportOptions,
)


class TestBaseOrcaSlicerProcessOptions:
    """Tests for the BaseOrcaSlicerProcessOptions base class."""

    def test_to_dict_returns_only_set_fields(self):
        """to_dict should return only explicitly set fields."""

        class TestOptions(BaseOrcaSlicerProcessOptions):
            field_a: int | None = None
            field_b: str | None = None
            field_c: float | None = None

        # Only set field_a
        opts = TestOptions(field_a=10)

        result = opts.to_dict()

        assert result == {"field_a": "10"}
        assert "field_b" not in result
        assert "field_c" not in result

    def test_to_dict_converts_int_to_string(self):
        """Integer values should be converted to strings."""

        class TestOptions(BaseOrcaSlicerProcessOptions):
            speed: int | None = None

        opts = TestOptions(speed=100)
        result = opts.to_dict()

        assert result["speed"] == "100"

    def test_to_dict_converts_float_to_string(self):
        """Float values should be converted to strings."""

        class TestOptions(BaseOrcaSlicerProcessOptions):
            height: float | None = None

        opts = TestOptions(height=0.2)
        result = opts.to_dict()

        assert result["height"] == "0.2"

    def test_to_dict_converts_bool_to_string(self):
        """Boolean values should be converted to '1' or '0'."""

        class TestOptions(BaseOrcaSlicerProcessOptions):
            enabled: bool | None = None
            disabled: bool | None = None

        opts = TestOptions(enabled=True, disabled=False)
        result = opts.to_dict()

        assert result["enabled"] == "1"
        assert result["disabled"] == "0"

    def test_to_dict_keeps_string_as_string(self):
        """String values should remain unchanged."""

        class TestOptions(BaseOrcaSlicerProcessOptions):
            pattern: str | None = None

        opts = TestOptions(pattern="gyroid")
        result = opts.to_dict()

        assert result["pattern"] == "gyroid"

    def test_to_dict_converts_list_elements(self):
        """List elements should be individually converted."""

        class TestOptions(BaseOrcaSlicerProcessOptions):
            values: list[int] | None = None

        opts = TestOptions(values=[1, 2, 3])
        result = opts.to_dict()

        assert result["values"] == ["1", "2", "3"]

    def test_to_dict_excludes_none_values(self):
        """None values should not be included even if explicitly set."""

        class TestOptions(BaseOrcaSlicerProcessOptions):
            field: int | None = None

        opts = TestOptions(field=None)
        result = opts.to_dict()

        assert result == {}


class TestSpeedOptions:
    """Tests for SpeedOptions."""

    def test_speed_options_to_dict(self):
        """SpeedOptions should convert to dict with OrcaSlicer field names."""
        opts = SpeedOptions(
            outer_wall_speed=100,
            inner_wall_speed=150,
            travel_speed=500,
        )

        result = opts.to_dict()

        assert result == {
            "outer_wall_speed": "100",
            "inner_wall_speed": "150",
            "travel_speed": "500",
        }

    def test_speed_options_validates_minimum(self):
        """Speed values should be >= 1."""
        with pytest.raises(ValidationError):
            SpeedOptions(outer_wall_speed=0)

    def test_speed_options_allows_zero_for_overhang(self):
        """Overhang speeds should allow 0 (0 means auto)."""
        opts = SpeedOptions(overhang_1_4_speed=0)
        assert opts.overhang_1_4_speed == 0

    def test_speed_options_string_percentage(self):
        """small_perimeter_speed accepts string values."""
        opts = SpeedOptions(small_perimeter_speed="50%")
        result = opts.to_dict()

        assert result["small_perimeter_speed"] == "50%"


class TestInfillOptions:
    """Tests for InfillOptions."""

    def test_infill_options_to_dict(self):
        """InfillOptions should convert properly."""
        opts = InfillOptions(
            sparse_infill_density="20%",
            sparse_infill_pattern="gyroid",
            infill_direction=45,
        )

        result = opts.to_dict()

        assert result == {
            "sparse_infill_density": "20%",
            "sparse_infill_pattern": "gyroid",
            "infill_direction": "45",
        }

    def test_infill_density_pattern_validation(self):
        """sparse_infill_density should match percentage pattern."""
        # Valid
        opts = InfillOptions(sparse_infill_density="15%")
        assert opts.sparse_infill_density == "15%"

        # Invalid - missing %
        with pytest.raises(ValidationError):
            InfillOptions(sparse_infill_density="15")

    def test_infill_pattern_literal_validation(self):
        """sparse_infill_pattern should be a valid pattern name."""
        # Valid patterns
        for pattern in ["grid", "gyroid", "honeycomb", "lightning"]:
            opts = InfillOptions(sparse_infill_pattern=pattern)  # type: ignore
            assert opts.sparse_infill_pattern == pattern

        # Invalid pattern
        with pytest.raises(ValidationError):
            InfillOptions(sparse_infill_pattern="invalid_pattern")  # type: ignore

    def test_infill_direction_range(self):
        """infill_direction should be 0-359."""
        # Valid
        InfillOptions(infill_direction=0)
        InfillOptions(infill_direction=359)

        # Invalid
        with pytest.raises(ValidationError):
            InfillOptions(infill_direction=360)


class TestLayersAndPerimetersOptions:
    """Tests for LayersAndPerimetersOptions."""

    def test_layers_options_to_dict(self):
        """LayersAndPerimetersOptions should convert properly."""
        opts = LayersAndPerimetersOptions(
            layer_height=0.2,
            wall_loops=3,
            top_shell_layers=4,
            seam_position="aligned",
        )

        result = opts.to_dict()

        assert result == {
            "layer_height": "0.2",
            "wall_loops": "3",
            "top_shell_layers": "4",
            "seam_position": "aligned",
        }

    def test_layer_height_bounds(self):
        """layer_height should be > 0 and <= 1.0."""
        # Valid
        LayersAndPerimetersOptions(layer_height=0.1)
        LayersAndPerimetersOptions(layer_height=1.0)

        # Invalid - too small
        with pytest.raises(ValidationError):
            LayersAndPerimetersOptions(layer_height=0)

        # Invalid - too large
        with pytest.raises(ValidationError):
            LayersAndPerimetersOptions(layer_height=1.1)

    def test_wall_loops_minimum(self):
        """wall_loops should be >= 1."""
        LayersAndPerimetersOptions(wall_loops=1)

        with pytest.raises(ValidationError):
            LayersAndPerimetersOptions(wall_loops=0)

    def test_seam_position_literal(self):
        """seam_position should be a valid position."""
        for position in ["nearest", "aligned", "back", "random"]:
            opts = LayersAndPerimetersOptions(seam_position=position)  # type: ignore
            assert opts.seam_position == position

    def test_bool_conversion(self):
        """Boolean fields should convert to '1'/'0'."""
        opts = LayersAndPerimetersOptions(
            detect_thin_wall=True,
            spiral_mode=False,
        )

        result = opts.to_dict()

        assert result["detect_thin_wall"] == "1"
        assert result["spiral_mode"] == "0"


class TestSupportOptions:
    """Tests for SupportOptions."""

    def test_support_options_to_dict(self):
        """SupportOptions should convert properly."""
        opts = SupportOptions(
            enable_support=True,
            support_type="tree(auto)",
            support_threshold_angle=45.0,
        )

        result = opts.to_dict()

        assert result == {
            "enable_support": "1",
            "support_type": "tree(auto)",
            "support_threshold_angle": "45.0",
        }

    def test_enable_support_bool_conversion(self):
        """enable_support should convert bool to '1'/'0'."""
        opts_enabled = SupportOptions(enable_support=True)
        opts_disabled = SupportOptions(enable_support=False)

        assert opts_enabled.to_dict()["enable_support"] == "1"
        assert opts_disabled.to_dict()["enable_support"] == "0"

    def test_support_threshold_angle_bounds(self):
        """support_threshold_angle should be 0-90."""
        SupportOptions(support_threshold_angle=0)
        SupportOptions(support_threshold_angle=90)

        with pytest.raises(ValidationError):
            SupportOptions(support_threshold_angle=-1)

        with pytest.raises(ValidationError):
            SupportOptions(support_threshold_angle=91)

    def test_support_type_literal(self):
        """support_type should be a valid type."""
        for stype in [
            "normal(auto)",
            "tree(auto)",
            "normal(manual)",
            "tree(manual)",
        ]:
            opts = SupportOptions(support_type=stype)  # type: ignore
            assert opts.support_type == stype


class TestOrcaSlicerProcessOptions:
    """Tests for the combined OrcaSlicerProcessOptions class."""

    def test_to_dict_merges_all_categories(self):
        """to_dict should merge options from all categories."""
        opts = OrcaSlicerProcessOptions(
            speed=SpeedOptions(outer_wall_speed=100),
            infill=InfillOptions(sparse_infill_density="20%"),
            layers_and_perimeters=LayersAndPerimetersOptions(wall_loops=3),
        )

        result = opts.to_dict()

        assert result == {
            "outer_wall_speed": "100",
            "sparse_infill_density": "20%",
            "wall_loops": "3",
        }

    def test_to_dict_empty_when_no_options(self):
        """to_dict should return empty dict when no options are set."""
        opts = OrcaSlicerProcessOptions()

        result = opts.to_dict()

        assert result == {}

    def test_has_overrides_returns_true_when_set(self):
        """has_overrides should return True when options are set."""
        opts = OrcaSlicerProcessOptions(
            speed=SpeedOptions(outer_wall_speed=100),
        )

        assert opts.has_overrides() is True

    def test_has_overrides_returns_false_when_empty(self):
        """has_overrides should return False when no options are set."""
        opts = OrcaSlicerProcessOptions()

        assert opts.has_overrides() is False

    def test_has_overrides_returns_false_for_empty_category(self):
        """has_overrides should return False when category is set but empty."""
        opts = OrcaSlicerProcessOptions(
            speed=SpeedOptions(),
        )

        assert opts.has_overrides() is False

    def test_all_categories_can_be_set(self):
        """All option categories should be settable."""
        opts = OrcaSlicerProcessOptions(
            speed=SpeedOptions(outer_wall_speed=100),
            infill=InfillOptions(sparse_infill_density="15%"),
            layers_and_perimeters=LayersAndPerimetersOptions(wall_loops=2),
            support=SupportOptions(enable_support=True),
            extrusion_width=ExtrusionWidthOptions(line_width=0.4),
            acceleration=AccelerationOptions(default_acceleration=500),
            retraction=RetractionOptions(retraction_length=0.8),
            skirt_brim_raft=SkirtBrimRaftOptions(brim_type="outer_only"),
            ironing=IroningOptions(ironing_type="top"),
            advanced=AdvancedOptions(spiral_mode=True),
        )

        result = opts.to_dict()

        assert "outer_wall_speed" in result
        assert "sparse_infill_density" in result
        assert "wall_loops" in result
        assert "enable_support" in result
        assert "line_width" in result
        assert "default_acceleration" in result
        assert "retraction_length" in result
        assert "brim_type" in result
        assert "ironing_type" in result
        assert "spiral_mode" in result


class TestApplyProcessOverrides:
    """Tests for _apply_process_overrides function."""

    def test_returns_original_when_no_options(self):
        """Should return original dict when process_options is None."""
        process_dict = {"layer_height": "0.2", "wall_loops": "2"}
        settings = OrcaSlicerBBLSliceSettings(process_options=None)

        result = _apply_process_overrides(process_dict, settings)

        assert result == process_dict

    def test_returns_original_when_no_overrides(self):
        """Should return original dict when has_overrides() is False."""
        process_dict = {"layer_height": "0.2", "wall_loops": "2"}
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions()
        )

        result = _apply_process_overrides(process_dict, settings)

        assert result == process_dict

    def test_merges_overrides_into_process_dict(self):
        """Should merge overrides into the process dict."""
        process_dict = {"layer_height": "0.2", "wall_loops": "2"}
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(
                speed=SpeedOptions(outer_wall_speed=100),
            )
        )

        result = _apply_process_overrides(process_dict, settings)

        assert result["layer_height"] == "0.2"  # original preserved
        assert result["wall_loops"] == "2"  # original preserved
        assert result["outer_wall_speed"] == "100"  # override added

    def test_overrides_win_over_original(self):
        """Override values should replace original values."""
        process_dict = {"layer_height": "0.2", "wall_loops": "2"}
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(
                layers_and_perimeters=LayersAndPerimetersOptions(wall_loops=5),
            )
        )

        result = _apply_process_overrides(process_dict, settings)

        assert result["wall_loops"] == "5"  # overridden

    def test_does_not_modify_original_dict(self):
        """Should not modify the input process_dict."""
        process_dict = {"layer_height": "0.2", "wall_loops": "2"}
        original_copy = process_dict.copy()
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(
                speed=SpeedOptions(outer_wall_speed=100),
            )
        )

        _apply_process_overrides(process_dict, settings)

        assert process_dict == original_copy


class TestIntegrationWithSettings:
    """Integration tests for process_options with OrcaSlicerBBLSliceSettings."""

    def test_settings_with_process_options(self):
        """Settings should accept process_options."""
        settings = OrcaSlicerBBLSliceSettings(
            printer="Bambu Lab X1 0.4 nozzle",
            process="0.20mm Standard @BBL X1C",
            filaments=["Bambu PLA Basic @BBL X1C"],
            process_options=OrcaSlicerProcessOptions(
                speed=SpeedOptions(
                    outer_wall_speed=100,
                    travel_speed=500,
                ),
                infill=InfillOptions(
                    sparse_infill_density="20%",
                    sparse_infill_pattern="gyroid",
                ),
            ),
        )

        assert settings.process_options is not None
        assert settings.process_options.speed is not None
        assert settings.process_options.speed.outer_wall_speed == 100
        assert settings.process_options.infill is not None
        assert settings.process_options.infill.sparse_infill_pattern == "gyroid"

    def test_settings_without_process_options(self):
        """Settings should work without process_options."""
        settings = OrcaSlicerBBLSliceSettings(
            printer="Bambu Lab X1 0.4 nozzle",
            process="0.20mm Standard @BBL X1C",
            filaments=["Bambu PLA Basic @BBL X1C"],
        )

        assert settings.process_options is None

    def test_process_options_to_dict_via_settings(self):
        """process_options.to_dict() should return correct merged dict."""
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(
                speed=SpeedOptions(outer_wall_speed=80),
                support=SupportOptions(enable_support=True),
            ),
        )

        assert settings.process_options is not None
        result = settings.process_options.to_dict()

        assert result == {
            "outer_wall_speed": "80",
            "enable_support": "1",
        }
