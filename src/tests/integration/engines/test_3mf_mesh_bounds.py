import copy
import re
import struct
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest
from pydantic import ValidationError

from pysl1c3r import OrcaSlicer, PrusaSlicer
from pysl1c3r.core import (
    InvalidSlicerSettingsError,
    PreviewInstanceNotFoundError,
    PreviewObjectNotFoundError,
)
from pysl1c3r.engines.orca_slicer.model_info import (
    OrcaPlateEmptyError,
    OrcaPlateNotFoundError,
    OrcaPlateReferenceError,
)
from pysl1c3r.schemas.engines.model_preview import ModelPreviewSettings
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.orca_slicer.material_assignment import (
    OrcaMaterialAssignment,
)
from pysl1c3r.schemas.engines.orca_slicer.options import TransformOptions
from pysl1c3r.schemas.engines.orca_slicer.plate_result import (
    OrcaPlateEstimate,
    OrcaPlateSliceResult,
)
from pysl1c3r.utils.project_3mf import inspect_3mf_structure
from pysl1c3r.utils.project_3mf_geometry import (
    iter_3mf_mesh_bounds,
    iter_3mf_prusa_part_bounds,
)
from pysl1c3r.utils.project_3mf_triangles import (
    iter_3mf_triangle_properties,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []

FIXTURES = Path(__file__).parents[2] / "test_data" / "models" / "three_mf"
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MODEL_PATH = "3D/3dmodel.model"
SETTINGS_PATH = "Metadata/model_settings.config"


def replace_archive_entries(
    source: Path, target: Path, changes: dict[str, bytes]
):
    with ZipFile(source) as archive, ZipFile(target, "w") as output:
        for info in archive.infolist():
            output.writestr(
                info, changes.get(info.filename, archive.read(info))
            )


def create_orca_plate_project(tmp_path: Path, files: list[Path]) -> Path:
    source = OrcaSlicer().export_project(
        *files, output_file_path=tmp_path / "source.3mf"
    )
    destination = tmp_path / "plates.3mf"
    with ZipFile(source) as archive, ZipFile(destination, "w") as output:
        model = ElementTree.fromstring(archive.read(MODEL_PATH))
        build = model.find(f"{{{CORE}}}build")
        assert build is not None
        object_ids = [item.attrib["objectid"] for item in build]
        assert len(object_ids) == 2
        plate_width_mm = 256
        plate_spacing = 1.2
        second_plate_x = plate_width_mm * plate_spacing
        for info in archive.infolist():
            data = archive.read(info)
            if info.filename == MODEL_PATH:
                old = f'objectid="{object_ids[1]}" transform="1 0 0 0 1 0 0 0 1 0 0 0"'.encode()
                new = f'objectid="{object_ids[1]}" transform="1 0 0 0 1 0 0 0 1 {second_plate_x} 0 0"'.encode()
                assert old in data
                data = data.replace(old, new, 1)
            elif info.filename == SETTINGS_PATH:
                settings = ElementTree.fromstring(data)
                for plate_id, object_id in enumerate(object_ids, start=1):
                    plate = ElementTree.SubElement(settings, "plate")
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
                    settings, encoding="utf-8", xml_declaration=True
                )
            output.writestr(info, data)
    return destination


@pytest.fixture
def orca_plate_project(tmp_path: Path) -> Path:
    files = []
    for name, size in (("small", 5), ("large", 8)):
        file = tmp_path / f"{name}.stl"
        file.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((0, 0, 0), (size, size, 5))
        )
        files.append(file)
    return create_orca_plate_project(tmp_path, files)


@pytest.mark.native_slicer
def test_prusa_preserves_bambu_paint_on_roundtrip(tmp_path: Path):
    fixture = FIXTURES / "prusa-fdm-roundtrip.3mf"
    source = tmp_path / "painted.3mf"
    with ZipFile(fixture) as archive:
        model = archive.read(MODEL_PATH)
    assert b"<triangle " in model
    replace_archive_entries(
        fixture,
        source,
        {
            MODEL_PATH: model.replace(
                b"<triangle ", b'<triangle paint_color="4" ', 1
            )
        },
    )
    before = inspect_3mf_structure(source)
    painted = next(iter_3mf_triangle_properties(before, MODEL_PATH))
    assert painted.bambu_paint_color == "4"
    original = source.read_bytes()
    output = PrusaSlicer().export_project(
        source, output_file_path=tmp_path / "export.3mf"
    )
    after = inspect_3mf_structure(output)
    converted = next(iter_3mf_triangle_properties(after, MODEL_PATH))
    assert converted.prusa_mmu_segmentation == painted.bambu_paint_color
    assert source.read_bytes() == original


@pytest.mark.native_slicer
def test_real_multiplate_mesh_bounds_match_native_orca():
    path = FIXTURES / "kuwait-multiplate.3mf"
    project = inspect_3mf_structure(path)
    assert project.plates is not None
    assert [plate.plate_id for plate in project.plates] == [1, 2]
    paths = {
        placed.model_path
        for instance in project.instances
        for placed in instance.placed_objects
    }
    bounds = [
        item
        for model_path in paths
        for item in iter_3mf_mesh_bounds(project, model_path)
    ]
    engine = OrcaSlicer()
    for plate in project.plates:
        indices = {item.build_item_index for item in plate.instances}
        assert None not in indices
        meshes = [
            item.bounds
            for item in bounds
            if item.instance_index in indices and item.bounds is not None
        ]
        assert meshes
        minimum = tuple(
            min(item.min_mm[axis] for item in meshes) for axis in range(3)
        )
        maximum = tuple(
            max(item.max_mm[axis] for item in meshes) for axis in range(3)
        )
        native = engine.info_plate(path, plate_id=plate.plate_id)
        assert minimum == pytest.approx(
            (native.min_x, native.min_y, native.min_z), abs=0.001
        )
        assert maximum == pytest.approx(
            (native.max_x, native.max_y, native.max_z), abs=0.001
        )


