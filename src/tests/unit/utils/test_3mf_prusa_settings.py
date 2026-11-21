import json
from zipfile import ZipFile

import pytest

from slicer_engine.schemas.engines.project_3mf import Project3MFSource
from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []


def test_prusa_quoted_strings_and_multiple_sources(tmp_path):
    project = tmp_path / "two-sources.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>',
        )
        archive.writestr(
            "Metadata/project_settings.config",
            json.dumps({"printer_model": "Bambu", "filament_type": ["PLA"]}),
        )
        archive.writestr(
            "Metadata/Slic3r_PE.config",
            "; printer_model = Prusa\\nModel\n"
            '; filament_type =  "PLA; silk"  ;PETG;   \n'
            '; filament_settings_id = "name \\"quoted\\"";"line\\nnext"\n'
            "; filament_density = 1.25,nil,1.2\n"
            "; filament_vendor = Other\\\\Vendor\n",
        )
    result = inspect_3mf_structure(project)
    assert [(item.source, item.model) for item in result.printers] == [
        (Project3MFSource.BAMBU_COMPATIBLE, "Bambu"),
        (Project3MFSource.PRUSA, "Prusa\nModel"),
    ]
    assert result.prusa_filament_vendor == "Other\\Vendor"
    assert result.material_slots is not None
    bambu, first, second, third = result.material_slots
    assert bambu.material == "PLA"
    assert first.material == "PLA; silk"
    assert first.profile == 'name "quoted"'
    assert second.profile == "line\nnext"
    assert second.density_g_cm3 is None
    assert third.material is None
    assert third.density_g_cm3 == 1.2


@pytest.mark.parametrize(
    ("config", "message"),
    [
        ('; filament_type = "unterminated\n', "Unterminated"),
        ('; filament_type = "escaped\\\n', "Invalid escaped"),
        ('; filament_type = "complete"unexpected\n', "separator"),
        ("; printer_model = trailing\\\n", "Invalid escaped"),
        ("; filament_type = PLA\n; filament_type = PETG\n", "Duplicate"),
        (
            "; filament_vendor = first\n; filament_vendor = second\n",
            "Duplicate",
        ),
    ],
)
def test_invalid_prusa_project_settings(tmp_path, config, message):
    project = tmp_path / "invalid-settings.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>',
        )
        archive.writestr("Metadata/Slic3r_PE.config", config)
    with pytest.raises(ValueError, match=message):
        inspect_3mf_structure(project)


def test_prusa_project_settings_size_limit(tmp_path, monkeypatch):
    project = tmp_path / "large-prusa-settings.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>',
        )
        archive.writestr(
            "Metadata/Slic3r_PE.config", "; printer_model = Prusa\n"
        )
    monkeypatch.setattr(
        "slicer_engine.utils.project_3mf_settings.XML_SIZE_LIMIT", 1
    )
    with pytest.raises(ValueError, match="settings exceed size limit"):
        inspect_3mf_structure(project)


def test_prusa_trailing_empty_material_slot(tmp_path):
    project = tmp_path / "empty-prusa-slot.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>',
        )
        archive.writestr(
            "Metadata/Slic3r_PE.config", "; filament_type = PLA;\n"
        )
    slots = inspect_3mf_structure(project).material_slots
    assert slots is not None
    assert [slot.material for slot in slots] == ["PLA", None]
