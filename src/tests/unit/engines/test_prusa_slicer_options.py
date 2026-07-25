"""How PrusaSlicer options are checked and turned into argv.

The argv forms here are not a style choice -- they are what ``CLI/Setup.cpp``
accepts. Getting the boolean form wrong is silently destructive: upstream only
consumes a following token for non-boolean options, so ``--support-material 0``
would set the flag *true* and leave ``0`` behind to be read as an input file.
"""

from typing import Any

import pytest
from pydantic import ValidationError

from slicer_engine.core.exceptions.prusa_slicer import (
    InvalidPrusaOptionValueError,
    PrusaOptionTechnologyError,
)
from slicer_engine.core.schema.prusa_slicer_config import (
    get_prusa_slicer_config,
)
from slicer_engine.core.types.prusa_slicer.technologies import (
    PrusaSlicerTechnology,
)
from slicer_engine.schemas.engines.prusa_slicer.options import (
    PrusaSlicerFFFOptions,
    PrusaSlicerSLAOptions,
)


def fff_options(**options: Any) -> PrusaSlicerFFFOptions:
    """Build the model from untyped kwargs.

    Several tests pass values the model is expected to reject, and the
    parametrized ones vary the option name, so a typed call would be flagged by
    the type checker for exactly the behaviour under test.
    """
    kwargs: dict[str, Any] = dict(options)
    return PrusaSlicerFFFOptions(**kwargs)


class TestArgvForms:
    def test_a_scalar_boolean_carries_its_value_attached(self) -> None:
        # when
        enabled = PrusaSlicerFFFOptions(support_material=True)
        disabled = PrusaSlicerFFFOptions(support_material=False)

        # then
        assert enabled.convert_to_cli_args() == ["--support-material=1"]
        assert disabled.convert_to_cli_args() == ["--support-material=0"]

    @pytest.mark.parametrize(
        ("option", "value", "expected"),
        [
            ("layer_height", 0.15, ["--layer-height", "0.15"]),
            ("perimeters", 3, ["--perimeters", "3"]),
            ("fill_density", 25, ["--fill-density", "25%"]),
            ("fill_density", "25%", ["--fill-density", "25%"]),
            ("fill_pattern", "gyroid", ["--fill-pattern", "gyroid"]),
        ],
    )
    def test_scalar_values_are_two_tokens(
        self, option: str, value: object, expected: list[str]
    ) -> None:
        # when
        options = fff_options(**{option: value})

        # then
        assert options.convert_to_cli_args() == expected

    def test_per_extruder_values_are_comma_joined(self) -> None:
        # when
        options = PrusaSlicerFFFOptions(first_layer_temperature=[215, 210])

        # then
        assert options.convert_to_cli_args() == [
            "--first-layer-temperature",
            "215,210",
        ]

    def test_points_use_the_shape_upstream_parses(self) -> None:
        """``coPoints`` is ``XxY`` joined by commas -- this used to raise."""
        # when
        options = PrusaSlicerFFFOptions(
            bed_shape=[(0, 0), (250, 0), (250, 210), (0, 210)]
        )

        # then
        assert options.convert_to_cli_args() == [
            "--bed-shape",
            "0x0,250x0,250x210,0x210",
        ]

    def test_only_explicitly_set_options_are_emitted(self) -> None:
        # then
        assert PrusaSlicerFFFOptions().convert_to_cli_args() == []


class TestRejectsWhatPrusaSlicerWouldIgnore:
    def test_unknown_option(self) -> None:
        # when / then
        with pytest.raises(ValidationError, match="fill_densty"):
            fff_options(fill_densty=20)

    def test_value_out_of_range(self) -> None:
        # when / then
        with pytest.raises(InvalidPrusaOptionValueError):
            fff_options(fill_density=150)

    def test_value_outside_the_enum(self) -> None:
        # when / then
        with pytest.raises(ValidationError):
            fff_options(fill_pattern="not_a_pattern")

    def test_an_sla_option_in_an_fff_slice(self) -> None:
        """``finalize_print_config`` drops it, so the slice uses the default."""
        # when / then
        with pytest.raises(ValidationError, match="material_type"):
            fff_options(material_type="Tough")

    def test_the_technology_error_is_distinguishable(self) -> None:
        # given
        options = PrusaSlicerSLAOptions()

        # when / then
        with pytest.raises(PrusaOptionTechnologyError):
            options._resolve("fill_density", 20)

    def test_options_upstream_keeps_off_the_command_line_are_absent(
        self,
    ) -> None:
        # given
        config = get_prusa_slicer_config()

        # then
        assert config.options["print_host"].reachable_from_cli is False
        assert "print_host" not in PrusaSlicerFFFOptions.model_fields


class TestBoundsComeFromTheSources:
    """The hand-written models rejected values PrusaSlicer accepts."""

    @pytest.mark.parametrize(
        ("option", "value"),
        [
            ("perimeters", 0),  # was ge=1; upstream min is 0
            ("wipe_tower_extra_spacing", 300),  # was le=100; upstream max 300
            ("raft_first_layer_density", 10),  # upstream min is 10
        ],
    )
    def test_legal_values_are_accepted(
        self, option: str, value: object
    ) -> None:
        # when
        options = fff_options(**{option: value})

        # then
        assert options.has_overrides

    def test_bounds_are_strict_with_no_tolerance(self) -> None:
        """PrusaSlicer has no ``is_value_valid``; it compares ``v > max``."""
        # given
        option = get_prusa_slicer_config().options["fill_density"]

        # then
        assert option.problems_with(100) == []
        assert option.problems_with(100.0001) != []


class TestModelsMatchTheDefinition:
    @pytest.mark.parametrize(
        ("model", "technology"),
        [
            (PrusaSlicerFFFOptions, PrusaSlicerTechnology.FFF),
            (PrusaSlicerSLAOptions, PrusaSlicerTechnology.SLA),
        ],
    )
    def test_fields_are_exactly_the_overridable_keys(
        self, model: type, technology: PrusaSlicerTechnology
    ) -> None:
        # given
        config = get_prusa_slicer_config()

        # when
        declared = set(model.model_fields) - {"params_priority_"}

        # then
        assert declared == set(config.overridable_keys_of(technology))