@pytest.mark.native_slicer
def test_bambu_printable_mesh_bounds_match_native_orca():
    path = FIXTURES / "bambu-auto-pa-line-dual.3mf"
    project = inspect_3mf_structure(path)
    bounds = [
        item.bounds
        for item in iter_3mf_mesh_bounds(project, "3D/Objects/object_1.model")
        if item.object_id == 1 and item.bounds is not None
    ]
    assert len(bounds) == 8
    minimum = tuple(
        min(item.min_mm[axis] for item in bounds) for axis in range(3)
    )
    maximum = tuple(
        max(item.max_mm[axis] for item in bounds) for axis in range(3)
    )
    native = OrcaSlicer().info(path)[0]
    assert minimum == pytest.approx(
        (native.min_x, native.min_y, native.min_z), abs=0.001
    )
    assert maximum == pytest.approx(
        (native.max_x, native.max_y, native.max_z), abs=0.001
    )


def test_prusa_raw_mesh_bounds_preserve_each_instance():
    path = FIXTURES / "prusa-fdm-roundtrip.3mf"
    project = inspect_3mf_structure(path)
    first, second = list(iter_3mf_mesh_bounds(project, project.root_model_path))
    assert (first.object_id, first.instance_index) == (1, 0)
    assert first.bounds is not None
    assert first.bounds.size_mm == pytest.approx((54.8635941, 61.5942764, 36.0))
    assert (second.object_id, second.instance_index) == (2, 1)
    assert second.bounds is not None
    assert second.bounds.size_mm == pytest.approx(
        (109.6041489, 69.38159659, 36.0)
    )


@pytest.mark.native_slicer
def test_prusa_model_part_bounds_match_native_mesh():
    path = FIXTURES / "prusa-fdm-roundtrip.3mf"
    project = inspect_3mf_structure(path)
    parts = list(iter_3mf_prusa_part_bounds(project, project.root_model_path))
    bounds = [
        part.bounds
        for part in parts
        if part.part.kind == "ModelPart" and part.bounds is not None
    ]
    assert len(bounds) == 3
    assert {part.part.kind for part in parts} == {
        "ModelPart",
        "NegativeVolume",
        "ParameterModifier",
    }
    native = PrusaSlicer().info(path)[0]
    assert tuple(
        min(item.min_mm[axis] for item in bounds) for axis in range(3)
    ) == pytest.approx((native.min_x, native.min_y, native.min_z), abs=0.001)
    assert tuple(
        max(item.max_mm[axis] for item in bounds) for axis in range(3)
    ) == pytest.approx((native.max_x, native.max_y, native.max_z), abs=0.001)


@pytest.mark.native_slicer
def test_orca_build_volume_checks_selected_plate(orca_plate_project: Path):
    original = orca_plate_project.read_bytes()
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=1,
        options=PrintOptions(
            printable_area=[(0, 0), (7, 0), (7, 7), (0, 7)],
            printable_height=20,
            bed_exclude_area=[],
        ),
    )
    engine = OrcaSlicer()
    assert engine.validate_build_volume(
        orca_plate_project, settings=settings
    ).fits
    engine.slicer_settings.plate_id = 1
    settings.plate_id = None
    assert engine.validate_build_volume(
        orca_plate_project, settings=settings
    ).fits
    settings.plate_id = 2
    assert not engine.validate_build_volume(
        orca_plate_project, settings=settings
    ).fits
    settings.transform_options = TransformOptions(scale=0.5)
    assert engine.validate_build_volume(
        orca_plate_project, settings=settings
    ).fits
    settings.plate_id = 3
    with pytest.raises(OrcaPlateNotFoundError):
        engine.validate_build_volume(orca_plate_project, settings=settings)
    assert orca_plate_project.read_bytes() == original


@pytest.mark.native_slicer
def test_orca_plate_info_selects_only_requested_objects(
    orca_plate_project: Path,
):
    engine = OrcaSlicer()
    original = orca_plate_project.read_bytes()
    first = engine.info_plate(orca_plate_project, plate_id=1)
    second = engine.info_plate(orca_plate_project, plate_id=2)
    assert (
        first.plate_id,
        first.volume,
        first.number_of_parts,
    ) == pytest.approx((1, 125, 1))
    assert (
        second.plate_id,
        second.volume,
        second.number_of_parts,
    ) == pytest.approx((2, 320, 1))
    assert engine.info(orca_plate_project)[0].volume == pytest.approx(445)
    assert orca_plate_project.read_bytes() == original
    with pytest.raises(OrcaPlateNotFoundError):
        engine.info_plate(orca_plate_project, plate_id=3)


