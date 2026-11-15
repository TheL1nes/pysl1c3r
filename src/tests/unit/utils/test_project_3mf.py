import json
import tracemalloc
from pathlib import Path
from unittest.mock import Mock
from zipfile import ZipFile

import pytest

from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFPlateReferenceStatus,
    Project3MFSource,
    Project3MFUnit,
)
from pysl1c3r.utils.project_3mf import (
    BAMBU_PROJECT_SETTINGS_PATH,
    inspect_3mf_structure,
    read_3mf_material_configuration,
)

__all__: list[str] = []

FIXTURES = Path(__file__).parents[2] / "test_data" / "models" / "three_mf"


def test_material_configuration_uses_project_metadata():
    settings = read_3mf_material_configuration(
        FIXTURES / "kuwait-multiplate.3mf"
    )
    assert settings is not None
    assert settings.filament_colour == [
        "#00793D",
        "#000000",
        "#CD1126",
        "#FEFEFE",
    ]
    assert settings.flush_multiplier == [1.0]
    assert settings.flush_volumes_matrix == [
        0 if source == target else 280
        for source in range(4)
        for target in range(4)
    ]
    assert (
        read_3mf_material_configuration(FIXTURES / "prusa-fdm-roundtrip.3mf")
        is None
    )


def test_material_configuration_rejects_ambiguous_project_settings(
    tmp_path: Path,
):
    path = tmp_path / "duplicate.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(BAMBU_PROJECT_SETTINGS_PATH, "{}")
        with pytest.warns(UserWarning, match="Duplicate name"):
            archive.writestr(BAMBU_PROJECT_SETTINGS_PATH, "{}")
    with pytest.raises(ValueError, match="duplicate"):
        read_3mf_material_configuration(path)


def test_material_configuration_allows_overriding_invalid_project_value(
    tmp_path: Path,
):
    path = tmp_path / "project.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            BAMBU_PROJECT_SETTINGS_PATH,
            '{"filament_colour": ["#FF0000", null], "flush_multiplier": [-1], "flush_multiplier_fast": ["0.5"]}',
        )
    with pytest.raises(ValueError, match="flush_multiplier"):
        read_3mf_material_configuration(path)
    settings = read_3mf_material_configuration(
        path, overridden={"flush_multiplier"}
    )
    assert settings is not None
    assert settings.filament_colour == ["#FF0000", ""]
    assert settings.flush_multiplier is None
    assert settings.flush_multiplier_fast == [0.5]


def test_material_configuration_limits_metadata_size(
    tmp_path: Path, monkeypatch
):
    project = tmp_path / "large-settings.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(BAMBU_PROJECT_SETTINGS_PATH, '{"filament_colour": []}')
    monkeypatch.setattr("pysl1c3r.utils.project_3mf.XML_SIZE_LIMIT", 8)
    with pytest.raises(ValueError, match="size limit"):
        read_3mf_material_configuration(project)


def test_prusa_project_structure():
    project = inspect_3mf_structure(FIXTURES / "prusa-fdm-roundtrip.3mf")

    assert project.application == "PrusaSlicer-2.9.6"
    assert project.printers[0].source == Project3MFSource.PRUSA
    assert project.printers[0].model == "XL5IS"
    assert project.printers[0].nozzle_diameters_mm == [0.4] * 5
    assert project.prusa_filament_vendor == "Fiberlogy"
    assert project.material_slots is not None
    assert len(project.material_slots) == 5
    assert project.material_slots[0].source == Project3MFSource.PRUSA
    assert project.material_slots[0].material == "PVA"
    assert project.material_slots[0].profile == "Fiberlogy BVOH @XL"
    assert project.material_slots[0].density_g_cm3 == 1.14
    assert project.material_slots[0].diameter_mm == 1.75
    assert project.material_slots[0].manufacturer is None
    assert project.unit == Project3MFUnit.MILLIMETER
    assert [obj.object_id for obj in project.objects] == [1, 2]
    assert [item.object_id for item in project.instances] == [1, 2]
    assert project.instances[0].transform.values[9:] == pytest.approx(
        (109.438736, 195.194153, 18)
    )
    assert project.plates is None
    metadata = project.objects[0].slicer_metadata[0]
    assert metadata.source == Project3MFSource.PRUSA
    assert metadata.name == "Shape-Box"
    assert metadata.declared_extruder is None
    assert [part.declared_extruder for part in metadata.parts] == [3, 0]
    assert [
        (part.name, part.first_triangle, part.last_triangle)
        for part in metadata.parts
    ] == [
        ("Shape-Box", 0, 11),
        ("Generic-Box", 12, 23),
    ]


