import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFSettings,
    Project3MFSource,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf.normalization import settings as conversion
from slicer_engine.utils.project_3mf.normalization.losses import metadata_losses
from slicer_engine.utils.project_3mf.normalization.settings import (
    BambuPrintSettings,
    prusa_settings,
)
from slicer_engine.utils.project_3mf.settings import (
    project_settings_result,
    read_prusa_project_settings,
)

__all__: list[str] = []


def test_real_bambu_materials_round_trip(tmp_path: Path):
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    with ZipFile(source) as archive:
        settings, _ = prusa_settings(project, archive)
    assert "; layer_height = 0.2" in settings
    assert "; perimeters = 2" in settings
    assert "; fill_density = 15.0%" in settings
    assert "; fill_pattern = grid" in settings
    assert "; seam_position = aligned" in settings
    assert "; perimeter_generator = arachne" in settings
    assert "; skirt_distance = 2.0" in settings
    assert "; skirt_height = 1" in settings
    assert "; skirts = 0" in settings
    assert "; support_material = 0" in settings
    assert "; support_material_buildplate_only = 0" in settings
    assert "; temperature = 220,220,220,220" in settings
    assert "; first_layer_temperature = 220,220,220,220" in settings
    target = tmp_path / "settings.3mf"
    with ZipFile(target, "w") as archive:
        archive.writestr("Metadata/Slic3r_PE.config", settings)
    with ZipFile(target) as archive:
        _, slots, _ = read_prusa_project_settings(archive)
    assert slots is not None
    assert [slot.color for slot in slots] == [
        "#00793D",
        "#000000",
        "#CD1126",
        "#FEFEFE",
    ]
    assert [slot.material for slot in slots] == ["PLA"] * 4
    assert [slot.density_g_cm3 for slot in slots] == [1.26] * 4


def test_incomplete_material_setting_is_not_silently_discarded():
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    assert project.material_slots is not None
    project.material_slots[0].density_g_cm3 = None
    with ZipFile(source) as archive:
        with pytest.raises(ValueError, match="Incomplete material setting"):
            prusa_settings(project, archive)


def test_non_rgb_material_color_is_rejected():
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    assert project.material_slots is not None
    project.material_slots[0].color = "#12345678"
    with ZipFile(source) as archive:
        with pytest.raises(ValueError, match="colors must be RGB"):
            prusa_settings(project, archive)


@pytest.mark.parametrize("value", ["20", "-1%", "101%", "nan%"])
def test_invalid_infill_density_is_rejected(value: str):
    with pytest.raises(ValueError):
        BambuPrintSettings.model_validate({"sparse_infill_density": value})


def test_numeric_infill_density_is_accepted():
    assert (
        BambuPrintSettings(sparse_infill_density=20).sparse_infill_density == 20
    )


def test_negative_skirt_height_is_rejected():
    with pytest.raises(ValueError):
        BambuPrintSettings(skirt_height=-1)


def test_incomplete_temperatures_are_reported(tmp_path: Path):
    assert (
        BambuPrintSettings(nozzle_temperature=None).nozzle_temperature is None
    )
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    source = tmp_path / "settings.3mf"
    with ZipFile(source, "w") as archive:
        archive.writestr(
            "Metadata/project_settings.config",
            json.dumps(
                {
                    "enable_support": "1",
                    "draft_shield": "enabled",
                    "sparse_infill_pattern": "crosshatch",
                    "seam_position": "aligned_back",
                    "wall_generator": None,
                    "skirt_height": None,
                    "support_on_build_plate_only": None,
                    "nozzle_temperature": ["210", "nil"],
                    "nozzle_temperature_initial_layer": ["220", "225"],
                }
            ),
        )
    with ZipFile(source) as archive:
        settings, missing = prusa_settings(project, archive)
        assert "; support_material = 1" in settings
        assert "; draft_shield = enabled" in settings
        assert missing == [
            "nozzle_temperature",
            "nozzle_temperature_initial_layer",
            "seam_position",
            "skirt_height",
            "sparse_infill_pattern",
            "support_on_build_plate_only",
            "wall_generator",
        ]


def test_missing_material_and_printer_values_are_reported(tmp_path: Path):
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    project.printers = []
    project.material_slots = []
    source = tmp_path / "settings.3mf"
    with ZipFile(source, "w") as archive:
        archive.writestr(
            "Metadata/project_settings.config",
            json.dumps(
                {
                    "printable_area": [],
                    "filament_type": [],
                    "nozzle_temperature": ["210", "220"],
                }
            ),
        )
    with ZipFile(source) as archive:
        settings, missing = prusa_settings(project, archive)
    assert settings == ""
    assert missing == ["filament_type", "nozzle_temperature", "printable_area"]


def test_unknown_metadata_attributes_are_reported(tmp_path: Path):
    # given
    source = tmp_path / "metadata.3mf"
    with ZipFile(source, "w") as archive:
        archive.writestr(
            "Metadata/model_settings.config",
            '<config><object id="1" custom="a">'
            '<part id="2" subtype="normal_part" custom="b"/>'
            '</object><plate custom="c">'
            '<metadata key="plater_id" value="1"/>'
            '<model_instance custom="d"/></plate></config>',
        )
    # when
    with ZipFile(source) as archive:
        objects, plates = metadata_losses(archive)
    # then
    assert [loss.keys for loss in objects] == [["@custom"], ["@custom"]]
    assert plates[0].keys == ["@custom", "model_instance/@custom"]


def test_invalid_printable_area_is_rejected():
    with pytest.raises(ValueError, match="printable area"):
        project_settings_result(
            Project3MFSettings(printable_area=["invalid"]),
            Project3MFSource.BAMBU_COMPATIBLE,
        )


def test_missing_and_oversized_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    empty = tmp_path / "empty.3mf"
    with ZipFile(empty, "w") as archive:
        assert metadata_losses(archive) == ([], [])
    with ZipFile(empty) as archive:
        assert prusa_settings(project, archive)[1] == []
    monkeypatch.setattr(conversion, "XML_SIZE_LIMIT", 1)
    with ZipFile(source) as archive:
        with pytest.raises(ValueError, match="settings exceed"):
            prusa_settings(project, archive)