@pytest.mark.native_slicer
def test_orca_model_preview_selects_requested_plate(orca_plate_project: Path):
    engine = OrcaSlicer()
    original = orca_plate_project.read_bytes()
    for plate_id, name in ((1, "small"), (2, "large")):
        result = engine.preview_model(
            orca_plate_project, settings=ModelPreviewSettings(plate_id=plate_id)
        )
        expected = engine.preview_model(
            orca_plate_project.parent / f"{name}.stl"
        )
        assert result.plate_id == plate_id
        assert result.data == expected.data
    with pytest.raises(OrcaPlateNotFoundError):
        engine.preview_model(
            orca_plate_project, settings=ModelPreviewSettings(plate_id=3)
        )
    with pytest.raises(ValidationError):
        ModelPreviewSettings(plate_id=0)
    with pytest.raises(ValueError, match="3MF"):
        engine.preview_model(
            orca_plate_project.parent / "small.stl",
            settings=ModelPreviewSettings(plate_id=1),
        )
    assert orca_plate_project.read_bytes() == original


@pytest.mark.native_slicer
def test_orca_preview_selects_native_objects_and_instances(
    orca_plate_project: Path,
):
    engine = OrcaSlicer()
    objects = engine.list_preview_objects(orca_plate_project)
    assert len(objects) == 2
    for obj in objects:
        assert obj.instance_count == 1
        assert [(part.part_index, part.role) for part in obj.parts] == [
            (0, "model")
        ]
        expected = engine.preview_model(orca_plate_project.parent / obj.name)
        selected = engine.preview_model(
            orca_plate_project,
            settings=ModelPreviewSettings(
                object_index=obj.object_index, instance_index=0
            ),
        )
        assert (selected.object_index, selected.instance_index) == (
            obj.object_index,
            0,
        )
        assert selected.data == expected.data
    for plate_id in (1, 2):
        selected = engine.list_preview_objects(
            orca_plate_project, plate_id=plate_id
        )
        assert len(selected) == 1
        assert selected[0].object_index == 0
    with pytest.raises(ValidationError, match="Instance selection"):
        ModelPreviewSettings(instance_index=0)
    with pytest.raises(
        PreviewObjectNotFoundError, match="Preview object not found"
    ):
        engine.preview_model(
            orca_plate_project, settings=ModelPreviewSettings(object_index=99)
        )
    with pytest.raises(
        PreviewInstanceNotFoundError, match="Preview instance not found"
    ):
        engine.preview_model(
            orca_plate_project,
            settings=ModelPreviewSettings(object_index=0, instance_index=99),
        )


@pytest.mark.native_slicer
def test_orca_preview_selects_one_of_multiple_instances(tmp_path: Path):
    file = tmp_path / "box.stl"
    file.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 5))
    )
    engine = OrcaSlicer()
    source = engine.export_project(
        file, output_file_path=tmp_path / "source.3mf"
    )
    project = tmp_path / "instances.3mf"
    with ZipFile(source) as archive:
        model = ElementTree.fromstring(archive.read(MODEL_PATH))
    build = model.find(f"{{{CORE}}}build")
    assert build is not None
    duplicate = copy.deepcopy(build[0])
    duplicate.set("transform", "1 0 0 0 1 0 0 0 1 30 0 0")
    build.append(duplicate)
    ElementTree.register_namespace("", CORE)
    replace_archive_entries(
        source, project, {MODEL_PATH: ElementTree.tostring(model)}
    )
    objects = engine.list_preview_objects(project)
    assert len(objects) == 1 and objects[0].instance_count == 2
    individual = engine.preview_model(
        project, settings=ModelPreviewSettings(object_index=0, instance_index=1)
    )
    assert individual.data == engine.preview_model(file).data
    assert individual.data != engine.preview_model(project).data


@pytest.mark.native_slicer
@pytest.mark.parametrize("part_index", [None, 0])
def test_orca_material_assignment(
    orca_plate_project: Path, tmp_path: Path, part_index: int | None
):
    engine = OrcaSlicer()
    original = orca_plate_project.read_bytes()
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        plate_id=1,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P", "Generic PETG @BBL P1P"],
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate",
            nozzle_temperature=[230, 230],
            nozzle_temperature_range_low=[190, 190],
            nozzle_temperature_range_high=[260, 260],
        ),
        material_assignments=[
            OrcaMaterialAssignment(
                object_index=0, part_index=part_index, filament_slot=2
            )
        ],
    )
    assert engine.validate_model_configuration(
        orca_plate_project, settings=settings
    ).valid
    estimate = engine.estimate(orca_plate_project, settings=settings)
    result = engine.slice(orca_plate_project, settings=settings)
    assert [item.extruder for item in estimate.filaments] == [1]
    assert [item.extruder for item in result.estimate.filaments] == [1]
    assert result.estimate.material_g == pytest.approx(estimate.material_g)
    assert orca_plate_project.read_bytes() == original


def test_orca_material_assignment_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        OrcaMaterialAssignment.model_validate(
            {"object_index": 0, "filament_slot": 1, "part": 0}
        )


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "assignments",
    [
        [OrcaMaterialAssignment(object_index=1, filament_slot=1)],
        [OrcaMaterialAssignment(object_index=0, part_index=1, filament_slot=1)],
        [OrcaMaterialAssignment(object_index=0, filament_slot=3)],
        [
            OrcaMaterialAssignment(object_index=0, filament_slot=1),
            OrcaMaterialAssignment(object_index=0, filament_slot=2),
        ],
    ],
)
def test_orca_rejects_invalid_material_assignments(
    orca_plate_project: Path, assignments: list[OrcaMaterialAssignment]
):
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=1,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P", "Generic PETG @BBL P1P"],
        options=PrintOptions(curr_bed_type="Textured PEI Plate"),
        material_assignments=assignments,
    )
    report = OrcaSlicer().validate_model_configuration(
        orca_plate_project, settings=settings
    )
    assert not report.valid
    assert any("assignment" in error.message.lower() for error in report.errors)
    with pytest.raises(InvalidSlicerSettingsError, match="assignment"):
        OrcaSlicer().estimate(orca_plate_project, settings=settings)


