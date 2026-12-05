import tracemalloc
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFPlateReferenceStatus,
    Project3MFSource,
    Project3MFUnit,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []


FIXTURES = Path(__file__).parents[3] / "test_data" / "models" / "three_mf"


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
    monkeypatch.setattr("slicer_engine.utils.project_3mf.xml.XML_SIZE_LIMIT", 1)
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
    monkeypatch.setattr("slicer_engine.utils.project_3mf.xml.XML_SIZE_LIMIT", 1)
    tracemalloc.start()
    try:
        result = inspect_3mf_structure(project)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert result.objects[0].object_id == 1
    assert peak < 8 * 1024 * 1024
