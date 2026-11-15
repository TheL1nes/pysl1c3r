from pathlib import Path

import pytest
from pydantic import TypeAdapter

from pysl1c3r.core import (
    ORCA_SLICER_SYSTEM_PATH,
    OrcaSlicerProfileEnum,
    generate_inherits_system_file,
    get_orca_slicer_system_files,
)
from pysl1c3r.core.types.orca_slicer.elegoo import (
    OrcaSlicerElegooFilamentProfileType,
)
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerElegooSlicerSettings

__all__: list[str] = []


@pytest.mark.parametrize("series", ["EC", "ECC"])
@pytest.mark.parametrize("material", ["PLA+", "PETG"])
def test_elegoo_preserves_case_distinct_filaments(
    series: str, material: str
) -> None:
    names = [
        f"Elegoo RAPID {material} @{series}",
        f"Elegoo Rapid {material} @{series}",
    ]
    adapter = TypeAdapter(OrcaSlicerElegooFilamentProfileType)
    settings = OrcaSlicerElegooSlicerSettings(
        filaments=[adapter.validate_python(name) for name in names]
    )
    system = get_orca_slicer_system_files()[OrcaSlicerProfileEnum.ELEGOO]
    paths = [system.map_name_filament_path[name] for name in settings.filaments]
    assert paths[0].as_posix().casefold() != paths[1].as_posix().casefold()
    for path in paths:
        profile = generate_inherits_system_file(
            Path(ORCA_SLICER_SYSTEM_PATH, "Elegoo"),
            path,
            system.map_name_filament_path,
        )
        assert profile["filament_type"] == [material.removesuffix("+")]
        assert profile["filament_vendor"] == ["Elegoo"]


def test_elegoo_profile_paths_are_case_insensitively_unique() -> None:
    system = get_orca_slicer_system_files()[OrcaSlicerProfileEnum.ELEGOO]
    for mapping in (
        system.map_name_machine_path,
        system.map_name_filament_path,
        system.map_name_process_path,
    ):
        paths = [path.as_posix().casefold() for path in mapping.values()]
        assert len(paths) == len(set(paths))
