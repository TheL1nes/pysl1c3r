import struct
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from pysl1c3r import OrcaSlicer
from pysl1c3r.core import NativeSlicerError
from pysl1c3r.engines.orca_slicer.slicer import project_plate
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.utils.project_3mf import inspect_3mf_structure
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
    ElementTree.register_namespace(
        "", "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    )
    with ZipFile(source) as archive, ZipFile(project, "w") as output:
        model_xml = ElementTree.fromstring(archive.read("3D/3dmodel.model"))
        build = model_xml.find(
            "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}build"
        )
        assert build is not None
        object_ids = [item.attrib["objectid"] for item in build]
        for index, item in enumerate(build):
            transform = item.attrib["transform"].split()
            transform[9:11] = [str(100 + index * 307.2), "100"]
            item.set("transform", " ".join(transform))
        for info in archive.infolist():
            data = archive.read(info)
            if info.filename == "3D/3dmodel.model":
                data = ElementTree.tostring(
                    model_xml, encoding="utf-8", xml_declaration=True
                )
            elif info.filename == "Metadata/model_settings.config":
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
def test_orca_uses_default_bed_for_project_without_saved_bed(
    tmp_path: Path, orca_project: tuple[Path, list[Path]]
) -> None:
    # given
    project, _ = orca_project
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        plate_id=2,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P"],
        options=PrintOptions(
            machine_start_gcode="",
            change_filament_gcode="",
            raft_first_layer_expansion=0,
        ),
    )

    # when
    result = OrcaSlicer().slice(project, settings=settings)
    object_code = result.output_path.read_text().split(
        "; start printing object", 1
    )[1]
    line = next(
        line for line in object_code.splitlines() if line.startswith("G1 X")
    )
    position = tuple(float(value[1:]) for value in line.split()[1:3])

    # then
    # Official Orca 2.5.3 emits this position for the same project and profiles.
    assert position == pytest.approx((202.3, 133.1), abs=0.01)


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
def test_orca_selects_plate_on_second_grid_row(
    tmp_path: Path, orca_project: tuple[Path, list[Path]]
) -> None:
    # given
    project, models = orca_project
    grid = tmp_path / "grid.3mf"
    with ZipFile(project) as source, ZipFile(grid, "w") as output:
        root = ElementTree.fromstring(source.read("3D/3dmodel.model"))
        build = root.find(
            "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}build"
        )
        assert build is not None
        settings_xml = ElementTree.fromstring(
            source.read("Metadata/model_settings.config")
        )
        for plate_id in (3, 4):
            item = deepcopy(build[0])
            transform = item.attrib["transform"].split()
            transform[9:11] = [str(100 + (plate_id - 3) * 307.2), "-207.2"]
            item.set("transform", " ".join(transform))
            build.append(item)
            plate = deepcopy(settings_xml.findall("plate")[0])
            identifier = plate.find("metadata[@key='plater_id']")
            assert identifier is not None
            identifier.set("value", str(plate_id))
            instance = plate.find("model_instance")
            assert instance is not None
            identifier = instance.find("metadata[@key='instance_id']")
            assert identifier is not None
            identifier.set("value", str(plate_id - 2))
            settings_xml.append(plate)
        for info in source.infolist():
            if info.filename == "3D/3dmodel.model":
                data = ElementTree.tostring(
                    root, encoding="utf-8", xml_declaration=True
                )
            elif info.filename == "Metadata/model_settings.config":
                data = ElementTree.tostring(
                    settings_xml, encoding="utf-8", xml_declaration=True
                )
            else:
                data = source.read(info)
            output.writestr(info, data)

    # when and then
    engine = OrcaSlicer()
    expected = engine.estimate(models[0]).material_g
    for plate_id in (3, 4):
        settings = OrcaSlicerBBLSliceSettings(plate_id=plate_id)
        assert engine.validate_configuration(grid, settings=settings).fits
        assert engine.estimate(
            grid, settings=settings
        ).material_g == pytest.approx(expected)


