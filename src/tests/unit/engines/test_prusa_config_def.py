"""The generated definition must agree with the presets that ship with it.

This is the regression guard for the whole approach: the registry is extracted
from the PrusaSlicer C++ sources, while the bundled presets under
``resources/prusa_slicer_*_datadir`` were written against the same version. A
key a shipped preset uses but the registry does not know means the extraction
is wrong -- and PrusaSlicer would not say so, because ``ConfigBase::load``
swallows ``UnknownOptionException`` and ``handle_legacy`` drops the rest.
"""

import configparser
from pathlib import Path

import pytest

from slicer_engine.core.consts.prusa_slicer import (
    PATH_TO_PRUSA_SLICER_FDM_DATADIR,
    PATH_TO_PRUSA_SLICER_SLA_DATADIR,
)
from slicer_engine.core.schema.prusa_slicer_config import (
    PrusaSlicerConfigDefinition,
    get_prusa_slicer_config,
)
from slicer_engine.core.types.prusa_slicer.technologies import (
    PrusaSlicerTechnology,
)

#: Preset bookkeeping rather than slicing settings.
_METADATA_KEYS = frozenset(
    {
        "name",
        "inherits",
        "from",
        "version",
        "description",
        "renamed_from",
        "instantiation",
        "setting_id",
        "filament_id",
        "print_settings_id",
        "filament_settings_id",
        "printer_settings_id",
        "sla_print_settings_id",
        "sla_material_settings_id",
        "physical_printer_settings_id",
        "compatible_printers",
        "compatible_prints",
        "compatible_printers_condition",
        "compatible_prints_condition",
        "printer_model",
        "printer_variant",
        "printer_technology",
    }
)


def _shipped_presets() -> list[Path]:
    """Every preset file the wrapper ships, excluding the app's own config."""
    return sorted(
        path
        for root in (
            PATH_TO_PRUSA_SLICER_FDM_DATADIR,
            PATH_TO_PRUSA_SLICER_SLA_DATADIR,
        )
        for path in Path(root).rglob("*.ini")
        if path.name != "PrusaSlicer.ini"
    )


def _keys_of(path: Path) -> set[str]:
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    parser.read_string("[_]\n" + path.read_text())
    return {key for section in parser.sections() for key in parser[section]}


@pytest.fixture(scope="module")
def config() -> PrusaSlicerConfigDefinition:
    return get_prusa_slicer_config()


@pytest.fixture(scope="module")
def shipped_keys() -> set[str]:
    return {key for path in _shipped_presets() for key in _keys_of(path)}


class TestRegistryCoversShippedPresets:
    def test_presets_were_found(self) -> None:
        # then
        assert len(_shipped_presets()) > 10

    def test_every_key_is_known_or_explicitly_legacy(
        self, config: PrusaSlicerConfigDefinition, shipped_keys: set[str]
    ) -> None:
        """The check that catches a parser that missed a whole option family."""
        # when
        unknown = {
            key
            for key in shipped_keys
            if key not in config.options
            and key not in _METADATA_KEYS
            and key not in config.legacy.renames
            and key not in config.legacy.ignored
        }

        # then
        assert unknown == set()


class TestRegistryMatchesTheBundledBinary:
    def test_version_matches_the_appimage(
        self, config: PrusaSlicerConfigDefinition
    ) -> None:
        # given
        from slicer_engine.core.consts.prusa_slicer_repo import (
            LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX,
        )

        # then
        assert config.version == LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX

    def test_core_metadata_was_extracted(
        self, config: PrusaSlicerConfigDefinition
    ) -> None:
        # then
        assert len(config.options) > 600
        assert len(config.enums) >= 30

    def test_every_enum_option_resolved_its_values(
        self, config: PrusaSlicerConfigDefinition
    ) -> None:
        """PrusaSlicer declares enums five different ways; all must be read."""
        # when
        unresolved = sorted(
            key
            for key, option in config.options.items()
            if option.value_kind == "enum"
            and not option.open_ended_values
            and not option.allowed_values
        )

        # then
        assert unresolved == []

    def test_options_built_from_a_prefix_are_present(
        self, config: PrusaSlicerConfigDefinition
    ) -> None:
        """``init_sla_support_params`` is called twice and its keys are
        ``prefix + name``, so none of them appear as a string literal."""
        # then
        assert config.get("support_head_front_diameter") is not None
        assert config.get("branchingsupport_head_front_diameter") is not None

    @pytest.mark.parametrize(
        ("key", "expected_min", "expected_max"),
        [
            ("fill_density", 0.0, 100.0),
            ("perimeters", 0.0, 10000.0),
            ("wipe_tower_extra_spacing", 100.0, 300.0),
        ],
    )
    def test_bounds_come_from_the_sources(
        self,
        config: PrusaSlicerConfigDefinition,
        key: str,
        expected_min: float | None,
        expected_max: float | None,
    ) -> None:
        # when
        option = config.options[key]

        # then
        assert option.min == expected_min
        assert option.max == expected_max


class TestTechnologyPartition:
    def test_both_technologies_have_options(
        self, config: PrusaSlicerConfigDefinition
    ) -> None:
        # then
        assert len(config.keys_of(PrusaSlicerTechnology.FFF)) > 300
        assert len(config.keys_of(PrusaSlicerTechnology.SLA)) > 100

    def test_shared_options_belong_to_both(
        self, config: PrusaSlicerConfigDefinition
    ) -> None:
        """``layer_height`` is in both full configurations upstream."""
        # when
        option = config.options["layer_height"]

        # then
        assert option.in_technology(PrusaSlicerTechnology.FFF)
        assert option.in_technology(PrusaSlicerTechnology.SLA)