def test_bambu_project_structure():
    project = inspect_3mf_structure(FIXTURES / "bambu-auto-pa-line-dual.3mf")

    assert project.application == "BambuStudio-02.00.02.01"
    assert project.printers[0].model == "Bambu Lab H2D"
    assert project.printers[0].nozzle_diameters_mm == [0.4, 0.4]
    assert project.material_slots is not None
    assert len(project.material_slots) == 8
    assert project.material_slots[0].color == "#0080C0"
    assert project.material_slots[0].material == "PLA"
    assert project.material_slots[0].density_g_cm3 == 1.26
    assert project.material_slots[0].diameter_mm == 1.75
    assert [
        obj.object_id
        for obj in project.objects
        if obj.model_path == "3D/3dmodel.model"
    ] == list(range(3, 11))
    external = [
        obj
        for obj in project.objects
        if obj.model_path == "3D/Objects/object_1.model"
    ]
    assert [obj.object_id for obj in external] == [1, 2]
    assert (
        project.objects[0].components[0].model_path
        == "3D/Objects/object_1.model"
    )
    metadata = project.objects[0].slicer_metadata[0]
    assert metadata.source == Project3MFSource.BAMBU_COMPATIBLE
    assert metadata.name == "立方体"
    assert metadata.declared_extruder == 1
    object_four = next(
        obj
        for obj in project.objects
        if obj.object_id == 4 and obj.model_path == "3D/3dmodel.model"
    )
    assert object_four.slicer_metadata[0].declared_extruder == 2
    assert object_four.slicer_metadata[0].parts[0].declared_extruder == 2
    assert [(part.part_id, part.kind) for part in metadata.parts] == [
        (1, "normal_part"),
        (2, "modifier_part"),
    ]
    assert project.plates is not None
    assert len(project.plates) == 1
    assert project.plates[0].plate_id == 1
    assert [item.object_id for item in project.plates[0].instances] == list(
        range(3, 11)
    )
    assert [
        item.build_item_index for item in project.plates[0].instances
    ] == list(range(8))
    assert all(
        item.status == Project3MFPlateReferenceStatus.RESOLVED
        for item in project.plates[0].instances
    )


def test_real_multiplate_project_materials_and_previews():
    project = inspect_3mf_structure(FIXTURES / "kuwait-multiplate.3mf")

    assert project.printers[0].model == "Bambu Lab A1"
    assert project.material_slots is not None
    assert [slot.color for slot in project.material_slots] == [
        "#00793D",
        "#000000",
        "#CD1126",
        "#FEFEFE",
    ]
    assert [slot.material for slot in project.material_slots] == ["PLA"] * 4
    assert project.plates is not None
    assert [plate.plate_id for plate in project.plates] == [1, 2]
    assert [
        plate.instances[0].build_item_index for plate in project.plates
    ] == [0, 1]
    assert all(
        plate.instances[0].status == Project3MFPlateReferenceStatus.RESOLVED
        for plate in project.plates
    )
    assert {preview.plate_id for preview in project.previews} >= {1, 2}


def test_unsafe_archive_path_is_rejected(tmp_path):
    project = tmp_path / "unsafe.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr("../outside", "data")

    with pytest.raises(ValueError, match="Unsafe 3MF archive path"):
        inspect_3mf_structure(project)


