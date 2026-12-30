from pathlib import Path

import pytest
from pydantic import Field

from pysl1c3r.core import (
    BaseOrcaSlicerOptions,
    BaseOrcaSlicerProcessOptions,
    BasePrusaSlicerOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer import InputOptions
from pysl1c3r.schemas.engines.prusa_slicer.options.fff_options import (
    InfillOptions,
    LayersAndPerimetersOptions,
    SupportMaterialOptions,
)
from pysl1c3r.utils import generate_cli_args_for_slicer

__all__: list[str] = []


@pytest.mark.parametrize(
    ("values", "expected"),
    [
        ({}, []),
        ({"support_material_angle": None}, []),
        ({"support_material": True}, ["--support-material"]),
        ({"support_material": False}, ["--support-material=0"]),
        (
            {"support_material_contact_distance": 0},
            ["--support-material-contact-distance=0.0"],
        ),
        (
            {"support_material_pattern": "rectilinear-grid"},
            ["--support-material-pattern", "rectilinear-grid"],
        ),
    ],
)
def test_prusa_cli_serialization(values: dict, expected: list[str]):
    assert (
        generate_cli_args_for_slicer(SupportMaterialOptions(**values))
        == expected
    )


def test_option_groups_preserve_explicit_values():
    args = generate_cli_args_for_slicer(
        SupportMaterialOptions(support_material=False),
        InfillOptions(fill_density=40),
        LayersAndPerimetersOptions(layer_height=0.15),
    )
    assert set(args) == {
        "--support-material=0",
        "--fill-density=40%",
        "--layer-height=0.15",
    }


def test_input_files_and_repeated_profiles(tmp_path):
    configs = [tmp_path / "first.ini", tmp_path / "second.ini"]
    for path in configs:
        path.touch()
    assert InputOptions(load=configs).convert_to_cli_args() == [
        "--load",
        configs[0].as_posix(),
        "--load",
        configs[1].as_posix(),
    ]
    assert InputOptions()._convert_option_value_by_type(
        "material_profile", ["PLA", "PETG"]
    ) == ["--material-profile", "PLA", "--material-profile", "PETG"]
    assert InfillOptions(fill_pattern="gyroid").convert_to_cli_args() == [
        "--fill-pattern",
        "gyroid",
    ]
    assert InputOptions(
        printer_profile="Bambu Lab P1P"
    ).convert_to_cli_args() == [
        "--printer-profile",
        "Bambu Lab P1P",
    ]
    assert (
        SupportMaterialOptions.model_validate(
            {"support_material_pattern": "none"}
        ).support_material_pattern
        is None
    )
    with pytest.raises(Exception, match="Not exists"):
        generate_cli_args_for_slicer(tmp_path / "missing.stl")


def test_file_paths_are_serialized_using_the_existing_option_bases(tmp_path):
    class PrusaPaths(BasePrusaSlicerOptions):
        datadir: Path

    class OrcaPaths(BaseOrcaSlicerOptions):
        load_settings: list[Path] = Field(default_factory=list)
        scale: float = 1

    assert PrusaPaths(datadir=tmp_path).convert_to_cli_args() == [
        "--datadir",
        str(tmp_path),
    ]
    assert OrcaPaths(
        load_settings=[tmp_path / "a.ini", tmp_path / "b.ini"]
    ).convert_to_cli_args() == [
        "--load-settings",
        f"{(tmp_path / 'a.ini').as_posix()};{(tmp_path / 'b.ini').as_posix()}",
    ]
    assert OrcaPaths(scale=2).convert_to_cli_args() == ["--scale", "2.0"]


def test_orca_list_arguments_and_json_extension_values():
    class PlateOptions(BaseOrcaSlicerOptions):
        plates: list[int]

    class MetadataOptions(BaseOrcaSlicerProcessOptions):
        metadata: dict[str, int]

    assert PlateOptions(plates=[1, 3]).convert_to_cli_args() == [
        "--plates",
        "1,3",
    ]
    assert MetadataOptions(metadata={"plate": 1}).to_dict() == {
        "metadata": {"plate": 1}
    }
    with pytest.raises(ValueError, match="Not supported type"):
        PlateOptions(plates=[]).convert_to_cli_args()
