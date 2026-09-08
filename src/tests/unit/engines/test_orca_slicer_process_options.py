"""Unit tests for OrcaSlicer process options — conversion and merging logic."""

from slicer_engine.core import BaseOrcaSlicerProcessOptions
from slicer_engine.engines.orca_slicer.slice_files import (
    _apply_process_overrides,
)
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    AccelerationOptions,
    AdvancedOptions,
    ExtrusionWidthOptions,
    FuzzySkinOptions,
    InfillOptions,
    IroningOptions,
    LayersAndPerimetersOptions,
    OrcaSlicerProcessOptions,
    RetractionOptions,
    SkirtBrimRaftOptions,
    SpeedOptions,
    SupportOptions,
)


class TestBaseConversion:
    """Tests for _BaseOrcaSlicerJsonOptions value conversion."""

    def test_only_set_fields_in_dict(self) -> None:
        """to_dict should return only explicitly set fields."""

        class Opts(BaseOrcaSlicerProcessOptions):
            a: int | None = None
            b: str | None = None
            c: float | None = None

        # given / when
        result = Opts(a=10).to_dict()

        # then
        assert result == {"a": "10"}

    def test_int_to_string(self) -> None:
        """Integer values should be converted to strings."""

        class Opts(BaseOrcaSlicerProcessOptions):
            speed: int | None = None

        # given / when / then
        assert Opts(speed=100).to_dict()["speed"] == "100"

    def test_float_to_string(self) -> None:
        """Float values should be converted to strings."""

        class Opts(BaseOrcaSlicerProcessOptions):
            height: float | None = None

        # given / when / then
        assert Opts(height=0.2).to_dict()["height"] == "0.2"

    def test_bool_to_one_zero(self) -> None:
        """Boolean values should be '1' or '0'."""

        class Opts(BaseOrcaSlicerProcessOptions):
            on: bool | None = None
            off: bool | None = None

        # given / when
        result = Opts(on=True, off=False).to_dict()

        # then
        assert result["on"] == "1"
        assert result["off"] == "0"

    def test_string_unchanged(self) -> None:
        """String values should pass through."""

        class Opts(BaseOrcaSlicerProcessOptions):
            pattern: str | None = None

        # given / when / then
        assert Opts(pattern="gyroid").to_dict()["pattern"] == "gyroid"

    def test_list_elements_converted(self) -> None:
        """List elements should be individually converted."""

        class Opts(BaseOrcaSlicerProcessOptions):
            values: list[int] | None = None

        # given / when / then
        assert Opts(values=[1, 2, 3]).to_dict()["values"] == ["1", "2", "3"]

    def test_none_excluded(self) -> None:
        """None values should not appear in dict."""

        class Opts(BaseOrcaSlicerProcessOptions):
            field: int | None = None

        # given / when / then
        assert Opts(field=None).to_dict() == {}


class TestOptionCategoriesToDict:
    """Tests that each option category converts to correct OrcaSlicer JSON keys."""

    def test_speed_options(self) -> None:
        # given / when
        result = SpeedOptions(
            outer_wall_speed=100, inner_wall_speed=150, travel_speed=500
        ).to_dict()

        # then
        assert result == {
            "outer_wall_speed": "100",
            "inner_wall_speed": "150",
            "travel_speed": "500",
        }

    def test_infill_options(self) -> None:
        # given / when
        result = InfillOptions(
            sparse_infill_density="20%",
            sparse_infill_pattern="gyroid",
            infill_direction=45,
            top_surface_pattern="monotonic",
            bottom_surface_pattern="concentric",
        ).to_dict()

        # then
        assert result == {
            "sparse_infill_density": "20%",
            "sparse_infill_pattern": "gyroid",
            "infill_direction": "45",
            "top_surface_pattern": "monotonic",
            "bottom_surface_pattern": "concentric",
        }

    def test_layers_and_perimeters_options(self) -> None:
        # given / when
        result = LayersAndPerimetersOptions(
            layer_height=0.2,
            wall_loops=3,
            top_shell_layers=4,
            seam_position="aligned",
            detect_thin_wall=True,
            spiral_mode=False,
        ).to_dict()

        # then
        assert result == {
            "layer_height": "0.2",
            "wall_loops": "3",
            "top_shell_layers": "4",
            "seam_position": "aligned",
            "detect_thin_wall": "1",
            "spiral_mode": "0",
        }

    def test_support_options(self) -> None:
        # given / when
        result = SupportOptions(
            enable_support=True,
            support_type="tree(auto)",
            support_threshold_angle=45.0,
            support_expansion=2.0,
            tree_support_wall_count=2,
        ).to_dict()

        # then
        assert result == {
            "enable_support": "1",
            "support_type": "tree(auto)",
            "support_threshold_angle": "45.0",
            "support_expansion": "2.0",
            "tree_support_wall_count": "2",
        }

    def test_fuzzy_skin_options(self) -> None:
        # given / when
        result = FuzzySkinOptions(
            fuzzy_skin="external",
            fuzzy_skin_point_dist=0.8,
            fuzzy_skin_thickness=0.3,
        ).to_dict()

        # then
        assert result == {
            "fuzzy_skin": "external",
            "fuzzy_skin_point_distance": "0.8",
            "fuzzy_skin_thickness": "0.3",
        }

    def test_advanced_options_new_fields(self) -> None:
        # given / when
        result = AdvancedOptions(
            draft_shield="enabled",
            enable_arc_fitting=True,
            wall_infill_order="inner wall/outer wall/infill",
            reduce_infill_retraction=False,
        ).to_dict()

        # then
        assert result == {
            "draft_shield": "enabled",
            "enable_arc_fitting": "1",
            "wall_infill_order": "inner wall/outer wall/infill",
            "reduce_infill_retraction": "0",
        }

    def test_speed_options_overhang_totally(self) -> None:
        # given / when / then
        assert SpeedOptions(overhang_totally_speed=25).to_dict() == {
            "overhang_totally_speed": "25"
        }


