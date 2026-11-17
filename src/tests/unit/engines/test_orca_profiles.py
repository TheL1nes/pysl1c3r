import json
from copy import deepcopy
from pathlib import Path

import pytest
from pydantic import JsonValue, TypeAdapter

from pysl1c3r.core import (
    ORCA_SLICER_SAFE_PROCESS_DEFAULTS,
    ORCA_SLICER_SYSTEM_PATH,
    InvalidSlicerSettingsError,
    OrcaSlicerProfileEnum,
    generate_inherits_system_file,
    get_orca_slicer_system_files,
)
from pysl1c3r.core.types.orca_slicer.bbl import OrcaSlcierBBLFilamentProfileType
from pysl1c3r.core.types.orca_slicer.prusa import (
    OrcaSlicerPrusaFilemantProfileType,
    OrcaSlicerPrusaPrinterProfileType,
    OrcaSlicerPrusaProcessProfileType,
)
from pysl1c3r.engines.configuration import merge_settings
from pysl1c3r.engines.orca_slicer.slice_files import (
    apply_filament_overrides,
    apply_process_overrides,
    generate_orca_slicer_slice_files,
)
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
    OrcaSlicerElegooSlicerSettings,
    OrcaSlicerPrusaSlicerSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.orca_slicer.options.filament_options import (
    CoolingFanOptions,
    FilamentPropertiesOptions,
    FilamentRetractionOptions,
    OrcaSlicerFilamentOptions,
    TemperatureOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    InfillOptions,
    LayersAndPerimetersOptions,
    OrcaSlicerProcessOptions,
    SupportOptions,
)

__all__: list[str] = []


@pytest.fixture
def overrides() -> OrcaSlicerBBLSliceSettings:
    return OrcaSlicerBBLSliceSettings(
        process_options=OrcaSlicerProcessOptions(
            layers_and_perimeters=LayersAndPerimetersOptions(
                layer_height=0.15, wall_loops=4
            ),
            infill=InfillOptions(sparse_infill_density="40%"),
            support=SupportOptions(enable_support=False),
        ),
        filament_options=OrcaSlicerFilamentOptions(
            temperature=TemperatureOptions(nozzle_temperature=[210, 220]),
            cooling_fan=CoolingFanOptions(fan_max_speed=80),
            filament_retraction=FilamentRetractionOptions(
                filament_wipe=[True, False]
            ),
        ),
    )


def test_overrides_merge_without_mutating_profiles(overrides):
    process: dict[str, JsonValue] = {"wall_loops": "2", "name": "base process"}
    filaments: list[dict[str, JsonValue]] = [
        {"filament_type": ["PLA"]},
        {"filament_type": ["PETG"]},
    ]
    original = deepcopy((process, filaments))
    assert apply_process_overrides(process, overrides) == {
        "name": "base process",
        "wall_loops": "4",
        "layer_height": "0.15",
        "sparse_infill_density": "40%",
        "enable_support": "0",
    }
    assert apply_filament_overrides(filaments, overrides) == [
        {
            **filament,
            "nozzle_temperature": [temperature],
            "fan_max_speed": "80",
            "filament_wipe": [wipe],
        }
        for filament, temperature, wipe in zip(
            filaments, ("210", "220"), ("1", "0"), strict=True
        )
    ]
    assert (process, filaments) == original


def test_per_slot_filament_overrides_take_precedence(overrides):
    filaments: list[dict[str, JsonValue]] = [
        {"filament_type": ["PLA"]},
        {"filament_type": ["PETG"]},
    ]
    overrides.slot_filament_options = [
        None,
        OrcaSlicerFilamentOptions(
            filament_properties=FilamentPropertiesOptions(
                filament_density=[2.0]
            ),
            temperature=TemperatureOptions(nozzle_temperature=[240]),
        ),
    ]
    result = apply_filament_overrides(filaments, overrides)
    assert result[0]["nozzle_temperature"] == ["210"]
    assert "filament_density" not in result[0]
    assert result[1]["nozzle_temperature"] == ["240"]
    assert result[1]["filament_density"] == ["2.0"]
    assert filaments == [
        {"filament_type": ["PLA"]},
        {"filament_type": ["PETG"]},
    ]
    assert overrides.filament_options is not None
    assert overrides.filament_options.temperature is not None
    overrides.filament_options.temperature.nozzle_temperature = [230]
    assert [
        item["nozzle_temperature"]
        for item in apply_filament_overrides(filaments, overrides)
    ] == [["230"], ["240"]]
    overrides.filament_options.temperature.nozzle_temperature = [200, 210, 220]
    with pytest.raises(
        InvalidSlicerSettingsError, match="one value per filament profile"
    ):
        apply_filament_overrides(filaments, overrides)
    overrides.filament_options.temperature.nozzle_temperature = [210, 220]
    overrides.slot_filament_options = [None]
    with pytest.raises(
        InvalidSlicerSettingsError, match="number of filament profiles"
    ):
        apply_filament_overrides(filaments, overrides)

    overrides.slot_filament_options = [
        OrcaSlicerFilamentOptions(
            temperature=TemperatureOptions(nozzle_temperature=[215, 225])
        ),
        None,
    ]
    with pytest.raises(InvalidSlicerSettingsError, match="exactly one value"):
        apply_filament_overrides(filaments, overrides)

    instance = OrcaSlicerBBLSlicerSettings(
        slot_filament_options=[None, OrcaSlicerFilamentOptions()]
    )
    settings = OrcaSlicerBBLSliceSettings(
        slot_filament_options=[OrcaSlicerFilamentOptions(), None]
    )
    effective = merge_settings(instance, settings)
    assert effective.slot_filament_options == settings.slot_filament_options
    assert instance.slot_filament_options != settings.slot_filament_options