@pytest.mark.native_slicer
@pytest.mark.parametrize("plate_id", [1, 2])
def test_orca_rejects_project_paint_for_unavailable_filaments(plate_id: int):
    project = FIXTURES / "kuwait-multiplate.3mf"
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=plate_id,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P", "Generic PLA @BBL P1P"],
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate",
            enable_prime_tower=False,
            filament_colour=["#FFFFFF"] * 4,
            flush_volumes_matrix=[
                0,
                100,
                100,
                100,
                100,
                0,
                100,
                100,
                100,
                100,
                0,
                100,
                100,
                100,
                100,
                0,
            ],
        ),
    )
    engine = OrcaSlicer()
    report = engine.validate_model_configuration(project, settings=settings)
    assert not report.valid
    assert any(
        "unavailable filament slot" in error.message for error in report.errors
    )
    with pytest.raises(
        InvalidSlicerSettingsError, match="unavailable filament slot"
    ):
        engine.estimate(project, settings=settings)


@pytest.mark.native_slicer
def test_orca_project_filament_can_be_overridden(
    orca_plate_project: Path, tmp_path: Path
):
    with ZipFile(orca_plate_project) as archive:
        settings_xml = ElementTree.fromstring(archive.read(SETTINGS_PATH))
    plate = settings_xml.findall("plate")[1]
    reference = plate.find("model_instance/metadata[@key='object_id']")
    assert reference is not None
    obj = settings_xml.find(f"object[@id='{reference.get('value')}']")
    assert obj is not None
    extruder = obj.find("metadata[@key='extruder']")
    assert extruder is not None
    extruder.set("value", "3")
    project = tmp_path / "unavailable.3mf"
    replace_archive_entries(
        orca_plate_project,
        project,
        {SETTINGS_PATH: ElementTree.tostring(settings_xml)},
    )
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=2,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P", "Generic PLA @BBL P1P"],
        options=PrintOptions(curr_bed_type="Textured PEI Plate"),
    )
    engine = OrcaSlicer()
    assert not engine.validate_model_configuration(
        project, settings=settings
    ).valid
    settings.material_assignments = [
        OrcaMaterialAssignment(object_index=0, filament_slot=1)
    ]
    assert engine.validate_model_configuration(project, settings=settings).valid
    assert engine.estimate(project, settings=settings).material_g > 0


@pytest.mark.native_slicer
def test_orca_rejects_unavailable_filament_in_layer_range(
    orca_plate_project: Path, tmp_path: Path
):
    project = tmp_path / "layer-filament.3mf"
    with ZipFile(orca_plate_project) as source, ZipFile(project, "w") as target:
        for info in source.infolist():
            if info.filename != "Metadata/layer_config_ranges.xml":
                target.writestr(info, source.read(info))
        target.writestr(
            "Metadata/layer_config_ranges.xml",
            '<objects><object id="1"><range min_z="0" max_z="1">'
            '<option opt_key="extruder">3</option></range></object></objects>',
        )
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=1,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P", "Generic PLA @BBL P1P"],
        options=PrintOptions(curr_bed_type="Textured PEI Plate"),
    )
    engine = OrcaSlicer()
    report = engine.validate_model_configuration(project, settings=settings)
    assert not report.valid
    assert any(
        "unavailable filament slot 3" in error.message
        for error in report.errors
    )
    with pytest.raises(
        InvalidSlicerSettingsError, match="unavailable filament slot 3"
    ):
        engine.estimate(project, settings=settings)


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    ("scope", "key"),
    [
        ("object", "support_filament"),
        ("part", "outer_wall_filament_id"),
        ("layer", "inner_wall_filament_id"),
    ],
)
def test_orca_rejects_unavailable_project_feature_filament(
    orca_plate_project: Path, tmp_path: Path, scope: str, key: str
):
    project = tmp_path / "unavailable-feature.3mf"
    with ZipFile(orca_plate_project) as source, ZipFile(project, "w") as target:
        settings_xml = ElementTree.fromstring(source.read(SETTINGS_PATH))
        reference = settings_xml.find(
            "plate/model_instance/metadata[@key='object_id']"
        )
        assert reference is not None
        object_id = reference.get("value")
        obj = settings_xml.find(f"object[@id='{object_id}']")
        assert obj is not None
        if scope != "layer":
            destination = obj if scope == "object" else obj.find("part")
            assert destination is not None
            ElementTree.SubElement(destination, "metadata", key=key, value="3")
        for info in source.infolist():
            if info.filename == "Metadata/layer_config_ranges.xml":
                continue
            data = (
                ElementTree.tostring(settings_xml)
                if info.filename == SETTINGS_PATH
                else source.read(info)
            )
            target.writestr(info, data)
        if scope == "layer":
            target.writestr(
                "Metadata/layer_config_ranges.xml",
                '<objects><object id="1"><range min_z="0" max_z="1">'
                f'<option opt_key="{key}">3</option></range></object></objects>',
            )
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=1,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P", "Generic PLA @BBL P1P"],
        options=PrintOptions(curr_bed_type="Textured PEI Plate"),
    )
    report = OrcaSlicer().validate_model_configuration(
        project, settings=settings
    )
    assert not report.valid
    assert any(key in error.message for error in report.errors)
    with pytest.raises(InvalidSlicerSettingsError, match=key):
        OrcaSlicer().estimate(project, settings=settings)