def test_standard_3mf_defaults_and_boolean_printable(tmp_path):
    project = tmp_path / "standard.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1" name="box"/></resources>'
            '<build><item objectid="1" printable="true"/></build></model>',
        )

    result = inspect_3mf_structure(project)
    assert result.application is None
    assert result.unit == Project3MFUnit.MILLIMETER
    assert result.objects[0].name == "box"
    assert result.instances[0].printable is True
    assert result.instances[0].transform.values == (
        1,
        0,
        0,
        0,
        1,
        0,
        0,
        0,
        1,
        0,
        0,
        0,
    )
    assert result.plates is None


def test_missing_external_component_is_rejected(tmp_path):
    project = tmp_path / "missing.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">'
            '<resources><object id="1"><components><component objectid="2" '
            'p:path="/3D/missing.model"/></components></object></resources>'
            '<build><item objectid="1"/></build></model>',
        )

    with pytest.raises(ValueError, match="Missing 3MF component model"):
        inspect_3mf_structure(project)


@pytest.mark.parametrize(
    ("contents", "error"),
    [
        (
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources/><build><item objectid="1" transform="1 2"/></build></model>',
            "3MF transform must contain 12 values",
        ),
        ('<model xmlns="urn:incorrect"/>', "Invalid 3MF model namespace"),
    ],
)
def test_invalid_model_is_rejected(tmp_path, contents, error):
    project = tmp_path / "invalid.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr("3D/3dmodel.model", contents)
    with pytest.raises(ValueError, match=error):
        inspect_3mf_structure(project)


def test_duplicate_archive_path_is_rejected(tmp_path):
    project = tmp_path / "duplicate.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr("3D/3dmodel.model", "")
        with pytest.warns(UserWarning, match="Duplicate name"):
            archive.writestr("3D/3dmodel.model", "")
    with pytest.raises(ValueError, match="duplicate paths"):
        inspect_3mf_structure(project)


def test_large_xml_is_rejected(tmp_path, monkeypatch):
    project = tmp_path / "large.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>',
        )
        archive.writestr("Metadata/model_settings.config", "too large")
    monkeypatch.setattr("pysl1c3r.utils.project_3mf.XML_SIZE_LIMIT", 1)
    with pytest.raises(ValueError, match="exceeds size limit"):
        inspect_3mf_structure(project)


def test_external_build_item_and_broken_references(tmp_path):
    model = (
        '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
        'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">'
        '<resources/><build><item objectid="2" p:path="/3D/part.model"/>'
        "</build></model>"
    )
    part = (
        '<model unit="inch" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
        '<resources><object id="2"/></resources></model>'
    )
    project = tmp_path / "external.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr("3D/3dmodel.model", model)
        archive.writestr("3D/part.model", part)
    result = inspect_3mf_structure(project)
    assert result.instances[0].model_path == "3D/part.model"
    assert result.objects[0].object_id == 2
    assert result.objects[0].model_path == "3D/part.model"
    assert result.instances[0].placed_objects[
        0
    ].transform.values == pytest.approx(
        (25.4, 0, 0, 0, 25.4, 0, 0, 0, 25.4, 0, 0, 0)
    )

    with ZipFile(project, "w") as archive:
        archive.writestr("3D/3dmodel.model", model)
    with pytest.raises(ValueError, match="Missing 3MF build model"):
        inspect_3mf_structure(project)

    with ZipFile(project, "w") as archive:
        archive.writestr("3D/3dmodel.model", model)
        archive.writestr("3D/part.model", part.replace('id="2"', 'id="3"'))
    with pytest.raises(ValueError, match="Missing 3MF build object"):
        inspect_3mf_structure(project)


def test_missing_component_object_is_rejected(tmp_path):
    project = tmp_path / "broken.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"><components><component objectid="2"/>'
            '</components></object></resources><build><item objectid="1"/>'
            "</build></model>",
        )
    with pytest.raises(ValueError, match="Missing 3MF component object"):
        inspect_3mf_structure(project)


