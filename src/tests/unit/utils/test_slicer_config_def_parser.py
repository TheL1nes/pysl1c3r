"""The extractor must read PrintConfig.cpp the way the C++ compiler does.

These run against inline snippets rather than a checkout, so they document the
upstream constructs that are easy to get wrong and keep the parser honest
without needing the OrcaSlicer sources present.
"""

import textwrap

from tools.slicer_config_def.cpp import (
    join_string_literals,
    strip_comments,
    strip_disabled_regions,
)
from tools.slicer_config_def.dialects import ORCA
from tools.slicer_config_def.parse import (
    parse_constants,
    parse_enum_maps,
    parse_handle_legacy,
    parse_options,
)


def _parse(source: str):
    text = strip_comments(strip_disabled_regions(textwrap.dedent(source)))
    enums, _ = parse_enum_maps(text)
    options, warnings = parse_options(text, enums, parse_constants(text), ORCA)
    return options, warnings


class TestCppText:
    def test_comments_are_removed_but_strings_survive(self) -> None:
        # given
        source = 'a = "http://x"; // note\nb = 1; /* block */ c = 2;'

        # when
        result = strip_comments(source)

        # then
        assert '"http://x"' in result
        assert "note" not in result
        assert "block" not in result
        assert "c = 2;" in result

    def test_line_count_is_preserved(self) -> None:
        # given
        source = "a;\n/* one\ntwo */\nb;\n"

        # when
        result = strip_comments(source)

        # then
        assert result.count("\n") == source.count("\n")

    def test_disabled_regions_are_dropped(self) -> None:
        # given
        source = "keep_a;\n#if 0\ndropped;\n#endif\nkeep_b;\n"

        # when
        result = strip_disabled_regions(source)

        # then
        assert "dropped" not in result
        assert "keep_a" in result and "keep_b" in result

    def test_adjacent_literals_are_concatenated(self) -> None:
        assert join_string_literals('L("one " "two")') == "one two"
        assert join_string_literals('u8"\\u2103"') == "℃"
        assert join_string_literals("def->min = 0") is None


class TestEnumMaps:
    def test_both_declaration_styles_are_read(self) -> None:
        # given: upstream writes some maps ``static const ... = {``
        source = """
        static t_config_enum_values s_keys_map_Plain {
            { "a", eA },
            { "b", eB }
        };
        static const t_config_enum_values s_keys_map_Const = {
            { "x", int(Const::X) }
        };
        """

        # when
        tables, warnings = parse_enum_maps(textwrap.dedent(source))

        # then
        assert list(tables.values["Plain"]) == ["a", "b"]
        assert list(tables.values["Const"]) == ["x"]
        assert warnings == []

    def test_members_map_back_to_wire_keys(self) -> None:
        """Needed to decode ``set_default_value(new ConfigOptionEnum<T>(eB))``."""
        # given
        source = """
        static t_config_enum_values s_keys_map_Plain {
            { "a", eA },
            { "b", eB }
        };
        """

        # when
        tables, _ = parse_enum_maps(textwrap.dedent(source))

        # then
        assert tables.members["Plain"]["eB"] == "b"