@pytest.mark.native_slicer
def test_orca_project_part_overrides_object_feature_filament(
    orca_plate_project: Path, tmp_path: Path
):
    with ZipFile(orca_plate_project) as archive:
        settings_xml = ElementTree.fromstring(archive.read(SETTINGS_PATH))
    reference = settings_xml.find(
        "plate/model_instance/metadata[@key='object_id']"
    )
    assert reference is not None
    obj = settings_xml.find(f"object[@id='{reference.get('value')}']")
    assert obj is not None
    part = obj.find("part")
    assert part is not None
    ElementTree.SubElement(
        obj, "metadata", key="outer_wall_filament_id", value="3"
    )
    ElementTree.SubElement(
        part, "metadata", key="outer_wall_filament_id", value="2"
    )
    project = tmp_path / "feature-override.3mf"
    replace_archive_entries(
        orca_plate_project,
        project,
        {SETTINGS_PATH: ElementTree.tostring(settings_xml)},
    )
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=1,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P", "Generic PLA @BBL P1P"],
        options=PrintOptions(curr_bed_type="Textured PEI Plate"),
    )
    engine = OrcaSlicer()
    assert engine.validate_model_configuration(project, settings=settings).valid
    assert engine.estimate(project, settings=settings).material_g > 0


@pytest.mark.native_slicer
@pytest.mark.parametrize(("offset", "valid"), [(0, False), (1000, True)])
@pytest.mark.parametrize("shrink", [[100.0, 100.0], [100.0, 98.0]])
def test_orca_ignores_disjoint_modifier_filament(
    tmp_path: Path, offset: int, valid: bool, shrink: list[float]
):
    source_path = FIXTURES / "bambu-auto-pa-line-dual.3mf"
    project = tmp_path / "modifier.3mf"
    with ZipFile(source_path) as source, ZipFile(project, "w") as target:
        settings_xml = ElementTree.fromstring(source.read(SETTINGS_PATH))
        for extruder in settings_xml.findall(".//metadata[@key='extruder']"):
            extruder.set("value", "1")
        modifier = settings_xml.find(
            "object[@id='3']/part[@subtype='modifier_part']"
        )
        assert modifier is not None
        ElementTree.SubElement(
            modifier, "metadata", key="outer_wall_filament_id", value="3"
        )
        model = source.read(MODEL_PATH)
        pattern = rb'(<object id="3".*?<component[^>]*objectid="2"[^>]*transform=")[^"]*"'
        transform = f"1.17187498 0 0 0 0.390624994 0 0 0 0.390624994 {offset} 0 0".encode()
        model, count = re.subn(
            pattern,
            lambda match: match[1] + transform + b'"',
            model,
            count=1,
            flags=re.S,
        )
        assert count == 1
        for info in source.infolist():
            data = (
                ElementTree.tostring(settings_xml)
                if info.filename == SETTINGS_PATH
                else model
                if info.filename == MODEL_PATH
                else source.read(info)
            )
            target.writestr(info, data)
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=1,
        printer="Bambu Lab P1P 0.4 nozzle",
        process="0.20mm Standard @BBL P1P",
        filaments=["Generic PLA @BBL P1P", "Generic PLA @BBL P1P"],
        options=PrintOptions(
            curr_bed_type="Textured PEI Plate",
            filament_shrink=shrink,
            filament_colour=["#0080C0", "#7C4B00"],
            flush_volumes_matrix=[0, 280, 280, 0],
            flush_multiplier=[1.0],
        ),
    )
    report = OrcaSlicer().validate_model_configuration(
        project, settings=settings
    )
    assert report.valid is valid
    if not valid:
        assert any(
            "outer_wall_filament_id" in error.message for error in report.errors
        )


@pytest.mark.native_slicer
@pytest.mark.parametrize(("plate_id", "part_count"), [(1, 9), (2, 10)])
def test_orca_part_assignment_overrides_object_assignment(
    plate_id: int, part_count: int
):
    project = FIXTURES / "kuwait-multiplate.3mf"
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=plate_id,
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
            wipe_tower_x=[15.0],
            wipe_tower_y=[150.0],
        ),
        material_assignments=[
            OrcaMaterialAssignment(object_index=0, filament_slot=1)
        ],
    )
    engine = OrcaSlicer()
    objects = engine.list_preview_objects(project, plate_id=plate_id)
    assert len(objects) == 1
    assert [part.part_index for part in objects[0].parts] == list(
        range(part_count)
    )
    assert all(part.role == "model" for part in objects[0].parts)
    baseline = engine.estimate(project, settings=settings)
    assert isinstance(baseline, OrcaPlateEstimate)
    assert baseline.plate_id == plate_id
    assert 1 not in [item.extruder for item in baseline.filaments]
    settings.material_assignments = [
        OrcaMaterialAssignment(object_index=0, part_index=1, filament_slot=2),
        OrcaMaterialAssignment(object_index=0, filament_slot=1),
    ]
    changed = engine.estimate(project, settings=settings)
    assert isinstance(changed, OrcaPlateEstimate)
    assert changed.plate_id == plate_id
    assert any(
        item.extruder == 1 and item.model_material_g > 0
        for item in changed.filaments
    )


