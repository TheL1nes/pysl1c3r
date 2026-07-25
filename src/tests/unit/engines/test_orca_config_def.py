"""The generated definition must agree with the profiles that ship with it.

This is the regression guard for the whole approach: the registry is extracted
from the OrcaSlicer C++ sources, while the ~1800 vendor presets under
``resources/orca_slicer_datadir`` were written against the same version. If a
key used by a shipped preset is unknown to the registry, or lands in a scope
the preset type does not cover, then the extraction is wrong -- and OrcaSlicer
would not tell us, because it drops unknown keys silently.
"""

import json
from pathlib import Path

import pytest

from slicer_engine.core.consts import ORCA_SLICER_SYSTEM_PATH
from slicer_engine.core.schema.orca_slicer_config import (
    OrcaSlicerConfigDefinition,
    get_orca_slicer_config,
)
from slicer_engine.core.types.orca_slicer.presets import OrcaSlicerPresetType

#: Preset bookkeeping that is not a slicing option.
_METADATA_KEYS = frozenset(
    {
        "type",
        "name",
        "from",
        "setting_id",
        "filament_id",
        "instantiation",
        "description",
        "version",
        "url",
        "force_update",
        "is_custom_defined",
        "renamed_from",
        "machine_model_list",
        "process_list",
        "filament_list",
        "machine_list",
        "sub_path",
        "model_id",
        "machine_tech",
        "family",
        "bed_model",
        "bed_texture",
        "hotend_model",
        "default_materials",
        # Identity of the preset a config was saved from, not a slicing option.
        "print_settings_id",
        "filament_settings_id",
        "printer_settings_id",
    }
)


def _shipped_presets() -> list[tuple[str, str, Path]]:
    """``(preset type, option key, file)`` for every shipped preset key."""
    entries: list[tuple[str, str, Path]] = []
    for path in sorted(ORCA_SLICER_SYSTEM_PATH.rglob("*.json")):
        try:
            data = json.loads(path.read_text())
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        preset_type = data.get("type")
        if preset_type not in set(OrcaSlicerPresetType):
            continue
        entries.extend(
            (preset_type, key, path)
            for key in data
            if key not in _METADATA_KEYS
        )
    return entries


@pytest.fixture(scope="module")
def config_def() -> OrcaSlicerConfigDefinition:
    return get_orca_slicer_config()


@pytest.fixture(scope="module")
def shipped_presets() -> list[tuple[str, str, Path]]:
    return _shipped_presets()


class TestRegistryCoversShippedProfiles:
    def test_profiles_were_found(
        self, shipped_presets: list[tuple[str, str, Path]]
    ) -> None:
        # then
        assert len(shipped_presets) > 1000

    def test_every_key_is_known_or_explicitly_legacy(
        self,
        config_def: OrcaSlicerConfigDefinition,
        shipped_presets: list[tuple[str, str, Path]],
    ) -> None:
        """Unknown keys must be explained by ``handle_legacy``.

        Anything else means the extraction missed an option.
        """
        # given
        legacy = config_def.legacy

        # when
        unexplained = {
            key
            for _, key, _ in shipped_presets
            if key not in config_def.options
            and key not in legacy.renames
            and key not in legacy.ignored
        }

        # then: the remainder are stale keys in the vendor profiles themselves
        # (typos such as ``inital_layer_height``) that OrcaSlicer discards.
        assert unexplained <= _KNOWN_STALE_PROFILE_KEYS, (
            f"registry is missing option keys: "
            f"{sorted(unexplained - _KNOWN_STALE_PROFILE_KEYS)}"
        )

    def test_keys_land_in_the_scope_of_their_preset_type(
        self,
        config_def: OrcaSlicerConfigDefinition,
        shipped_presets: list[tuple[str, str, Path]],
    ) -> None:
        """Keys OrcaSlicer keeps must be in that preset type's scope.

        ``resolve_key`` is used rather than a raw lookup so that keys
        ``handle_legacy`` discards (obsolete ones such as
        ``tree_support_with_infill``) are excluded, exactly as upstream does
        before the option is ever looked up.
        """
        # when
        misplaced = {
            (preset_type, key)
            for preset_type, key, _ in shipped_presets
            if (resolved := config_def.resolve_key(key)) is not None
            and not config_def.options[resolved].in_scope(
                OrcaSlicerPresetType(preset_type).scopes
            )
        }

        # then
        assert misplaced == set()


class TestRegistryMatchesTheBundledBinary:
    def test_version_matches_the_appimage(
        self, config_def: OrcaSlicerConfigDefinition
    ) -> None:
        """A definition from a different version would validate the wrong rules."""
        # given
        from slicer_engine.core.consts.orca_slicer_repo import (
            LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX,
        )

        # then
        assert (
            config_def.version
            == LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX.lstrip("v")
        )

    def test_core_metadata_was_extracted(
        self, config_def: OrcaSlicerConfigDefinition
    ) -> None:
        # then
        assert len(config_def.options) > 700
        assert len(config_def.enums) > 40
        assert config_def.exit_codes["CLI_SLICING_ERROR"] == -100

    @pytest.mark.parametrize(
        ("key", "expected_max", "expected_default"),
        [
            ("fuzzy_skin_point_distance", 5.0, 0.3),
            ("sparse_infill_density", 100.0, 20),
            ("wall_loops", 1000.0, 2),
        ],
    )
    def test_ranges_come_from_the_sources(
        self,
        config_def: OrcaSlicerConfigDefinition,
        key: str,
        expected_max: float,
        expected_default: object,
    ) -> None:
        # when
        option = config_def.get(key)

        # then
        assert option is not None
        assert option.max == expected_max
        assert option.default == expected_default


#: Keys used by shipped vendor profiles that this OrcaSlicer version does not
#: define at all -- misspellings and leftovers from other versions. OrcaSlicer
#: drops them silently, so they have no effect on a slice.
_KNOWN_STALE_PROFILE_KEYS = frozenset(
    {
        "bed_type",
        "detraction_speed",
        "extruder_clearance_dist_to_rod",
        "filament_scarf_gap",
        "filament_scarf_height",
        "filament_scarf_length",
        "filament_scarf_seam_type",
        "inital_layer_height",
        "nozzle_temperature_intial_layer",
        "tree_support_bramch_diameter_angle",
        "tree_support_branch_diameter_double_wall",
        "use_firmwware_retraction",
        "wall_infill_order",
    }
)