class TestCombinedProcessOptions:
    """Tests for OrcaSlicerProcessOptions aggregator."""

    def test_merges_all_categories(self) -> None:
        # given
        opts = OrcaSlicerProcessOptions(
            speed=SpeedOptions(outer_wall_speed=100),
            infill=InfillOptions(sparse_infill_density="20%"),
            layers_and_perimeters=LayersAndPerimetersOptions(wall_loops=3),
        )

        # when
        result = opts.to_dict()

        # then
        assert result == {
            "outer_wall_speed": "100",
            "sparse_infill_density": "20%",
            "wall_loops": "3",
        }

    def test_empty_returns_empty_dict(self) -> None:
        # given / when / then
        assert OrcaSlicerProcessOptions().to_dict() == {}

    def test_has_overrides_true_when_set(self) -> None:
        # given / when / then
        opts = OrcaSlicerProcessOptions(
            speed=SpeedOptions(outer_wall_speed=100)
        )
        assert opts.has_overrides is True

    def test_has_overrides_false_when_empty(self) -> None:
        # given / when / then
        assert OrcaSlicerProcessOptions().has_overrides is False

    def test_has_overrides_false_for_empty_category(self) -> None:
        # given / when / then
        assert (
            OrcaSlicerProcessOptions(speed=SpeedOptions()).has_overrides
            is False
        )

    def test_all_categories(self) -> None:
        """All 11 option categories should contribute to merged dict."""
        # given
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
            fuzzy_skin=FuzzySkinOptions(fuzzy_skin="external"),
        )

        # when
        result = opts.to_dict()

        # then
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
        assert "fuzzy_skin" in result
        assert len(result) == 11


class TestApplyProcessOverrides:
    """Tests for _apply_process_overrides merging logic."""

    def test_noop_when_no_options(self) -> None:
        # given
        process_dict = {"layer_height": "0.2", "wall_loops": "2"}
        settings = OrcaSlicerBBLSliceSettings(process_options=None)

        # when / then
        assert _apply_process_overrides(process_dict, settings) == process_dict

    def test_noop_when_no_overrides(self) -> None:
        # given
        process_dict = {"layer_height": "0.2"}
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions()
        )

        # when / then
        assert _apply_process_overrides(process_dict, settings) == process_dict

    def test_adds_new_keys(self) -> None:
        # given
        process_dict = {"layer_height": "0.2"}
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(
                speed=SpeedOptions(outer_wall_speed=100),
            )
        )

        # when
        result = _apply_process_overrides(process_dict, settings)

        # then
        assert result["layer_height"] == "0.2"
        assert result["outer_wall_speed"] == "100"

    def test_overrides_win(self) -> None:
        # given
        process_dict = {"wall_loops": "2"}
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(
                layers_and_perimeters=LayersAndPerimetersOptions(wall_loops=5),
            )
        )

        # when / then
        assert (
            _apply_process_overrides(process_dict, settings)["wall_loops"]
            == "5"
        )

    def test_does_not_mutate_input(self) -> None:
        # given
        process_dict = {"layer_height": "0.2"}
        original = process_dict.copy()
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(
                speed=SpeedOptions(outer_wall_speed=100),
            )
        )

        # when
        _apply_process_overrides(process_dict, settings)

        # then
        assert process_dict == original


