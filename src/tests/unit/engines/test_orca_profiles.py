import json
from copy import deepcopy
from pathlib import Path

import pytest

from slicer_engine.engines.orca_slicer.slice_files import (
    _apply_filament_overrides,
    _apply_process_overrides,
    generate_orca_slicer_slice_files,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
    OrcaSlicerElegooSlicerSettings,
    OrcaSlicerPrusaSlicerSettings,
)
from slicer_engine.schemas.engines.orca_slicer.options.filament_options import (
    CoolingFanOptions,
    FilamentRetractionOptions,
    OrcaSlicerFilamentOptions,
    TemperatureOptions,
)
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    InfillOptions,
    LayersAndPerimetersOptions,
    OrcaSlicerProcessOptions,
    SupportOptions,
)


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
    assert _apply_process_overrides(process, overrides) == {
        "name": "base process",
        "wall_loops": "4",
        "layer_height": "0.15",
        "sparse_infill_density": "40%",
        "enable_support": "0",
    }
    assert _apply_filament_overrides(filaments, overrides) == [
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
        _apply_process_overrides(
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
async def test_profile_files_include_overrides_and_are_cleaned_up(
    settings_class, overrides
):
    settings = settings_class(
        slicer_path=Path("/bin/true"),
        process_options=overrides.process_options,
        filament_options=overrides.filament_options,
    )
    original = settings.model_dump()
    async with generate_orca_slicer_slice_files(settings) as paths:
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
async def test_partial_profiles_use_safe_process_defaults(enabled):
    from slicer_engine.core import ORCA_SLICER_SAFE_PROCESS_DEFAULTS

    settings = OrcaSlicerBBLSliceSettings(
        process_options=OrcaSlicerProcessOptions(
            support=SupportOptions(enable_support=True)
        )
        if enabled
        else None,
    )
    async with generate_orca_slicer_slice_files(settings) as paths:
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
