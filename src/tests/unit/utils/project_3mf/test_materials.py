import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []


FIXTURES = Path(__file__).parents[3] / "test_data" / "models" / "three_mf"


def test_bambu_settings_preserve_missing_slot_values(tmp_path):
    project = tmp_path / "settings.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources>'
            '<build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "Metadata/project_settings.config",
            json.dumps(
                {
                    "filament_colour": ["#FFFFFF", ""],
                    "filament_type": ["PLA"],
                    "filament_density": ["1.25", "nil"],
                }
            ),
        )
    result = inspect_3mf_structure(project)
    assert result.printers == []
    assert result.material_slots is not None
    assert len(result.material_slots) == 2
    assert result.material_slots[0].density_g_cm3 == 1.25
    assert result.material_slots[1].color is None
    assert result.material_slots[1].material is None
    assert result.material_slots[1].density_g_cm3 is None


def test_project_settings_without_printer_or_slots(tmp_path):
    project = tmp_path / "empty-settings.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>',
        )
        archive.writestr("Metadata/project_settings.config", "{}")
    result = inspect_3mf_structure(project)
    assert result.printers == []
    assert result.material_slots is None


def test_project_settings_size_limit(tmp_path, monkeypatch):
    project = tmp_path / "large-settings.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>',
        )
        archive.writestr("Metadata/project_settings.config", "{}")
    monkeypatch.setattr(
        "slicer_engine.utils.project_3mf.settings.XML_SIZE_LIMIT", 1
    )
    with pytest.raises(ValueError, match="settings exceed size limit"):
        inspect_3mf_structure(project)


def test_invalid_material_metadata_is_rejected(tmp_path):
    project = tmp_path / "invalid-material.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>',
        )
        archive.writestr(
            "Metadata/project_settings.config", '{"filament_colour": ["bad"]}'
        )
    with pytest.raises(ValueError, match="String should match pattern"):
        inspect_3mf_structure(project)
