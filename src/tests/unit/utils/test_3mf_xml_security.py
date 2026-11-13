from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []

MODEL = (
    '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>'
)


@pytest.mark.parametrize(
    ("entry", "root"),
    [
        ("3D/3dmodel.model", "model"),
        ("Metadata/model_settings.config", "config"),
        ("Metadata/Slic3r_PE_model.config", "config"),
        ("Metadata/slice_info.config", "config"),
        ("_rels/.rels", "Relationships"),
    ],
)
def test_dtd_is_rejected_before_entity_expansion(
    tmp_path: Path, entry: str, root: str
):
    path = tmp_path / "dtd.3mf"
    with ZipFile(path, "w") as archive:
        if entry != "3D/3dmodel.model":
            archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr(
            entry,
            f'<!DOCTYPE {root} [<!ENTITY payload "expanded">]><{root}>&payload;</{root}>',
        )
    with pytest.raises(ValueError, match="DTD is not permitted"):
        inspect_3mf_structure(path)


def test_duplicate_object_identifiers_are_rejected(tmp_path: Path):
    path = tmp_path / "duplicate-objects.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/><object id="1"/></resources>'
            '<build><item objectid="1"/></build></model>',
        )
    with pytest.raises(ValueError, match="Duplicate 3MF object identifier"):
        inspect_3mf_structure(path)


def test_same_object_identifier_in_different_models_is_valid(tmp_path: Path):
    path = tmp_path / "separate-models.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">'
            '<resources><object id="1"><components><component objectid="1" '
            'p:path="/3D/part.model"/></components></object></resources>'
            '<build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "3D/part.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources></model>',
        )
    project = inspect_3mf_structure(path)
    assert {(obj.model_path, obj.object_id) for obj in project.objects} == {
        ("3D/3dmodel.model", 1),
        ("3D/part.model", 1),
    }


@pytest.mark.parametrize(
    ("resources", "build"),
    [
        (
            '<object id="2"><components><component objectid="2"/></components></object>',
            '<item objectid="1"/>',
        ),
        (
            '<object id="2"><components><component objectid="3"/></components></object><object id="3"><components><component objectid="2"/></components></object>',
            '<item objectid="1"/>',
        ),
        (
            '<object id="2"><components><component objectid="2"/></components></object>',
            "",
        ),
    ],
)
def test_unplaced_component_cycles_are_rejected(
    tmp_path: Path, resources: str, build: str
):
    path = tmp_path / "unplaced-cycle.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            f'<resources><object id="1"/>{resources}</resources><build>{build}</build></model>',
        )
    with pytest.raises(ValueError, match="Cyclic 3MF components"):
        inspect_3mf_structure(path)


def test_unplaced_cycle_across_models_is_rejected(tmp_path: Path):
    path = tmp_path / "cross-model-cycle.3mf"
    namespace = (
        '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">'
    )
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            namespace + '<resources><object id="1"/><object id="2"><components>'
            '<component objectid="2" p:path="/3D/part.model"/></components></object>'
            '</resources><build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "3D/part.model",
            namespace + '<resources><object id="2"><components>'
            '<component objectid="2" p:path="/3D/3dmodel.model"/>'
            "</components></object></resources></model>",
        )
    with pytest.raises(ValueError, match="Cyclic 3MF components"):
        inspect_3mf_structure(path)


def test_shared_component_graph_is_valid(tmp_path: Path):
    path = tmp_path / "shared-components.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"><components><component objectid="2"/>'
            '<component objectid="3"/></components></object>'
            '<object id="2"><components><component objectid="4"/></components></object>'
            '<object id="3"><components><component objectid="4"/></components></object>'
            '<object id="4"/></resources><build><item objectid="1"/></build></model>',
        )
    project = inspect_3mf_structure(path)
    assert [item.object_id for item in project.instances[0].placed_objects] == [
        4,
        4,
    ]


def test_deep_component_chain_does_not_require_recursion(tmp_path: Path):
    path = tmp_path / "deep-components.3mf"
    objects = "".join(
        f'<object id="{i}"><components><component objectid="{i + 1}"/>'
        "</components></object>"
        for i in range(1, 1200)
    )
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            f'<resources>{objects}<object id="1200"/></resources>'
            '<build><item objectid="1"/></build></model>',
        )
    project = inspect_3mf_structure(path)
    assert project.instances[0].placed_objects[0].object_id == 1200


@pytest.mark.parametrize(
    ("entry", "settings"),
    [
        (
            "Metadata/model_settings.config",
            '<config><object id="1"><metadata key="name" value="one"/><metadata key="name" value="two"/></object></config>',
        ),
        (
            "Metadata/model_settings.config",
            '<config><object id="1"><part id="1" subtype="normal_part"><metadata key="extruder" value="1"/><metadata key="extruder" value="2"/></part></object></config>',
        ),
        (
            "Metadata/Slic3r_PE_model.config",
            '<config><object id="1"><volume firstid="0" lastid="0"><metadata key="volume_type" value="ModelPart"/><metadata key="volume_type" value="NegativeVolume"/></volume></object></config>',
        ),
        (
            "Metadata/model_settings.config",
            '<config><plate><metadata key="plater_id" value="1"/><metadata key="plater_id" value="2"/></plate></config>',
        ),
        (
            "Metadata/model_settings.config",
            '<config><plate><metadata key="plater_id" value="1"/><model_instance><metadata key="object_id" value="1"/><metadata key="object_id" value="2"/><metadata key="instance_id" value="0"/></model_instance></plate></config>',
        ),
    ],
)
def test_duplicate_xml_metadata_keys_are_rejected(
    tmp_path: Path, entry: str, settings: str
):
    path = tmp_path / "duplicate-metadata.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources><build><item objectid="1"/></build></model>',
        )
        archive.writestr(entry, settings)
    with pytest.raises(ValueError, match="Duplicate 3MF metadata key"):
        inspect_3mf_structure(path)


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        (
            '{"layer_height":"0.2","layer_height":"0.3"}',
            "Duplicate 3MF JSON key",
        ),
        ('{"unused":{"value":1,"value":2}}', "Duplicate 3MF JSON key"),
        ('{"unused":NaN}', "Invalid 3MF JSON constant"),
        ('{"unused":Infinity}', "Invalid 3MF JSON constant"),
        ('{"unused":-Infinity}', "Invalid 3MF JSON constant"),
    ],
)
def test_conflicting_or_nonstandard_project_json_is_rejected(
    tmp_path: Path, settings: str, message: str
):
    path = tmp_path / "invalid-settings.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr("Metadata/project_settings.config", settings)
    with pytest.raises(ValueError, match=message):
        inspect_3mf_structure(path)


def test_metadata_without_key_and_json_strings_remain_valid(tmp_path: Path):
    path = tmp_path / "valid-metadata.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources><build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "Metadata/model_settings.config",
            '<config><object id="1"><metadata face_count="12"/><metadata key="name" value="part"/></object></config>',
        )
        archive.writestr("Metadata/project_settings.config", '{"unused":"NaN"}')
    project = inspect_3mf_structure(path)
    assert project.objects[0].slicer_metadata[0].name == "part"
    assert project.project_setting_keys == ["unused"]