def test_large_mesh_is_inspected_without_retaining_vertices(
    tmp_path, monkeypatch
):
    project = tmp_path / "large-mesh.3mf"
    with ZipFile(project, "w") as archive:
        with archive.open("3D/3dmodel.model", "w") as model:
            model.write(
                b'<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
                b'<resources><object id="1"><mesh><vertices>'
            )
            for _ in range(200):
                model.write(b'<vertex x="1" y="2" z="3"/>' * 1000)
            model.write(
                b"</vertices></mesh></object></resources>"
                b'<build><item objectid="1"/></build></model>'
            )
    monkeypatch.setattr("pysl1c3r.utils.project_3mf.XML_SIZE_LIMIT", 1)
    tracemalloc.start()
    try:
        result = inspect_3mf_structure(project)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert result.objects[0].object_id == 1
    assert peak < 8 * 1024 * 1024


@pytest.mark.parametrize(
    ("limit", "value", "error"),
    [
        ("MODEL_STRUCTURE_ELEMENT_LIMIT", 1, "too many elements"),
        ("MODEL_STRUCTURE_TEXT_LIMIT", 1, "too much text"),
    ],
)
def test_model_structure_limits(tmp_path, monkeypatch, limit, value, error):
    project = tmp_path / "structure.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<metadata name="Application">example</metadata></model>',
        )
    monkeypatch.setattr(f"pysl1c3r.utils.project_3mf.{limit}", value)
    with pytest.raises(ValueError, match=error):
        inspect_3mf_structure(project)


def test_model_structure_limit_counts_attributes(tmp_path, monkeypatch):
    project = tmp_path / "attributes.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            f'<resources><object id="1" name="{"x" * 1000}"/></resources>'
            '<build><item objectid="1"/></build></model>',
        )
    monkeypatch.setattr(
        "pysl1c3r.utils.project_3mf.MODEL_STRUCTURE_TEXT_LIMIT", 500
    )
    with pytest.raises(ValueError, match="too much text"):
        inspect_3mf_structure(project)
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            f'<metadata name="Application">{"x" * 1000}</metadata></model>',
        )
    with pytest.raises(ValueError, match="too much text"):
        inspect_3mf_structure(project)


@pytest.mark.parametrize(
    ("limit", "value", "error"),
    [
        ("MODEL_STRUCTURE_ELEMENT_LIMIT", 9, "too many elements"),
        ("MODEL_STRUCTURE_TEXT_LIMIT", 550, "too much text"),
        ("MODEL_XML_TOTAL_SIZE_LIMIT", 500, "model XML exceeds total size"),
    ],
)
def test_model_structure_limits_cover_all_referenced_models(
    tmp_path, monkeypatch, limit, value, error
):
    project = tmp_path / "separate-models.3mf"
    core = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    production = (
        "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
    )
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            f'<model xmlns="{core}" xmlns:p="{production}"><build>'
            '<item objectid="1" p:path="/3D/one.model"/>'
            '<item objectid="2" p:path="/3D/two.model"/>'
            "</build></model>",
        )
        for name, object_id in (("one", 1), ("two", 2)):
            archive.writestr(
                f"3D/{name}.model",
                f'<model xmlns="{core}"><resources>'
                f'<object id="{object_id}" name="{"x" * 40}"/>'
                "</resources></model>",
            )
    assert len(inspect_3mf_structure(project).objects) == 2
    monkeypatch.setattr(f"pysl1c3r.utils.project_3mf.{limit}", value)
    with pytest.raises(ValueError, match=error):
        inspect_3mf_structure(project)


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


def test_component_transform_is_composed_in_build_order(tmp_path):
    project = tmp_path / "transforms.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/><object id="2"><components>'
            '<component objectid="1" transform="1 0 0 0 1 0 0 0 1 2 0 0"/>'
            "</components></object></resources><build>"
            '<item objectid="2" transform="0 1 0 -1 0 0 0 0 1 10 20 0"/>'
            "</build></model>",
        )
    result = inspect_3mf_structure(project)
    placed = result.instances[0].placed_objects[0]
    assert placed.object_id == 1
    assert placed.transform.values == pytest.approx(
        (0, 1, 0, -1, 0, 0, 0, 0, 1, 10, 22, 0)
    )