@pytest.mark.native_slicer
def test_orca_real_painted_multiplate_uses_all_filaments(tmp_path: Path):
    project = FIXTURES / "kuwait-multiplate.3mf"
    engine = OrcaSlicer()
    for plate_id in (1, 2):
        settings = OrcaSlicerBBLSliceSettings(
            outputdir=tmp_path,
            plate_id=plate_id,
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
                wipe_tower_x=[15.0],
                wipe_tower_y=[150.0],
            ),
        )
        estimate = engine.estimate(project, settings=settings)
        assert isinstance(estimate, OrcaPlateEstimate)
        assert estimate.plate_id == plate_id
        assert [item.extruder for item in estimate.filaments] == [0, 1, 2, 3]
        assert all(item.material_g > 0 for item in estimate.filaments)
        assert settings.options is not None
        settings.options.filament_colour = [
            "#00793D",
            "#000000",
            "#CD1126",
            "#FEFEFE",
        ]
        explicit = engine.estimate(project, settings=settings)
        assert [
            item.material_g for item in estimate.filaments
        ] == pytest.approx(
            [item.material_g for item in explicit.filaments], abs=0.005
        )
        result = engine.slice(project, settings=settings)
        assert isinstance(result, OrcaPlateSliceResult)
        assert result.plate_id == plate_id
        footer = next(
            line
            for line in result.output_path.read_text().splitlines()
            if line.startswith("; filament used [g] = ")
        )
        weights = [float(value) for value in footer.split("=", 1)[1].split(",")]
        assert [
            item.material_g for item in estimate.filaments
        ] == pytest.approx(weights, abs=0.02)


@pytest.mark.native_slicer
def test_orca_rejects_empty_filament_colours(orca_plate_project: Path):
    settings = OrcaSlicerBBLSliceSettings(
        plate_id=1, options=PrintOptions(filament_colour=[])
    )
    with pytest.raises(InvalidSlicerSettingsError, match="filament colour"):
        OrcaSlicer().estimate(orca_plate_project, settings=settings)


@pytest.mark.native_slicer
def test_orca_multimaterial_estimates_for_each_plate(tmp_path: Path):
    files = []
    for name, height in (("first", 5), ("second", 7)):
        model = tmp_path / f"{name}.stl"
        model.write_bytes(
            bytes(80)
            + struct.pack("<I", 24)
            + box_triangles((8, 8, 0), (12, 12, height))
            + box_triangles((0, 0, height), (20, 20, height + 2))
        )
        files.append(model)
    project = create_orca_plate_project(tmp_path, files)
    original = project.read_bytes()
    engine = OrcaSlicer()
    for plate_id in (1, 2):
        settings = OrcaSlicerBBLSliceSettings(
            outputdir=tmp_path,
            plate_id=plate_id,
            printer="Bambu Lab P1P 0.4 nozzle",
            process="0.20mm Standard @BBL P1P",
            filaments=["Generic PLA @BBL P1P", "Generic PETG @BBL P1P"],
            options=PrintOptions(
                enable_support=True,
                support_filament=2,
                support_interface_filament=2,
                enable_prime_tower=True,
                skirt_loops=0,
                wipe_tower_x=[15],
                wipe_tower_y=[150],
                curr_bed_type="Textured PEI Plate",
                nozzle_temperature=[230, 230],
                nozzle_temperature_range_low=[190, 190],
                nozzle_temperature_range_high=[260, 260],
            ),
        )
        estimate = engine.estimate(project, settings=settings)
        result = engine.slice(project, settings=settings)
        assert isinstance(estimate, OrcaPlateEstimate)
        assert isinstance(result, OrcaPlateSliceResult)
        assert estimate.plate_id == result.plate_id == plate_id
        assert [filament.extruder for filament in estimate.filaments] == [0, 1]
        assert estimate.filaments[0].model_material_g > 0
        assert estimate.filaments[1].support_material_g > 0
        assert sum(item.flush_material_g for item in estimate.filaments) > 0
        assert (
            sum(item.wipe_tower_material_g for item in estimate.filaments) > 0
        )
        footer = next(
            line
            for line in result.output_path.read_text().splitlines()
            if line.startswith("; filament used [g] = ")
        )
        weights = [float(value) for value in footer.split("=", 1)[1].split(",")]
        assert [
            item.material_g for item in estimate.filaments
        ] == pytest.approx(weights, abs=0.02)
        assert result.estimate.material_g == pytest.approx(estimate.material_g)
    assert project.read_bytes() == original