class TestSettingsIntegration:
    """Integration: process_options wired into OrcaSlicerBBLSliceSettings."""

    def test_settings_accepts_process_options(self) -> None:
        # given
        settings = OrcaSlicerBBLSliceSettings(
            printer="Bambu Lab X1 0.4 nozzle",
            process="0.20mm Standard @BBL X1C",
            filaments=["Bambu PLA Basic @BBL X1C"],
            process_options=OrcaSlicerProcessOptions(
                speed=SpeedOptions(outer_wall_speed=100, travel_speed=500),
                infill=InfillOptions(
                    sparse_infill_density="20%", sparse_infill_pattern="gyroid"
                ),
            ),
        )

        # when / then
        assert settings.process_options is not None
        assert settings.process_options.speed is not None
        assert settings.process_options.speed.outer_wall_speed == 100

    def test_settings_defaults_to_none(self) -> None:
        # given / when / then
        assert OrcaSlicerBBLSliceSettings().process_options is None

    def test_to_dict_via_settings(self) -> None:
        # given
        settings = OrcaSlicerBBLSliceSettings(
            process_options=OrcaSlicerProcessOptions(
                speed=SpeedOptions(outer_wall_speed=80),
                support=SupportOptions(enable_support=True),
            ),
        )

        # when
        assert settings.process_options is not None
        result = settings.process_options.to_dict()

        # then
        assert result == {"outer_wall_speed": "80", "enable_support": "1"}

    def test_speed_override_with_profiles(self) -> None:
        """Speed override with full profiles produces correct dict."""
        # given
        settings = OrcaSlicerBBLSliceSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle",
            process="0.20mm Standard @BBL X1C",
            filaments=["Bambu PLA Basic @BBL X1C"],
            process_options=OrcaSlicerProcessOptions(
                speed=SpeedOptions(outer_wall_speed=50, inner_wall_speed=80),
            ),
        )

        # when
        assert settings.process_options is not None
        result = settings.process_options.to_dict()

        # then
        assert result == {"outer_wall_speed": "50", "inner_wall_speed": "80"}

    def test_infill_override_with_profiles(self) -> None:
        """Infill override with patterns produces correct dict."""
        # given
        settings = OrcaSlicerBBLSliceSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle",
            process="0.20mm Standard @BBL X1C",
            filaments=["Bambu PLA Basic @BBL X1C"],
            process_options=OrcaSlicerProcessOptions(
                infill=InfillOptions(
                    sparse_infill_density="50%",
                    sparse_infill_pattern="gyroid",
                ),
            ),
        )

        # when
        assert settings.process_options is not None
        result = settings.process_options.to_dict()

        # then
        assert result == {
            "sparse_infill_density": "50%",
            "sparse_infill_pattern": "gyroid",
        }

    def test_support_override_with_profiles(self) -> None:
        """Support override with tree type produces correct dict."""
        # given
        settings = OrcaSlicerBBLSliceSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle",
            process="0.20mm Standard @BBL X1C",
            filaments=["Bambu PLA Basic @BBL X1C"],
            process_options=OrcaSlicerProcessOptions(
                support=SupportOptions(
                    enable_support=True, support_type="tree(auto)"
                ),
            ),
        )

        # when
        assert settings.process_options is not None
        result = settings.process_options.to_dict()

        # then
        assert result == {
            "enable_support": "1",
            "support_type": "tree(auto)",
        }

    def test_layers_and_acceleration_override_with_profiles(self) -> None:
        """Layers + acceleration override produces correct dict."""
        # given
        settings = OrcaSlicerBBLSliceSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle",
            process="0.20mm Standard @BBL X1C",
            filaments=["Bambu PLA Basic @BBL X1C"],
            process_options=OrcaSlicerProcessOptions(
                layers_and_perimeters=LayersAndPerimetersOptions(
                    layer_height=0.1, wall_loops=4
                ),
                acceleration=AccelerationOptions(default_acceleration=1000),
            ),
        )

        # when
        assert settings.process_options is not None
        result = settings.process_options.to_dict()

        # then
        assert result == {
            "layer_height": "0.1",
            "wall_loops": "4",
            "default_acceleration": "1000",
        }

    def test_fuzzy_skin_override_with_profiles(self) -> None:
        """Fuzzy skin override produces correct dict."""
        # given
        settings = OrcaSlicerBBLSliceSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle",
            process="0.20mm Standard @BBL X1C",
            filaments=["Bambu PLA Basic @BBL X1C"],
            process_options=OrcaSlicerProcessOptions(
                fuzzy_skin=FuzzySkinOptions(
                    fuzzy_skin="external",
                    fuzzy_skin_thickness=0.3,
                    fuzzy_skin_point_dist=0.8,
                ),
            ),
        )

        # when
        assert settings.process_options is not None
        result = settings.process_options.to_dict()

        # then
        assert result == {
            "fuzzy_skin": "external",
            "fuzzy_skin_thickness": "0.3",
            "fuzzy_skin_point_distance": "0.8",
        }