def test_slot_overrides_require_profiles():
    settings = OrcaSlicerBBLSliceSettings(slot_filament_options=[None])
    with pytest.raises(
        InvalidSlicerSettingsError, match="require full printer"
    ):
        with generate_orca_slicer_slice_files(settings):
            pass


@pytest.mark.parametrize(
    ("settings", "bed"),
    [
        (OrcaSlicerBBLSlicerSettings(), "Cool Plate"),
        (
            OrcaSlicerBBLSlicerSettings(printer="Bambu Lab P1P 0.4 nozzle"),
            "High Temp Plate",
        ),
        (
            OrcaSlicerBBLSlicerSettings(
                options=PrintOptions(default_bed_type="Textured PEI Plate")
            ),
            "Textured PEI Plate",
        ),
        (
            OrcaSlicerBBLSlicerSettings(
                options=PrintOptions(printer_model="Custom printer")
            ),
            "High Temp Plate",
        ),
        (
            OrcaSlicerPrusaSlicerSettings(printer="Prusa CORE One 0.4 nozzle"),
            "High Temp Plate",
        ),
        (
            OrcaSlicerPrusaSlicerSettings(
                printer="Prusa CORE One INDX 4T HF 0.4 nozzle"
            ),
            "Textured PEI Plate",
        ),
        (OrcaSlicerElegooSlicerSettings(), "High Temp Plate"),
    ],
)
def test_profile_uses_orca_default_bed(
    settings: OrcaSlicerBBLSlicerSettings
    | OrcaSlicerPrusaSlicerSettings
    | OrcaSlicerElegooSlicerSettings,
    bed: str,
):
    with generate_orca_slicer_slice_files(settings) as paths:
        assert paths[0] is not None
        printer = json.loads(paths[0].read_text())
    assert printer["curr_bed_type"] == bed


@pytest.mark.parametrize("empty", [None, OrcaSlicerProcessOptions()])
def test_unset_overrides_preserve_profile(empty):
    process: dict[str, JsonValue] = {"wall_loops": "3", "layer_height": "0.2"}
    assert (
        apply_process_overrides(
            process, OrcaSlicerBBLSliceSettings(process_options=empty)
        )
        == process
    )


@pytest.mark.parametrize(
    "settings_class",
    [
        OrcaSlicerBBLSlicerSettings,
        OrcaSlicerElegooSlicerSettings,
        OrcaSlicerPrusaSlicerSettings,
    ],
)
def test_profile_files_include_overrides_and_are_cleaned_up(
    settings_class, overrides
):
    settings = settings_class(
        slicer_path=Path("/bin/true"),
        process_options=overrides.process_options,
        filament_options=overrides.filament_options,
    )
    original = settings.model_dump()
    with generate_orca_slicer_slice_files(settings) as paths:
        files = [path for path in paths if path is not None]
        assert len(files) == 2 + len(settings.filaments)
        printer, process, *filaments = [
            json.loads(path.read_text()) for path in files
        ]
        assert printer["name"] == settings.printer
        assert process["name"] == settings.process
        assert process["wall_loops"] == "4"
        assert process["enable_support"] == "0"
        assert len(filaments) == len(settings.filaments)
        assert all(f["nozzle_temperature"] == ["210", "220"] for f in filaments)
    assert all(not path.exists() for path in files)
    assert settings.model_dump() == original


@pytest.mark.parametrize("enabled", [False, True])
def test_partial_profiles_use_safe_process_defaults(enabled):
    settings = OrcaSlicerBBLSliceSettings(
        process_options=OrcaSlicerProcessOptions(
            support=SupportOptions(enable_support=True)
        )
        if enabled
        else None,
    )
    with generate_orca_slicer_slice_files(settings) as paths:
        printer, process, *filaments = paths
        assert printer is None and all(path is None for path in filaments)
        if enabled:
            assert process is not None
            assert json.loads(process.read_text()) == {
                **ORCA_SLICER_SAFE_PROCESS_DEFAULTS,
                "enable_support": "1",
            }
        else:
            assert process is None


