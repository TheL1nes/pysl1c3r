import json
from copy import deepcopy
from typing import Annotated

import pytest
from pydantic import TypeAdapter, ValidationError

from pysl1c3r import OrcaSlicer
from pysl1c3r.core import ORCA_SLICER_SAFE_PROCESS_DEFAULTS
from pysl1c3r.core.catalog import ORCA, registered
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
from pysl1c3r.schemas.engines.orca_slicer.settings.slicer_settings import (
    OrcaCatalogSlicerSettings,
)

__all__: list[str] = []


def test_missing_printer_defaults_are_reported() -> None:
    # given
    settings = OrcaCatalogSlicerSettings(printer="MyMarlin 0.4 nozzle")
    engine = OrcaSlicer(slicer_settings=settings)

    # when / then
    with pytest.raises(ValueError, match="Provide process profile"):
        engine.slicer.resolve_settings(None)
    with pytest.raises(ValueError, match="Provide material and process"):
        with generate_orca_slicer_slice_files(settings):
            pass


def test_registered_profile_checks_selected_catalogs() -> None:
    # given
    profile = TypeAdapter(
        Annotated[str, registered(ORCA["machine"], ORCA["filament"])]
    )
    # when
    filament = profile.validate_python("FusRock ABS-GF @System")
    # then
    assert filament == "FusRock ABS-GF @System"
    with pytest.raises(ValidationError, match="Unknown profile"):
        profile.validate_python("Unknown filament")


def test_profile_metadata_respects_explicit_options() -> None:
    # given
    engine = OrcaSlicer()
    with generate_orca_slicer_slice_files(engine.slicer_settings) as paths:
        defaults = json.loads(engine.slicer.options_configuration(None, paths))
    assert "filament_ids" not in defaults
    assert "filament_settings_id" not in defaults
    settings = OrcaSlicerBBLSliceSettings(
        filaments=["Generic PLA @BBL P1P", "Generic PETG @BBL P1P"],
        options=PrintOptions(filament_ids=["custom", "custom"]),
    )
    with generate_orca_slicer_slice_files(
        engine.slicer.resolve_settings(settings)
    ) as paths:
        # when
        options = json.loads(
            engine.slicer.options_configuration(settings, paths)
        )

    # then
    assert options["filament_settings_id"] == settings.filaments
    assert options["filament_ids"] == ["custom", "custom"]
    assert "printer_settings_id" not in options
    assert "print_settings_id" not in options

    settings.options = None
    with generate_orca_slicer_slice_files(
        engine.slicer.resolve_settings(settings)
    ) as paths:
        filament = paths[2]
        assert filament is not None
        data = json.loads(filament.read_text())
        data.pop("filament_id", None)
        filament.write_text(json.dumps(data))
        options = json.loads(
            engine.slicer.options_configuration(settings, paths)
        )
    assert options["filament_ids"] == ["", "OFYPdQJh"]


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
    process = {"wall_loops": "2", "name": "base process"}
    filaments = [{"filament_type": ["PLA"]}, {"filament_type": ["PETG"]}]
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
            "nozzle_temperature": ["210", "220"],
            "fan_max_speed": "80",
            "filament_wipe": ["1", "0"],
        }
        for filament in filaments
    ]
    assert (process, filaments) == original


@pytest.mark.parametrize("empty", [None, OrcaSlicerProcessOptions()])
def test_unset_overrides_preserve_profile(empty):
    process = {"wall_loops": "3", "layer_height": "0.2"}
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


@pytest.mark.parametrize(
    ("settings", "filament_id", "setting_id"),
    [
        (
            OrcaSlicerBBLSlicerSettings(filaments=["Generic TPU"]),
            "OFgbpcy9",
            "GFSR99",
        ),
        (
            OrcaSlicerElegooSlicerSettings(
                filaments=["Elegoo PLA @0.2 nozzle"]
            ),
            "OFvgE0Zh",
            "g5M60iK3oBpmDv68",
        ),
        (
            OrcaSlicerPrusaSlicerSettings(
                filaments=["Prusament PLA @CORE One"]
            ),
            "OFnO4wnf",
            "PuujUMjNKLZvZNAH",
        ),
    ],
)
def test_inherited_filament_id_matches_orca_profile(
    settings: OrcaSlicerBBLSlicerSettings
    | OrcaSlicerElegooSlicerSettings
    | OrcaSlicerPrusaSlicerSettings,
    filament_id: str,
    setting_id: str,
) -> None:
    # when
    with generate_orca_slicer_slice_files(settings) as paths:
        filament = paths[2]
        assert filament is not None
        profile = json.loads(filament.read_text())

    # then
    assert profile["filament_id"] == filament_id
    assert profile["setting_id"] == setting_id
