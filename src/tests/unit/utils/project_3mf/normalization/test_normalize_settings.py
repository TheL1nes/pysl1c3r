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
    prusa_print_settings,
    prusa_settings,
    unconverted_settings,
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
    settings = prusa_settings(project)
    assert "; layer_height = 0.2" in settings
    assert "; perimeters = 2" in settings
    assert "; fill_density = 15.0%" in settings
    assert "; perimeter_generator = arachne" in settings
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
    with pytest.raises(ValueError, match="Incomplete material setting"):
        prusa_settings(project)


def test_non_rgb_material_color_is_rejected():
    source = (
        Path(__file__).parents[4]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    assert project.material_slots is not None
    project.material_slots[0].color = "#12345678"
    with pytest.raises(ValueError, match="colors must be RGB"):
        prusa_settings(project)


@pytest.mark.parametrize("value", ["20", "-1%", "101%", "nan%"])
def test_invalid_infill_density_is_rejected(value: str):
    with pytest.raises(ValueError):
        BambuPrintSettings.model_validate({"sparse_infill_density": value})


def test_numeric_infill_density_is_accepted():
    assert (
        BambuPrintSettings(sparse_infill_density=20).sparse_infill_density == 20
    )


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
        assert unconverted_settings(archive) == []
        assert metadata_losses(archive) == []
    project.file_path = empty
    assert prusa_print_settings(project) == []
    project.file_path = source
    monkeypatch.setattr(conversion, "XML_SIZE_LIMIT", 1)
    with ZipFile(source) as archive:
        with pytest.raises(ValueError, match="settings exceed"):
            unconverted_settings(archive)
    with pytest.raises(ValueError, match="settings exceed"):
        prusa_print_settings(project)