def test_generated_prusa_profiles_resolve_and_have_typed_names() -> None:
    system = get_orca_slicer_system_files()[OrcaSlicerProfileEnum.PRUSA]
    root = Path(ORCA_SLICER_SYSTEM_PATH, "Prusa")
    cases = (
        (
            "machine",
            system.map_name_machine_path,
            TypeAdapter(OrcaSlicerPrusaPrinterProfileType),
            69,
        ),
        (
            "filament",
            system.map_name_filament_path,
            TypeAdapter(OrcaSlicerPrusaFilemantProfileType),
            332,
        ),
        (
            "process",
            system.map_name_process_path,
            TypeAdapter(OrcaSlicerPrusaProcessProfileType),
            357,
        ),
    )
    for kind, mapping, adapter, expected in cases:
        checked = 0
        for name, path in mapping.items():
            profile = json.loads((root / path).read_text())
            if profile.get("inherits") != f"Orca 2.5 Prusa {kind} base":
                continue
            resolved = generate_inherits_system_file(root, path, mapping)
            assert resolved["name"] == name
            assert "inherits" not in resolved
            assert adapter.validate_python(name) == name
            checked += 1
        assert checked == expected


@pytest.mark.parametrize(
    ("kind", "name"),
    [
        ("machine", "Prusa CORE One 0.4 nozzle"),
        ("filament", "Prusament PLA @CORE One"),
        ("process", "0.20mm SPEED @CORE One 0.4"),
    ],
)
def test_core_one_profiles_match_upstream(kind: str, name: str) -> None:
    system = get_orca_slicer_system_files()[OrcaSlicerProfileEnum.PRUSA]
    mappings = {
        "machine": system.map_name_machine_path,
        "filament": system.map_name_filament_path,
        "process": system.map_name_process_path,
    }
    mapping = mappings[kind]
    profile = generate_inherits_system_file(
        Path(ORCA_SLICER_SYSTEM_PATH, "Prusa"), mapping[name], mapping
    )
    for key in (
        "name",
        "inherits",
        "type",
        "setting_id",
        "instantiation",
        "filament_id",
    ):
        profile.pop(key, None)
    expected = (
        Path(__file__).parents[2]
        / "test_data/profiles/orca-2.5.1-core-one"
        / f"{kind}.json"
    )
    assert profile == json.loads(expected.read_text())


@pytest.mark.parametrize(
    ("name", "filament_type", "temperature", "vendor"),
    [
        ("AliZ PA-CF @P1-X1", "PA-CF", "290", "Aliz"),
        ("AliZ PETG @P1-X1", "PETG", "250", "Aliz"),
        ("AliZ PETG-CF @P1-X1", "PETG-CF", "275", "Aliz"),
        ("AliZ PETG-Metal @P1-X1", "PETG", "260", "Aliz"),
        ("AliZ PLA @P1-X1", "PLA", "220", "Aliz"),
        ("Bambu PLA Impact @BBL X1C", "PLA", "220", "Bambu Lab"),
        ("Generic SBS", "SBS", "235", "Generic"),
    ],
)
def test_bbl_moved_and_retired_profiles_resolve(
    name: str, filament_type: str, temperature: str, vendor: str
) -> None:
    filament = TypeAdapter(OrcaSlcierBBLFilamentProfileType).validate_python(
        name
    )
    settings = OrcaSlicerBBLSlicerSettings(filaments=[filament])
    system = get_orca_slicer_system_files()[OrcaSlicerProfileEnum.BBL]
    profile = generate_inherits_system_file(
        Path(ORCA_SLICER_SYSTEM_PATH, "BBL"),
        system.map_name_filament_path[settings.filaments[0]],
        system.map_name_filament_path,
    )
    assert profile["filament_type"] == [filament_type]
    assert profile["nozzle_temperature"] == [temperature]
    assert profile["filament_vendor"] == [vendor]


def test_bbl_p2s_profile_matches_upstream_settings() -> None:
    settings = OrcaSlicerBBLSlicerSettings(
        printer="Bambu Lab P2S 0.4 nozzle",
        filaments=["Bambu PLA Basic @BBL P2S"],
        process="0.20mm Standard @BBL P2S",
    )
    system = get_orca_slicer_system_files()[OrcaSlicerProfileEnum.BBL]
    root = Path(ORCA_SLICER_SYSTEM_PATH, "BBL")
    machine = generate_inherits_system_file(
        root,
        system.map_name_machine_path[settings.printer],
        system.map_name_machine_path,
    )
    filament = generate_inherits_system_file(
        root,
        system.map_name_filament_path[settings.filaments[0]],
        system.map_name_filament_path,
    )
    process = generate_inherits_system_file(
        root,
        system.map_name_process_path[settings.process],
        system.map_name_process_path,
    )
    assert machine["nozzle_diameter"] == ["0.4"]
    assert machine["printable_area"] == ["0x0", "256x0", "256x256", "0x256"]
    assert machine["printable_height"] == "256"
    assert filament["filament_type"] == ["PLA"]
    assert filament["filament_density"] == ["1.26"]
    assert filament["nozzle_temperature"] == ["220", "220", "220"]
    assert process["layer_height"] == "0.2"
    assert process["sparse_infill_density"] == "15%"