@pytest.mark.native_slicer
def test_orca_rejects_invalid_plate_references(
    orca_project: tuple[Path, list[Path]], monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    project_path, models = orca_project
    project = inspect_3mf_structure(project_path)
    assert project.plates is not None
    monkeypatch.setattr(
        "pysl1c3r.engines.orca_slicer.slicer.inspect_3mf_structure",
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
                wipe_tower_x=[15, 15],
                wipe_tower_y=[150, 150],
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


@pytest.mark.native_slicer
def test_orca_plate_estimate_matches_export(tmp_path: Path) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        plate_id=2,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=[
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
        ],
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate",
            enable_prime_tower=True,
            wipe_tower_x=[15],
            wipe_tower_y=[150],
            printable_area=[(0, 0), (370.85, 0), (370.85, 284), (0, 284)],
            machine_start_gcode="",
            change_filament_gcode="",
            raft_first_layer_expansion=0,
            internal_solid_filament_id=0,
            sparse_infill_filament_id=0,
            tree_support_wall_count=0,
            outer_wall_filament_id=0,
        ),
    )
    engine = OrcaSlicer(slicer_settings=OrcaSlicerBBLSlicerSettings(threads=1))

    # when
    estimate = engine.estimate(project, settings=settings)
    result = engine.slice(project, settings=settings)

    # then
    # This fixture differs by 1.20 s across the tested platforms.
    assert estimate.estimated_print_time == pytest.approx(5192.2, abs=3)
    assert result.estimate.estimated_print_time == estimate.estimated_print_time
    assert result.estimate.material_ml == estimate.material_ml
    assert result.settings.wipe_tower_x is not None
    assert result.settings.wipe_tower_x[1] == pytest.approx(126.503, abs=0.01)
    assert result.output_path.is_file()


@pytest.fixture
def bambu_plate_settings(tmp_path: Path) -> OrcaSlicerBBLSliceSettings:
    return OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        plate_id=2,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=[
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
            "Generic PLA @BBL P1P",
        ],
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate",
            printable_height=256,
            bed_exclude_area=[],
            enable_prime_tower=True,
            wipe_tower_x=[15, 15],
            wipe_tower_y=[150, 150],
            printable_area=[(0, 0), (256, 0), (256, 256), (0, 256)],
            raft_first_layer_expansion=0,
            internal_solid_filament_id=0,
            sparse_infill_filament_id=0,
            tree_support_wall_count=0,
            outer_wall_filament_id=0,
        ),
    )


@pytest.mark.native_slicer
def test_orca_preserves_selected_plate_object_position(
    tmp_path: Path, bambu_plate_settings: OrcaSlicerBBLSliceSettings
) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    shifted = tmp_path / "shifted.3mf"
    with ZipFile(project) as source, ZipFile(shifted, "w") as output:
        for info in source.infolist():
            data = source.read(info)
            if info.filename == "3D/3dmodel.model":
                root = ElementTree.fromstring(data)
                ns = {
                    "m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
                }
                item = root.find("m:build/m:item[@objectid='12']", ns)
                assert item is not None
                original_transform = item.attrib["transform"]
                transform = original_transform.split()
                transform[9] = str(float(transform[9]) + 10)
                assert data.count(original_transform.encode()) == 1
                data = data.replace(
                    original_transform.encode(), " ".join(transform).encode(), 1
                )
            output.writestr(info, data)

    # when
    engine = OrcaSlicer()
    positions = []
    for path in (project, shifted):
        result = engine.slice(path, settings=bambu_plate_settings)
        object_code = result.output_path.read_text().split(
            "; start printing object", 1
        )[1]
        line = next(
            line for line in object_code.splitlines() if line.startswith("G1 X")
        )
        positions.append(float(line.split()[1][1:]))

    # then
    assert positions[1] - positions[0] == pytest.approx(10, abs=0.01)


@pytest.mark.native_slicer
def test_orca_uses_selected_plate_wipe_tower_position(
    bambu_plate_settings: OrcaSlicerBBLSliceSettings,
) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    assert bambu_plate_settings.options is not None
    engine = OrcaSlicer()
    positions = []

    # when
    for x in (25, 80):
        bambu_plate_settings.options.wipe_tower_x = [15, x]
        bambu_plate_settings.options.wipe_tower_y = [150, 150]
        result = engine.slice(project, settings=bambu_plate_settings)
        tower_code = result.output_path.read_text().split(
            "; WIPE_TOWER_START", 1
        )[1]
        line = next(
            line for line in tower_code.splitlines() if line.startswith("G1 X")
        )
        positions.append(float(line.split()[1][1:]))

    # then
    assert positions[1] - positions[0] == pytest.approx(55, abs=0.01)


@pytest.mark.native_slicer
def test_orca_rejects_tower_outside_the_bed(
    bambu_plate_settings: OrcaSlicerBBLSliceSettings,
) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    assert bambu_plate_settings.options is not None
    bambu_plate_settings.options.wipe_tower_x = [15, 300]
    bambu_plate_settings.options.wipe_tower_y = [150, 300]

    # when and then
    with pytest.raises(NativeSlicerError, match="tower is partially outside"):
        OrcaSlicer().estimate(project, settings=bambu_plate_settings)