def test_component_cycles_are_rejected(tmp_path):
    project = tmp_path / "cycle.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"><components><component objectid="1"/>'
            '</components></object></resources><build><item objectid="1"/>'
            "</build></model>",
        )
    with pytest.raises(ValueError, match="Cyclic 3MF components"):
        inspect_3mf_structure(project)


def test_mixed_model_units_are_converted_to_root_unit(tmp_path):
    project = tmp_path / "mixed-units.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">'
            '<resources><object id="1"><components>'
            '<component objectid="2" p:path="/3D/part.model"/>'
            '</components></object></resources><build><item objectid="1"/>'
            "</build></model>",
        )
        archive.writestr(
            "3D/part.model",
            '<model unit="inch" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="2"/></resources></model>',
        )
    placed = inspect_3mf_structure(project).instances[0].placed_objects[0]
    assert placed.unit == Project3MFUnit.INCH
    assert placed.transform.values == pytest.approx(
        (25.4, 0, 0, 0, 25.4, 0, 0, 0, 25.4, 0, 0, 0)
    )


def test_non_finite_transforms_are_rejected(tmp_path):
    project = tmp_path / "non-finite.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources>'
            '<build><item objectid="1" transform="1 0 0 0 1 0 0 0 1 nan 0 0"/>'
            "</build></model>",
        )
    with pytest.raises(ValueError, match="finite number"):
        inspect_3mf_structure(project)


def test_component_placement_limit(tmp_path, monkeypatch):
    project = tmp_path / "many-components.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/><object id="2"><components>'
            '<component objectid="1"/></components></object></resources>'
            '<build><item objectid="2"/></build></model>',
        )
    monkeypatch.setattr("pysl1c3r.utils.project_3mf.MODEL_PLACEMENT_LIMIT", 1)
    with pytest.raises(ValueError, match="component placement limit"):
        inspect_3mf_structure(project)
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/></resources><build>'
            '<item objectid="1"/><item objectid="1"/></build></model>',
        )
    with pytest.raises(ValueError, match="component placement limit"):
        inspect_3mf_structure(project)


def test_component_queue_is_limited_before_expansion(tmp_path, monkeypatch):
    project = tmp_path / "wide-components.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1"/><object id="2"><components>'
            + '<component objectid="1"/>'
            * 100
            + '</components></object></resources><build><item objectid="2"/>'
            "</build></model>",
        )
    monkeypatch.setattr("pysl1c3r.utils.project_3mf.MODEL_PLACEMENT_LIMIT", 10)

    monkeypatch.setattr(
        "pysl1c3r.utils.project_3mf.compose_transforms",
        Mock(side_effect=AssertionError("Component transforms were expanded")),
    )
    with pytest.raises(ValueError, match="component placement limit"):
        inspect_3mf_structure(project)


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
    monkeypatch.setattr("pysl1c3r.utils.project_3mf.XML_SIZE_LIMIT", 1)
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
    monkeypatch.setattr("pysl1c3r.utils.project_3mf.XML_SIZE_LIMIT", 1)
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


def test_shared_model_is_counted_once_toward_structure_limits(
    tmp_path, monkeypatch
):
    project = tmp_path / "shared-model.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06">'
            '<resources><object id="1"><components>'
            '<component objectid="2" p:path="/3D/part.model"/>'
            '<component objectid="2" p:path="/3D/part.model"/>'
            '</components></object></resources><build><item objectid="1"/></build></model>',
        )
        archive.writestr(
            "3D/part.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="2"/></resources></model>',
        )
    monkeypatch.setattr(
        "pysl1c3r.utils.project_3mf.MODEL_STRUCTURE_ELEMENT_LIMIT", 11
    )
    with ZipFile(project) as archive:
        total = sum(info.file_size for info in archive.infolist())
    monkeypatch.setattr(
        "pysl1c3r.utils.project_3mf.MODEL_XML_TOTAL_SIZE_LIMIT", total
    )
    result = inspect_3mf_structure(project)
    assert len(result.instances[0].placed_objects) == 2
