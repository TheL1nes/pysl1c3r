from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFSource,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []


FIXTURES = Path(__file__).parents[2] / "test_data" / "models" / "three_mf"


def test_object_names_remain_separate_when_sources_disagree(tmp_path):
    project = tmp_path / "conflicting-names.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1" name="core"/></resources>'
            '<build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "Metadata/model_settings.config",
            '<config><object id="1"><metadata key="name" value="bambu"/>'
            "</object></config>",
        )
        archive.writestr(
            "Metadata/Slic3r_PE_model.config",
            '<config><object id="1"><metadata key="name" value="prusa"/>'
            "</object></config>",
        )
    obj = inspect_3mf_structure(project).objects[0]
    assert obj.name == "core"
    assert [
        (metadata.source, metadata.name) for metadata in obj.slicer_metadata
    ] == [
        (Project3MFSource.BAMBU_COMPATIBLE, "bambu"),
        (Project3MFSource.PRUSA, "prusa"),
    ]


@pytest.mark.parametrize(
    ("items", "message"),
    [
        ('<object id="1"/><object id="1"/>', "Duplicate 3MF object metadata"),
        ('<object id="2"/>', "Missing 3MF metadata object"),
    ],
)
def test_broken_slicer_object_metadata(tmp_path, items, message):
    project = tmp_path / "broken-object-metadata.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources>'
            '<build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "Metadata/model_settings.config", f"<config>{items}</config>"
        )
    with pytest.raises(ValueError, match=message):
        inspect_3mf_structure(project)


def test_invalid_declared_extruder_is_rejected(tmp_path):
    project = tmp_path / "invalid-extruder.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources>'
            '<build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "Metadata/model_settings.config",
            '<config><object id="1"><metadata key="extruder" value="-1"/>'
            "</object></config>",
        )
    with pytest.raises(ValueError, match="greater than or equal to 0"):
        inspect_3mf_structure(project)
