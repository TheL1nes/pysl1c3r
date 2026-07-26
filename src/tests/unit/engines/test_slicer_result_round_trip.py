"""Whatever a slicer reports back must parse.

The generated result models were first checked against hand-written sample
dicts, which is how three ``coPercents`` options reached a real slice and threw
``Not found "," in value: 100%`` -- a percentage list is not something the plain
float-list validator can read. Sampling by hand cannot find that class of bug.

Feeding every option its own upstream default, serialised the way the slicer
writes it, exercises all of them at once.
"""

import pytest
from pydantic import BaseModel, ValidationError

from slicer_engine.core.schema.orca_slicer_config import get_orca_slicer_config
from slicer_engine.core.schema.prusa_slicer_config import (
    get_prusa_slicer_config,
)
from slicer_engine.schemas.engines.orca_slicer.options import (
    OrcaSlicerSliceResultSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.options import (
    PrusaSlicerFFFResultSettings,
    PrusaSlicerSLAResultSettings,
)


def _orca_report(model: type[BaseModel]) -> dict[str, str]:
    """Each option's default, as OrcaSlicer writes it into the G-code."""
    config = get_orca_slicer_config()
    reported: dict[str, str] = {}
    for key in model.model_fields:
        option = config.get(key)
        if option is None or option.default is None:
            continue
        rendered = option.serialize(option.default)
        reported[key] = (
            ",".join(rendered) if isinstance(rendered, list) else rendered
        )
    return reported


def _prusa_report(model: type[BaseModel]) -> dict[str, str]:
    """Each option's default, as PrusaSlicer writes it back."""
    config = get_prusa_slicer_config()
    return {
        key: option.to_cli_value(option.default)
        for key in model.model_fields
        if (option := config.get(key)) is not None
        and option.default is not None
    }


class TestEveryDefaultParsesBack:
    def test_orca_slicer(self) -> None:
        # given
        reported = _orca_report(OrcaSlicerSliceResultSettings)

        # then
        assert len(reported) > 400
        OrcaSlicerSliceResultSettings.model_validate(reported)

    @pytest.mark.parametrize(
        "model", [PrusaSlicerFFFResultSettings, PrusaSlicerSLAResultSettings]
    )
    def test_prusa_slicer(self, model: type[BaseModel]) -> None:
        # given
        reported = _prusa_report(model)

        # then
        assert len(reported) > 100
        model.model_validate(reported)


class TestValuesThatBrokeARealSlice:
    @pytest.mark.parametrize(
        ("key", "reported", "expected"),
        [
            # coPercents: one filament, so no comma to split on
            ("filament_shrink", "100%", [100.0]),
            ("filament_shrinkage_compensation_z", "100%", [100.0]),
            ("retract_before_wipe", "0%", [0.0]),
        ],
    )
    def test_a_percentage_list_parses(
        self, key: str, reported: str, expected: list[float]
    ) -> None:
        # when
        settings = OrcaSlicerSliceResultSettings.model_validate({key: reported})

        # then
        assert getattr(settings, key) == expected

    def test_several_filaments_still_split(self) -> None:
        # when
        settings = OrcaSlicerSliceResultSettings.model_validate(
            {"filament_shrink": "100%,98%"}
        )

        # then
        assert settings.filament_shrink == [100.0, 98.0]

    def test_a_prefix_dependent_default_is_a_value(self) -> None:
        """``set_default_value(new ConfigOptionInt(prefix == "branching" ? 2 : 3))``
        is expanded once per call site, so neither default is the prefix."""
        # given
        config = get_prusa_slicer_config()

        # then
        assert config.options["support_max_bridges_on_pillar"].default == 3
        assert (
            config.options["branchingsupport_max_bridges_on_pillar"].default
            == 2
        )


class TestUnknownKeysAreToleratedNotFatal:
    def test_a_key_from_a_newer_version_is_ignored(self) -> None:
        """The slice already produced output; an extra line is not a failure."""
        # when
        settings = OrcaSlicerSliceResultSettings.model_validate(
            {"layer_height": "0.2", "added_after_this_version": "whatever"}
        )

        # then
        assert settings.layer_height == 0.2

    def test_a_value_that_cannot_be_read_still_fails(self) -> None:
        """Tolerance is for unknown keys, not for values of known ones."""
        # when / then
        with pytest.raises(ValidationError):
            OrcaSlicerSliceResultSettings.model_validate(
                {"wall_loops": "not a number"}
            )