@pytest.mark.native_slicer
def test_orca_centers_project_when_bed_is_enlarged(
    bambu_plate_settings: OrcaSlicerBBLSliceSettings,
) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    assert bambu_plate_settings.options is not None
    engine = OrcaSlicer()
    positions = []
    towers = []

    # when
    for size in (256, 300):
        bambu_plate_settings.options.printable_area = [
            (0, 0),
            (size, 0),
            (size, size),
            (0, size),
        ]
        result = engine.slice(project, settings=bambu_plate_settings)
        gcode = result.output_path.read_text()
        object_code = gcode.split("; start printing object", 1)[1]
        line = next(
            line for line in object_code.splitlines() if line.startswith("G1 X")
        )
        positions.append(float(line.split()[1][1:]))
        tower_code = gcode.split("; WIPE_TOWER_START", 1)[1]
        line = next(
            line for line in tower_code.splitlines() if line.startswith("G1 X")
        )
        towers.append(float(line.split()[1][1:]))

    # then
    assert positions[1] - positions[0] == pytest.approx(22, abs=0.01)
    assert towers[1] - towers[0] == pytest.approx(22, abs=0.01)


@pytest.mark.native_slicer
def test_orca_moves_model_and_tower_together_on_smaller_bed(
    bambu_plate_settings: OrcaSlicerBBLSliceSettings,
) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    assert bambu_plate_settings.options is not None
    engine = OrcaSlicer()
    positions = []
    towers = []

    # when
    for size in (256, 220):
        bambu_plate_settings.options.printable_area = [
            (0, 0),
            (size, 0),
            (size, size),
            (0, size),
        ]
        result = engine.slice(project, settings=bambu_plate_settings)
        object_code = result.output_path.read_text().split(
            "; start printing object", 1
        )[1]
        line = next(
            line for line in object_code.splitlines() if line.startswith("G1 X")
        )
        positions.append(tuple(float(value[1:]) for value in line.split()[1:3]))
        assert result.settings.wipe_tower_x is not None
        assert result.settings.wipe_tower_y is not None
        towers.append(
            (result.settings.wipe_tower_x[1], result.settings.wipe_tower_y[1])
        )

    # then
    for axis in (0, 1):
        shift = positions[1][axis] - positions[0][axis]
        assert abs(shift) > 1
        assert shift == pytest.approx(
            towers[1][axis] - towers[0][axis], abs=0.01
        )


@pytest.mark.native_slicer
@pytest.mark.parametrize("size", [220, 256])
def test_orca_positions_project_on_centered_bed(
    size: int, bambu_plate_settings: OrcaSlicerBBLSliceSettings
) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    assert bambu_plate_settings.options is not None
    options = bambu_plate_settings.options
    engine = OrcaSlicer()
    positions = []

    # when
    for origin in (0, -size / 2):
        options.printable_area = [
            (origin, origin),
            (origin + size, origin),
            (origin + size, origin + size),
            (origin, origin + size),
        ]
        options.wipe_tower_x = [15 + origin, 15 + origin]
        options.wipe_tower_y = [150 + origin, 150 + origin]
        result = engine.slice(project, settings=bambu_plate_settings)
        object_code = result.output_path.read_text().split(
            "; start printing object", 1
        )[1]
        line = next(
            line for line in object_code.splitlines() if line.startswith("G1 X")
        )
        positions.append(tuple(float(value[1:]) for value in line.split()[1:3]))

    # then
    for axis in (0, 1):
        assert positions[1][axis] - positions[0][axis] == pytest.approx(
            -size / 2, abs=0.01
        )
        assert -size / 2 <= positions[1][axis] <= size / 2


@pytest.mark.native_slicer
def test_orca_rejects_plate_overlapping_excluded_edge(
    bambu_plate_settings: OrcaSlicerBBLSliceSettings,
) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    assert bambu_plate_settings.options is not None
    bambu_plate_settings.options.bed_exclude_area = [
        (200, 0),
        (256, 0),
        (256, 256),
        (200, 256),
    ]

    # when
    engine = OrcaSlicer()

    # then
    with pytest.raises(NativeSlicerError, match="too close to exclusion area"):
        engine.slice(project, settings=bambu_plate_settings)


@pytest.mark.native_slicer
def test_orca_centers_smaller_bed_on_shared_extruder_area(
    bambu_plate_settings: OrcaSlicerBBLSliceSettings,
) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    assert bambu_plate_settings.options is not None
    options = bambu_plate_settings.options
    options.printable_area = [(0, 0), (220, 0), (220, 220), (0, 220)]
    options.extruder_printable_height = [220]
    engine = OrcaSlicer()
    positions = []

    # when
    for left in (0, 20):
        options.extruder_printable_area = [
            [(left, 0), (220, 0), (220, 220), (left, 220)]
        ]
        result = engine.slice(project, settings=bambu_plate_settings)
        assert result.settings.wipe_tower_x is not None
        positions.append(result.settings.wipe_tower_x[1])

    # then
    assert positions[1] - positions[0] == pytest.approx(10, abs=0.01)


