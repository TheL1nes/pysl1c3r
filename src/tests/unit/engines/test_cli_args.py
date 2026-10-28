import pytest

from slicer_engine.schemas.engines.prusa_slicer.options.fff_options import (
    InfillOptions,
    LayersAndPerimetersOptions,
    SupportMaterialOptions,
)
from slicer_engine.utils import generate_cli_args_for_slicer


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
    from slicer_engine.schemas.engines.prusa_slicer import InputOptions

    configs = [tmp_path / "first.ini", tmp_path / "second.ini"]
    for path in configs:
        path.touch()
    assert InputOptions(load=configs).convert_to_cli_args() == [
        "--load",
        str(configs[0]),
        "--load",
        str(configs[1]),
    ]
    assert InputOptions()._convert_option_value_by_type(
        "material_profile", ["PLA", "PETG"]
    ) == ["--material-profile", "PLA", "--material-profile", "PETG"]
    assert InfillOptions(fill_pattern="gyroid").convert_to_cli_args() == [
        "--fill-pattern",
        "gyroid",
    ]


def test_orca_list_arguments_and_json_extension_values():
    from slicer_engine.core import (
        BaseOrcaSlicerOptions,
        BaseOrcaSlicerProcessOptions,
    )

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