class TestOptionParsing:
    def test_metadata_and_default_are_extracted(self) -> None:
        # given
        source = """
        def = this->add("layer_height", coFloat);
        def->label = L("Layer height");
        def->category = L("Quality");
        def->sidetext = L("mm");
        def->min = 0;
        def->set_default_value(new ConfigOptionFloat(0.2));
        """

        # when
        options, _ = _parse(source)

        # then
        option = options["layer_height"]
        assert option.type == "coFloat"
        assert option.value_kind == "float"
        assert option.is_vector is False
        assert option.min == 0
        assert option.max is None  # unset upstream means unbounded
        assert option.default == 0.2
        assert option.sidetext == "mm"

    def test_constants_in_bounds_are_resolved(self) -> None:
        # given
        source = """
        const int max_temp = 1500;
        def = this->add("nozzle_temperature", coInts);
        def->min = 0;
        def->max = max_temp;
        def->set_default_value(new ConfigOptionInts{ 200 });
        """

        # when
        options, _ = _parse(source)

        # then
        option = options["nozzle_temperature"]
        assert option.max == 1500
        assert option.is_vector is True
        assert option.default == [200]

    def test_redeclaration_patches_instead_of_replacing(self) -> None:
        """``ConfigDef::add`` returns the *existing* entry for a known key.

        Upstream declares ``retract_lift_above`` twice; the second block does
        not repeat ``min``, which therefore keeps its first value.
        """
        # given
        source = """
        def = this->add("retract_lift_above", coFloats);
        def->min = 0;
        def->label = L("First");
        def->set_default_value(new ConfigOptionFloats{0.});

        def = this->add("retract_lift_above", coFloats);
        def->label = L("Second");
        def->set_default_value(new ConfigOptionFloats{1.});
        """

        # when
        options, _ = _parse(source)

        # then
        option = options["retract_lift_above"]
        assert option.label == "Second"
        assert option.default == [1]
        assert option.min == 0

    def test_enum_option_records_values_and_default(self) -> None:
        # given
        source = """
        static t_config_enum_values s_keys_map_SkirtType = {
            { "combined", stCombined },
            { "perobject", stPerObject }
        };
        def = this->add("skirt_type", coEnum);
        def->enum_keys_map = &ConfigOptionEnum<SkirtType>::get_enum_values();
        def->enum_values.push_back("combined");
        def->enum_values.push_back("perobject");
        def->set_default_value(new ConfigOptionEnum<SkirtType>(stCombined));
        """

        # when
        options, _ = _parse(source)

        # then
        option = options["skirt_type"]
        assert option.enum_values == ["combined", "perobject"]
        assert option.enum_keys == ["combined", "perobject"]
        assert option.default == "combined"

    def test_float_or_percent_default_keeps_its_sign(self) -> None:
        # given
        source = """
        def = this->add("small_perimeter_speed", coFloatOrPercent);
        def->ratio_over = "outer_wall_speed";
        def->min = 1;
        def->set_default_value(new ConfigOptionFloatOrPercent(50, true));
        """

        # when
        options, _ = _parse(source)

        # then
        option = options["small_perimeter_speed"]
        assert option.default == "50%"
        assert option.ratio_over == "outer_wall_speed"

    def test_nullable_copy_loop_is_expanded(self) -> None:
        """The ``filament_*`` overrides never appear as string literals."""
        # given
        source = """
        def = this->add("retraction_length", coFloats);
        def->min = 0;
        def->set_default_value(new ConfigOptionFloats { 0.8 });

        for (const char *opt_key : { "retraction_length" }) {
            auto it_opt = options.find(opt_key);
            def = this->add_nullable(std::string("filament_") + opt_key, it_opt->second.type);
            def->min = it_opt->second.min;
        }
        """

        # when
        options, _ = _parse(source)

        # then
        derived = options["filament_retraction_length"]
        assert derived.nullable is True
        assert derived.derived_from == "retraction_length"
        assert derived.default == [0.8]

    def test_axis_loop_is_expanded_with_per_axis_defaults(self) -> None:
        # given
        source = """
        {
            struct AxisDefault {
                std::string         name;
                std::vector<double> max_feedrate;
            };
            std::vector<AxisDefault> axes {
                { "x", { 500., 200. } },
                { "z", {  12.,  12. } }
            };
            for (const AxisDefault &axis : axes) {
                def = this->add("machine_max_speed_" + axis.name, coFloats);
                def->min = 0;
                def->set_default_value(new ConfigOptionFloats(axis.max_feedrate));
            }
        }
        """

        # when
        options, _ = _parse(source)

        # then
        assert options["machine_max_speed_x"].default == [500.0, 200.0]
        assert options["machine_max_speed_z"].default == [12.0, 12.0]

    def test_commented_out_declarations_are_ignored(self) -> None:
        # given
        source = """
        //def = this->add("adaptive_layer_height", coBool);
        def = this->add("real_option", coBool);
        def->set_default_value(new ConfigOptionBool(true));
        """

        # when
        options, _ = _parse(source)

        # then
        assert "adaptive_layer_height" not in options
        assert options["real_option"].default is True


class TestHandleLegacy:
    def test_renames_values_and_obsolete_keys_are_read(self) -> None:
        # given
        source = """
        void PrintConfigDef::handle_legacy(t_config_option_key &opt_key, std::string &value)
        {
            if (opt_key == "cooling") {
                opt_key = "slow_down_for_layer_cooling";
            } else if (opt_key == "support_type" && value == "normal") {
                value = "normal(manual)";
            }
            static std::set<std::string> ignore = {
                "acceleration", "bed_size"
            };
        }
        """

        # when
        rules, warnings = parse_handle_legacy(textwrap.dedent(source))

        # then
        assert rules.renames["cooling"] == "slow_down_for_layer_cooling"
        assert (
            rules.value_rewrites["support_type"]["normal"] == "normal(manual)"
        )
        assert set(rules.ignored) == {"acceleration", "bed_size"}
        assert warnings == []

    def test_missing_function_is_reported_rather_than_silently_empty(
        self,
    ) -> None:
        # when
        rules, warnings = parse_handle_legacy("void something_else() {}")

        # then
        assert rules.renames == {}
        assert warnings != []