@pytest.mark.native_slicer
def test_orca_centers_on_shared_extruder_area_at_zero(
    bambu_plate_settings: OrcaSlicerBBLSliceSettings,
) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    assert bambu_plate_settings.options is not None
    options = bambu_plate_settings.options
    options.printable_area = [
        (-100, -100),
        (120, -100),
        (120, 120),
        (-100, 120),
    ]
    options.extruder_printable_height = [220]
    options.wipe_tower_x = [-85, -85]
    options.wipe_tower_y = [50, 50]
    engine = OrcaSlicer()
    positions = []

    # when
    for right in (60, 40):
        options.extruder_printable_area = [
            [(-40, -100), (right, -100), (right, 120), (-40, 120)]
        ]
        result = engine.slice(project, settings=bambu_plate_settings)
        assert result.settings.wipe_tower_x is not None
        positions.append(result.settings.wipe_tower_x[1])

    # then
    assert positions[1] - positions[0] == pytest.approx(-10, abs=0.01)


@pytest.mark.native_slicer
@pytest.mark.parametrize("release_memory", [True, False])
def test_orca_real_plate_with_filament_profiles_and_following_job(
    tmp_path: Path,
    release_memory: bool,
) -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    profiles = Path(__file__).parents[2] / "test_data/profiles/orca-issue-14"
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (10, 10, 5))
    )
    code = """
import json
import sys
from pathlib import Path
from pysl1c3r import OrcaSlicer
from pysl1c3r.core import NativeSlicerError, PrintTechnology
from pysl1c3r.engines.orca_slicer import orca
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaMaterialAssignment, OrcaSlicerBBLSlicerSettings, OrcaSlicerBBLSliceSettings,
    OrcaSlicerPrusaSlicerSettings, OrcaSlicerPrusaSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions

project, model, directory, profiles = map(Path, sys.argv[1:5])
release_memory = sys.argv[5] == "true"
settings = OrcaSlicerBBLSliceSettings(
    outputdir=directory, plate_id=2, printer="Bambu Lab P1P 0.4 nozzle",
    process="0.20mm Standard @BBL P1P", filaments=["Generic PLA @BBL P1P"] * 4,
    options=PrintOptions(
        curr_bed_type="Textured PEI Plate", enable_prime_tower=True,
        wipe_tower_x=[15], wipe_tower_y=[150], machine_start_gcode="",
        change_filament_gcode="", raft_first_layer_expansion=0,
        internal_solid_filament_id=0, sparse_infill_filament_id=0,
        tree_support_wall_count=0, outer_wall_filament_id=0,
    ),
)
engine = OrcaSlicer(slicer_settings=OrcaSlicerBBLSlicerSettings(
    release_memory=release_memory,
))
estimate = engine.estimate(project, settings=settings)
assert abs(estimate.material_g - 8.7623) < 0.09
original_profiles = [str(profiles / name) for name in (
    "printer.json", "process.json", "filament.json", "filament.json",
)]
original_options = json.dumps({
    "support_filament": 2, "support_interface_filament": 2,
    "wipe_tower_x": [190], "wipe_tower_y": [150],
})
original = orca.run(
    [str(model)], original_options, original_profiles, "{}", PrintTechnology.FDM,
    "", "", 2, release_memory, 2, [], 0, [], [], [],
)
assert original.estimate.material_g > 0
settings.material_assignments = [OrcaMaterialAssignment(object_index=0, filament_slot=5)]
try:
    engine.estimate(project, settings=settings)
except NativeSlicerError as error:
    assert "material assignment" in str(error)
else:
    raise AssertionError("Expected invalid filament slot to fail")
settings.material_assignments = None
result = engine.slice(project, settings=settings)
assert abs(result.estimate.material_g - estimate.material_g) < 0.09
assert result.settings.filament_notes == [""] * 4
settings = OrcaSlicerPrusaSliceSettings(
    printer="Prusa CORE One 0.4 nozzle", process="0.20mm SPEED @CORE One 0.4",
    filaments=["Prusament PLA @CORE One"] * 2,
    options=PrintOptions(support_filament=2, support_interface_filament=2,
                         wipe_tower_x=[190], wipe_tower_y=[150]),
)
engine = OrcaSlicer(slicer_settings=OrcaSlicerPrusaSlicerSettings(
    threads=2, release_memory=release_memory,
))
assert engine.estimate(model, settings=settings).material_g > 0
"""

    # when
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            code,
            str(project),
            str(model),
            str(tmp_path),
            str(profiles),
            str(release_memory).lower(),
        ],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )

    # then
    assert result.returncode == 0, result.stderr