@pytest.mark.native_slicer
def test_orca_plate_material_assignments(
    orca_plate_project: Path, tmp_path: Path
):
    with ZipFile(orca_plate_project) as archive:
        settings_xml = ElementTree.fromstring(archive.read(SETTINGS_PATH))
    plate = settings_xml.findall("plate")[1]
    reference = plate.find("model_instance/metadata[@key='object_id']")
    assert reference is not None
    second = settings_xml.find(f"object[@id='{reference.get('value')}']")
    assert second is not None
    extruder = second.find("metadata[@key='extruder']")
    assert extruder is not None
    extruder.set("value", "2")
    project = tmp_path / "materials.3mf"
    replace_archive_entries(
        orca_plate_project,
        project,
        {SETTINGS_PATH: ElementTree.tostring(settings_xml)},
    )
    original = project.read_bytes()
    engine = OrcaSlicer()
    for plate_id, extruder_id in ((1, 0), (2, 1)):
        settings = OrcaSlicerBBLSliceSettings(
            outputdir=tmp_path,
            plate_id=plate_id,
            printer="Bambu Lab P1P 0.4 nozzle",
            process="0.20mm Standard @BBL P1P",
            filaments=["Generic PLA @BBL P1P", "Generic PETG @BBL P1P"],
            options=PrintOptions(
                curr_bed_type="Textured PEI Plate",
                nozzle_temperature=[230, 230],
                nozzle_temperature_range_low=[190, 190],
                nozzle_temperature_range_high=[260, 260],
            ),
        )
        estimate = engine.estimate(project, settings=settings)
        result = engine.slice(project, settings=settings)
        assert isinstance(estimate, OrcaPlateEstimate)
        assert isinstance(result, OrcaPlateSliceResult)
        assert estimate.plate_id == result.plate_id == plate_id
        assert [filament.extruder for filament in estimate.filaments] == [
            extruder_id
        ]
        assert estimate.filaments[0].material_g == pytest.approx(
            estimate.material_g
        )
        assert result.estimate.filaments[0].material_g == pytest.approx(
            estimate.filaments[0].material_g, rel=1e-5
        )
        footer = next(
            line
            for line in result.output_path.read_text().splitlines()
            if line.startswith("; filament used [g] = ")
        )
        weights = [float(value) for value in footer.split("=", 1)[1].split(",")]
        assert weights[extruder_id] == pytest.approx(
            estimate.material_g, abs=0.01
        )
        assert weights[1 - extruder_id] == 0
    assert project.read_bytes() == original


@pytest.mark.native_slicer
def test_orca_plate_estimate_and_slice(orca_plate_project: Path):
    engine = OrcaSlicer()
    validation_engine = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle"
        )
    )
    original = orca_plate_project.read_bytes()
    for plate_id, name in ((1, "small"), (2, "large")):
        settings = OrcaSlicerBBLSliceSettings(plate_id=plate_id)
        assert validation_engine.validate_model_configuration(
            orca_plate_project, settings=settings
        ).valid
        estimate = engine.estimate(orca_plate_project, settings=settings)
        expected = engine.estimate(orca_plate_project.parent / f"{name}.stl")
        assert isinstance(estimate, OrcaPlateEstimate)
        assert estimate.plate_id == plate_id
        assert estimate.material_g == pytest.approx(expected.material_g)

        result = engine.slice(orca_plate_project, settings=settings)
        assert isinstance(result, OrcaPlateSliceResult)
        assert result.plate_id == plate_id
        assert result.output_path.is_file()
        assert result.estimate.material_g == pytest.approx(estimate.material_g)
        assert result.estimate.filaments
        assert result.model_dump()["estimate"]["filaments"]
    assert orca_plate_project.read_bytes() == original
    default_plate = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(plate_id=1)
    ).estimate(orca_plate_project)
    assert isinstance(default_plate, OrcaPlateEstimate)
    assert default_plate.plate_id == 1

    missing = OrcaSlicerBBLSliceSettings(plate_id=3)
    with pytest.raises(OrcaPlateNotFoundError):
        validation_engine.validate_model_configuration(
            orca_plate_project, settings=missing
        )
    with pytest.raises(OrcaPlateNotFoundError):
        engine.estimate(orca_plate_project, settings=missing)
    with pytest.raises(OrcaPlateNotFoundError):
        engine.slice(orca_plate_project, settings=missing)

    selected = OrcaSlicerBBLSliceSettings(plate_id=1)
    with pytest.raises(ValueError, match="one 3MF"):
        validation_engine.validate_model_configuration(
            orca_plate_project, orca_plate_project, settings=selected
        )
    with pytest.raises(ValueError, match="one 3MF"):
        engine.estimate(
            orca_plate_project, orca_plate_project, settings=selected
        )
    with pytest.raises(ValueError, match="one 3MF"):
        engine.slice(orca_plate_project, orca_plate_project, settings=selected)


