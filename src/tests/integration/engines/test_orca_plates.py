import struct
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from slicer_engine import OrcaSlicer
from slicer_engine.core import NativeSlicerError
from slicer_engine.engines.orca_slicer.slicer import project_plate
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.input import PrintOptions
from slicer_engine.utils.project_3mf import inspect_3mf_structure
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.fixture
def orca_project(tmp_path: Path) -> tuple[Path, list[Path]]:
    # given
    models = []
    for size in (5, 8):
        model = tmp_path / f"{size}.stl"
        model.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((0, 0, 0), (size, size, 5))
        )
        models.append(model)
    engine = OrcaSlicer()
    source = engine.export_project(
        *models, output_file_path=tmp_path / "source.3mf"
    )
    project = tmp_path / "plates.3mf"
    with ZipFile(source) as archive, ZipFile(project, "w") as output:
        model_xml = ElementTree.fromstring(archive.read("3D/3dmodel.model"))
        build = model_xml.find(
            "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}build"
        )
        assert build is not None
        object_ids = [item.attrib["objectid"] for item in build]
        for info in archive.infolist():
            data = archive.read(info)
            if info.filename == "Metadata/model_settings.config":
                settings_xml = ElementTree.fromstring(data)
                for plate_id, object_id in enumerate(object_ids, start=1):
                    plate = ElementTree.SubElement(settings_xml, "plate")
                    ElementTree.SubElement(
                        plate, "metadata", key="plater_id", value=str(plate_id)
                    )
                    instance = ElementTree.SubElement(plate, "model_instance")
                    for key, value in (
                        ("object_id", object_id),
                        ("instance_id", "0"),
                        ("identify_id", str(plate_id)),
                    ):
                        ElementTree.SubElement(
                            instance, "metadata", key=key, value=value
                        )
                data = ElementTree.tostring(
                    settings_xml, encoding="utf-8", xml_declaration=True
                )
            output.writestr(info, data)
    return project, models


@pytest.mark.native_slicer
def test_orca_selects_plate_and_reports_materials(
    tmp_path: Path, orca_project: tuple[Path, list[Path]]
) -> None:
    # given
    project, models = orca_project
    original = project.read_bytes()
    engine = OrcaSlicer()

    # when
    for plate_id, model in enumerate(models, start=1):
        settings = OrcaSlicerBBLSliceSettings(
            plate_id=plate_id, outputdir=tmp_path
        )
        estimate = engine.estimate(project, settings=settings)
        result = engine.slice(project, settings=settings)
        expected = engine.estimate(model)
        validation = engine.validate_configuration(project, settings=settings)

        # then
        assert estimate.plate is not None
        assert estimate.plate.plate_id == plate_id
        assert len(estimate.plate.instances) == 1
        assert estimate.material_g == pytest.approx(expected.material_g)
        assert result.estimate.material_g == pytest.approx(estimate.material_g)
        assert validation.fits
        assert sum(
            item.material_g for item in estimate.filaments
        ) == pytest.approx(estimate.material_g)
        assert all(item.purge_material_g is None for item in estimate.filaments)
    assert project.read_bytes() == original
    with pytest.raises(ValueError, match="Plate 3 not found"):
        engine.estimate(
            project, settings=OrcaSlicerBBLSliceSettings(plate_id=3)
        )


@pytest.mark.native_slicer
def test_orca_selects_instances_on_different_plates(
    tmp_path: Path, orca_project: tuple[Path, list[Path]]
) -> None:
    # given
    project, models = orca_project
    engine = OrcaSlicer()
    copies = tmp_path / "copies.3mf"
    ElementTree.register_namespace(
        "", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    )
    with ZipFile(project) as archive, ZipFile(copies, "w") as output:
        root = ElementTree.fromstring(archive.read("3D/3dmodel.model"))
        build = root.find(
            "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}build"
        )
        assert build is not None
        object_id = build[0].attrib["objectid"]
        build[1].set("objectid", object_id)
        settings_xml = ElementTree.fromstring(
            archive.read("Metadata/model_settings.config")
        )
        second = settings_xml.findall("plate")[1].find("model_instance")
        assert second is not None
        for metadata in second.findall("metadata"):
            if metadata.get("key") == "object_id":
                metadata.set("value", object_id)
            elif metadata.get("key") == "instance_id":
                metadata.set("value", "1")
        changes = {
            "3D/3dmodel.model": ElementTree.tostring(
                root, encoding="utf-8", xml_declaration=True
            ),
            "Metadata/model_settings.config": ElementTree.tostring(
                settings_xml, encoding="utf-8", xml_declaration=True
            ),
        }
        for info in archive.infolist():
            output.writestr(
                info, changes.get(info.filename, archive.read(info))
            )

    # when and then
    for plate_id in (1, 2):
        estimate = engine.estimate(
            copies, settings=OrcaSlicerBBLSliceSettings(plate_id=plate_id)
        )
        assert estimate.material_g == pytest.approx(
            engine.estimate(models[0]).material_g
        )


@pytest.mark.native_slicer
def test_orca_rejects_invalid_plate_references(
    orca_project: tuple[Path, list[Path]], monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    project_path, models = orca_project
    project = inspect_3mf_structure(project_path)
    assert project.plates is not None
    monkeypatch.setattr(
        "slicer_engine.engines.orca_slicer.slicer.inspect_3mf_structure",
        lambda path: project,
    )

    # when and then
    with pytest.raises(ValueError, match="one 3MF"):
        project_plate((models[0],), 1)
    project.plates[1].plate_id = 3
    with pytest.raises(ValueError, match="consecutive"):
        project_plate((project_path,), 1)
    project.plates[1].plate_id = 2
    original = project.plates[0].instances
    project.plates[0].instances = []
    with pytest.raises(ValueError, match="empty or ambiguous"):
        project_plate((project_path,), 1)
    project.plates[0].instances = original
    project.plates[1].instances = original
    with pytest.raises(ValueError, match="multiple plates"):
        project_plate((project_path,), 1)


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("plate_id", "object_id", "material_g"),
    [(1, 10, 7.714), (2, 12, 8.932)],
)
def test_orca_selects_real_bambu_plate(
    plate_id: int, object_id: int, material_g: float, tmp_path: Path
) -> None:
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )

    with pytest.raises(NativeSlicerError, match="raft_first_layer_expansion"):
        OrcaSlicer().slice(
            project,
            settings=OrcaSlicerBBLSliceSettings(
                plate_id=plate_id, outputdir=tmp_path
            ),
        )
    assert not list(tmp_path.glob("*.gcode"))

    estimate = OrcaSlicer().estimate(
        project,
        settings=OrcaSlicerBBLSliceSettings(
            plate_id=plate_id,
            options=PrintOptions(
                machine_start_gcode="",
                change_filament_gcode="",
                raft_first_layer_expansion=0,
                internal_solid_filament_id=0,
                sparse_infill_filament_id=0,
                tree_support_wall_count=0,
                outer_wall_filament_id=0,
            ),
        ),
    )

    assert estimate.plate is not None
    assert estimate.plate.plate_id == plate_id
    assert [item.object_id for item in estimate.plate.instances] == [object_id]
    assert estimate.material_g == pytest.approx(material_g, rel=0.01)
    assert sum(item.material_g for item in estimate.filaments) == pytest.approx(
        estimate.material_g
    )