@pytest.mark.native_slicer
def test_orca_plate_info_selects_individual_copies(
    orca_plate_project: Path, tmp_path: Path
):
    output = tmp_path / "shared-object.3mf"
    ElementTree.register_namespace("", CORE)
    with ZipFile(orca_plate_project) as archive, ZipFile(output, "w") as target:
        model = ElementTree.fromstring(archive.read(MODEL_PATH))
        build = model.find(f"{{{CORE}}}build")
        assert build is not None
        items = list(build)
        first_id, second_id = (item.attrib["objectid"] for item in items)
        build.remove(items[1])
        second = copy.deepcopy(items[0])
        second.set("transform", "1 0 0 0 1 0 0 0 1 20 0 0")
        build.append(second)
        settings = ElementTree.fromstring(archive.read(SETTINGS_PATH))
        for obj in settings.findall("object"):
            if obj.get("id") == second_id:
                settings.remove(obj)
        second_plate = settings.findall("plate")[1]
        instance = second_plate.find("model_instance")
        assert instance is not None
        for item in instance.findall("metadata"):
            if item.get("key") == "object_id":
                item.set("value", first_id)
            if item.get("key") == "instance_id":
                item.set("value", "1")
        for info in archive.infolist():
            data = archive.read(info)
            if info.filename == MODEL_PATH:
                data = ElementTree.tostring(
                    model, encoding="utf-8", xml_declaration=True
                )
            if info.filename == SETTINGS_PATH:
                data = ElementTree.tostring(
                    settings, encoding="utf-8", xml_declaration=True
                )
            target.writestr(info, data)
    engine = OrcaSlicer()
    first = engine.info_plate(output, plate_id=1)
    second = engine.info_plate(output, plate_id=2)
    assert (first.volume, first.min_x, first.max_x) == pytest.approx(
        (125, 0, 5)
    )
    assert (second.volume, second.min_x, second.max_x) == pytest.approx(
        (125, 20, 25)
    )
    expected = engine.estimate(orca_plate_project.parent / "small.stl")
    for plate_id in (1, 2):
        estimate = engine.estimate(
            output, settings=OrcaSlicerBBLSliceSettings(plate_id=plate_id)
        )
        assert estimate.material_g == pytest.approx(expected.material_g)
    combined = tmp_path / "same-plate.3mf"
    with ZipFile(output) as archive:
        settings = ElementTree.fromstring(archive.read(SETTINGS_PATH))
    first_plate, second_plate = settings.findall("plate")
    instance = second_plate.find("model_instance")
    assert instance is not None
    second_plate.remove(instance)
    first_plate.append(instance)
    replace_archive_entries(
        output,
        combined,
        {
            SETTINGS_PATH: ElementTree.tostring(
                settings, encoding="utf-8", xml_declaration=True
            )
        },
    )
    both = engine.info_plate(combined, plate_id=1)
    assert (both.volume, both.number_of_parts, both.max_x) == pytest.approx(
        (250, 2, 25)
    )
    volume_settings = OrcaSlicerBBLSliceSettings(
        plate_id=1,
        options=PrintOptions(
            printable_area=[(0, 0), (7, 0), (7, 7), (0, 7)],
            printable_height=20,
            bed_exclude_area=[],
        ),
    )
    assert engine.validate_build_volume(output, settings=volume_settings).fits
    volume_settings.plate_id = 2
    assert engine.validate_build_volume(output, settings=volume_settings).fits
    volume_settings.plate_id = 1
    assert not engine.validate_build_volume(
        combined, settings=volume_settings
    ).fits


@pytest.mark.native_slicer
def test_orca_plate_info_matches_bambu_project():
    path = FIXTURES / "bambu-auto-pa-line-dual.3mf"
    engine = OrcaSlicer()
    plate = engine.info_plate(path, plate_id=1)
    all_objects = engine.info(path)[0]
    assert plate.volume == pytest.approx(all_objects.volume)
    assert plate.number_of_parts == all_objects.number_of_parts == 8
    objects = engine.list_preview_objects(path, plate_id=1)
    assert [(part.part_index, part.role) for part in objects[0].parts] == [
        (0, "model"),
        (1, "modifier"),
    ]


@pytest.mark.parametrize(
    ("case", "error"),
    [
        ("duplicate_id", OrcaPlateReferenceError),
        ("nonconsecutive", OrcaPlateReferenceError),
        ("empty", OrcaPlateEmptyError),
        ("missing_instance", OrcaPlateReferenceError),
        ("repeated_instance", OrcaPlateReferenceError),
        ("shared_instance", OrcaPlateReferenceError),
    ],
)
def test_orca_plate_info_rejects_invalid_references(
    orca_plate_project: Path, tmp_path: Path, case: str, error: type[ValueError]
):
    output = tmp_path / f"{case}.3mf"
    with ZipFile(orca_plate_project) as archive, ZipFile(output, "w") as target:
        settings = ElementTree.fromstring(archive.read(SETTINGS_PATH))
        first, second = settings.findall("plate")
        item = first.find("model_instance")
        assert item is not None
        if case in ("duplicate_id", "nonconsecutive"):
            metadata = second.find("metadata[@key='plater_id']")
            assert metadata is not None
            metadata.set("value", "1" if case == "duplicate_id" else "3")
        elif case == "empty":
            first.remove(item)
        elif case == "missing_instance":
            metadata = item.find("metadata[@key='instance_id']")
            assert metadata is not None
            metadata.set("value", "99")
        elif case == "repeated_instance":
            first.append(copy.deepcopy(item))
        else:
            second.append(copy.deepcopy(item))
        for info in archive.infolist():
            data = archive.read(info)
            if info.filename == SETTINGS_PATH:
                data = ElementTree.tostring(
                    settings, encoding="utf-8", xml_declaration=True
                )
            target.writestr(info, data)
    with pytest.raises(error):
        OrcaSlicer().info_plate(output, plate_id=1)
    with pytest.raises(error):
        OrcaSlicer().validate_build_volume(
            output, settings=OrcaSlicerBBLSliceSettings(plate_id=1)
        )


def test_orca_plate_info_validates_inputs(
    orca_plate_project: Path, tmp_path: Path
):
    engine = OrcaSlicer()
    with pytest.raises(ValidationError):
        engine.info_plate(orca_plate_project, plate_id=0)
    with pytest.raises(ValueError, match="3MF"):
        engine.info_plate(tmp_path / "small.stl", plate_id=1)
