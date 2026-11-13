import json
import re
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree
from xml.parsers import expat
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from pydantic import ValidationError

from slicer_engine import OrcaSlicer, PrusaSlicer
from slicer_engine.engines.prusa_slicer import prusa
from slicer_engine.schemas.engines.project_3mf import (
    Project3MFMaterialSlot,
    Project3MFNormalizationLoss,
    Project3MFObjectType,
    Project3MFPartRole,
    Project3MFPartSettings,
    Project3MFPlateReferenceStatus,
    Project3MFSource,
    Project3MFTransform,
)
from slicer_engine.schemas.engines.prusa_slicer.input import PrintOptions
from slicer_engine.schemas.engines.prusa_slicer.plate_result import (
    PrusaPlateEstimate,
)
from slicer_engine.schemas.engines.prusa_slicer.slice_settings import (
    PSFDMSliceSettings,
)
from slicer_engine.utils.project_3mf import (
    inspect_3mf_structure,
    parse_prusa_strings,
    read_part_settings,
)
from slicer_engine.utils.project_3mf_geometry import iter_3mf_prusa_part_bounds
from slicer_engine.utils.project_3mf_normalize import (
    PrusaMeshWriter,
    normalization_losses,
    normalization_metadata_losses,
    normalize_3mf_for_prusa,
    prusa_material_settings,
    prusa_plate_translations,
    resolve_prusa_part,
    unconverted_project_settings,
    validate_paint,
)
from slicer_engine.utils.project_3mf_parts import iter_3mf_bambu_part_references
from slicer_engine.utils.project_3mf_triangles import (
    CORE_NAMESPACE,
    iter_3mf_triangle_properties,
)

__all__: list[str] = []

FIXTURE = (
    Path(__file__).parents[2]
    / "test_data/models/three_mf/bambu-auto-pa-line-dual.3mf"
)
PRUSA_FIXTURE = FIXTURE.with_name("prusa-fdm-roundtrip.3mf")


def make_range_project(
    path: Path, ranges: list[tuple[int, int]] | None = None
) -> None:
    with (
        ZipFile(PRUSA_FIXTURE) as original,
        ZipFile(path, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            name = item.filename
            if name == "Metadata/Slic3r_PE_model.config":
                root = ElementTree.fromstring(data)
                roles = {
                    "ModelPart": "normal_part",
                    "NegativeVolume": "negative_part",
                    "ParameterModifier": "modifier_part",
                }
                for obj in root.findall("object"):
                    for index, volume in enumerate(obj.findall("volume")):
                        volume.tag = "part"
                        role = next(
                            node
                            for node in volume.findall("metadata")
                            if node.get("key") == "volume_type"
                        )
                        volume.set("subtype", roles[role.get("value", "")])
                        volume.remove(role)
                        if ranges is not None and obj.get("id") == "1":
                            volume.set("firstid", str(ranges[index][0]))
                            volume.set("lastid", str(ranges[index][1]))
                data = ElementTree.tostring(root)
                name = "Metadata/model_settings.config"
            elif name == "3D/3dmodel.model":
                data = re.sub(rb' slic3rpe:[^= ]+="[^"]*"', b"", data)
            target.writestr(name, data)


def test_normalize_legacy_mesh_ranges_preserves_parts(tmp_path: Path):
    source = tmp_path / "ranges.3mf"
    make_range_project(source)
    original = source.read_bytes()
    output = tmp_path / "normalized.3mf"
    result = normalize_3mf_for_prusa(source, output_file_path=output)
    before = PrusaSlicer().info(PRUSA_FIXTURE)[0]
    after = PrusaSlicer().info(output)[0]
    assert result.object_count == 2 and result.part_count == 6
    assert after.number_of_facets == before.number_of_facets
    assert after.volume == pytest.approx(before.volume)
    project = inspect_3mf_structure(output)
    original_project = inspect_3mf_structure(PRUSA_FIXTURE)
    original_parts = list(
        iter_3mf_prusa_part_bounds(
            original_project, original_project.root_model_path
        )
    )
    output_parts = list(
        iter_3mf_prusa_part_bounds(project, project.root_model_path)
    )
    assert len(original_parts) == len(output_parts) == 6
    for original_part, output_part in zip(
        original_parts, output_parts, strict=True
    ):
        assert original_part.triangle_count == output_part.triangle_count
        assert (
            original_part.part.declared_extruder
            == output_part.part.declared_extruder
        )
        assert (
            original_part.bounds is not None and output_part.bounds is not None
        )
        assert output_part.bounds.min_mm == pytest.approx(
            original_part.bounds.min_mm
        )
        assert output_part.bounds.max_mm == pytest.approx(
            original_part.bounds.max_mm
        )
    assert [
        [part.role for part in obj.slicer_metadata[0].parts]
        for obj in project.objects
    ] == [
        [Project3MFPartRole.MODEL, Project3MFPartRole.NEGATIVE],
        [
            Project3MFPartRole.MODEL,
            Project3MFPartRole.MODEL,
            Project3MFPartRole.MODIFIER,
            Project3MFPartRole.MODIFIER,
        ],
    ]
    assert source.read_bytes() == original


@pytest.mark.parametrize(
    "ranges",
    [
        [(0, 10), (12, 23)],
        [(0, 12), (12, 23)],
        [(0, 11), (12, 24)],
        [(0, 11), (12, 22)],
    ],
)
def test_normalize_rejects_invalid_mesh_ranges(
    tmp_path: Path, ranges: list[tuple[int, int]]
):
    source = tmp_path / "ranges.3mf"
    make_range_project(source, ranges)
    original = source.read_bytes()
    output = tmp_path / "normalized.3mf"
    with pytest.raises(ValueError, match="3MF part triangle range"):
        normalize_3mf_for_prusa(source, output_file_path=output)
    assert not output.exists()
    assert source.read_bytes() == original


def test_normalize_rejects_missing_mesh_range(tmp_path: Path):
    full = tmp_path / "full.3mf"
    make_range_project(full)
    source = tmp_path / "missing.3mf"
    with (
        ZipFile(full) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "Metadata/model_settings.config":
                data = data.replace(b' lastid="11"', b"", 1)
            target.writestr(item, data)
    output = tmp_path / "normalized.3mf"
    with pytest.raises(ValueError, match="Missing 3MF part triangle range"):
        normalize_3mf_for_prusa(source, output_file_path=output)
    assert not output.exists()


def test_normalization_rejects_unplaced_component_cycle(tmp_path: Path):
    source = tmp_path / "cycle.3mf"
    output = tmp_path / "normalized.3mf"
    with ZipFile(FIXTURE) as original, ZipFile(source, "w") as target:
        for name in original.namelist():
            data = original.read(name)
            if name == "3D/3dmodel.model":
                root = ElementTree.fromstring(data)
                resources = root.find(f"{{{CORE_NAMESPACE}}}resources")
                assert resources is not None
                obj = ElementTree.SubElement(
                    resources, f"{{{CORE_NAMESPACE}}}object", id="999999"
                )
                components = ElementTree.SubElement(
                    obj, f"{{{CORE_NAMESPACE}}}components"
                )
                ElementTree.SubElement(
                    components,
                    f"{{{CORE_NAMESPACE}}}component",
                    objectid="999999",
                )
                data = ElementTree.tostring(root)
            target.writestr(name, data)
    before = source.read_bytes()
    with pytest.raises(ValueError, match="Cyclic 3MF components"):
        normalize_3mf_for_prusa(source, output_file_path=output)
    assert source.read_bytes() == before
    assert not output.exists()


def test_normalize_bambu_preserves_printable_geometry_roles_and_extruders(
    tmp_path: Path,
):
    source = FIXTURE.read_bytes()
    output = tmp_path / "converted.3mf"
    result = normalize_3mf_for_prusa(FIXTURE, output_file_path=output)
    before = OrcaSlicer().info(FIXTURE)[0]
    after = PrusaSlicer().info(output)[0]
    assert after.number_of_facets == before.number_of_facets == 96
    assert after.volume == pytest.approx(before.volume)
    for field in ("min_x", "min_y", "min_z", "max_x", "max_y", "max_z"):
        assert getattr(after, field) == pytest.approx(
            getattr(before, field), abs=1e-6
        )
    converted = inspect_3mf_structure(output)
    assert result.object_count == 8
    assert result.part_count == 16
    assert result.omitted_objects == []
    assert Project3MFNormalizationLoss.UNREFERENCED_OBJECTS not in result.losses
    for index, obj in enumerate(converted.objects, 1):
        parts = obj.slicer_metadata[0].parts
        assert [part.role for part in parts] == [
            Project3MFPartRole.MODEL,
            Project3MFPartRole.MODIFIER,
        ]
        assert [part.declared_extruder for part in parts] == [index, index]
    assert Project3MFNormalizationLoss.PLATES not in result.losses
    assert result.bed_shape_mm == [(0, 0), (350, 0), (350, 320), (0, 320)]
    assert Project3MFNormalizationLoss.MATERIALS in result.losses
    assert result.property_losses == []
    assert Project3MFNormalizationLoss.SOURCE_METADATA in result.losses
    assert FIXTURE.read_bytes() == source


@pytest.mark.parametrize(
    ("defaults", "overrides"), [(True, False), (False, True), (True, True)]
)
def test_normalization_reports_lost_visual_properties(
    tmp_path: Path, defaults: bool, overrides: bool
):
    source = tmp_path / "painted.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "3D/Objects/object_1.model":
                data = data.replace(
                    b"<resources>",
                    b'<resources><basematerials id="42"><base name="red" displaycolor="#FF0000"/></basematerials>',
                    1,
                )
                if defaults:
                    data = data.replace(
                        b'<object id="1"',
                        b'<object id="1" pid="42" pindex="0"',
                        1,
                    )
                if overrides:
                    data = data.replace(
                        b"<triangle ",
                        b'<triangle pid="42" p1="0" paint_supports="4" ',
                        1,
                    )
            target.writestr(item, data)
    before = source.read_bytes()
    output = tmp_path / "result.3mf"
    result = normalize_3mf_for_prusa(source, output_file_path=output)
    assert Project3MFNormalizationLoss.VISUAL_PROPERTIES in result.losses
    assert len(result.property_losses) == 1
    loss = result.property_losses[0]
    assert (loss.model_path, loss.object_id) == ("3D/Objects/object_1.model", 1)
    assert (loss.object_defaults, loss.triangle_overrides) == (
        defaults,
        overrides,
    )
    reference = tmp_path / "reference.3mf"
    normalize_3mf_for_prusa(FIXTURE, output_file_path=reference)
    expected = PrusaSlicer().info(reference)[0]
    actual = PrusaSlicer().info(output)[0]
    assert actual.number_of_facets == expected.number_of_facets == 96
    assert actual.volume == pytest.approx(expected.volume)
    if overrides:
        converted = inspect_3mf_structure(output)
        assert any(
            triangle.prusa_custom_supports == "4"
            for triangle in iter_3mf_triangle_properties(
                converted, converted.root_model_path
            )
        )
    assert source.read_bytes() == before
    with pytest.raises(FileExistsError):
        normalize_3mf_for_prusa(source, output_file_path=source)


@pytest.mark.parametrize("property_name", ["pid", "p1", "p2", "p3"])
def test_normalization_rejects_negative_triangle_properties(property_name: str):
    writer = PrusaMeshWriter(1, Project3MFTransform(), BytesIO(), BytesIO(), 0)
    writer.vertex_count = 3
    with pytest.raises(ValueError, match="Invalid 3MF triangle property"):
        writer.write_triangle(
            {"v1": "0", "v2": "1", "v3": "2", property_name: "-1"}
        )


def test_normalization_rejects_unknown_triangle_properties():
    writer = PrusaMeshWriter(1, Project3MFTransform(), BytesIO(), BytesIO(), 0)
    with pytest.raises(ValueError, match="Unsupported 3MF triangle properties"):
        writer.write_triangle({"v1": "0", "v2": "1", "v3": "2", "unknown": "1"})


@pytest.mark.parametrize(
    ("element", "message"),
    [
        ('<vertex x="nan" y="0" z="0"/>', "Non-finite"),
        ('<triangle v1="5" v2="0" v3="0"/>', "vertex index"),
    ],
)
def test_mesh_writer_rejects_invalid_geometry(element: str, message: str):
    vertices = BytesIO()
    triangles = BytesIO()
    writer = PrusaMeshWriter(1, Project3MFTransform(), vertices, triangles, 0)
    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartElementHandler = writer.start
    parser.EndElementHandler = writer.end
    xml = (
        f'<model xmlns="{CORE_NAMESPACE}"><resources><object id="1"><mesh>'
        f"<vertices>{element if element.startswith('<vertex') else ''}</vertices>"
        f"<triangles>{element if element.startswith('<triangle') else ''}</triangles>"
        "</mesh></object></resources></model>"
    )
    with pytest.raises(ValueError, match=message):
        parser.Parse(xml, True)


def test_normalization_refuses_existing_destination_and_wrong_extension(
    tmp_path: Path,
):
    output = tmp_path / "existing.3mf"
    output.write_text("existing")
    with pytest.raises(FileExistsError):
        normalize_3mf_for_prusa(FIXTURE, output_file_path=output)
    assert output.read_text() == "existing"
    with pytest.raises(ValueError, match="3MF file"):
        normalize_3mf_for_prusa(
            FIXTURE, output_file_path=tmp_path / "wrong.stl"
        )


@pytest.mark.parametrize(
    ("entry", "before", "after", "message"),
    [
        (
            "Metadata/model_settings.config",
            b'<part id="1" subtype="normal_part">',
            b'<part id="999" subtype="normal_part">',
            "part references",
        ),
        (
            "Metadata/model_settings.config",
            b'subtype="normal_part"',
            b'subtype="unknown_part"',
            "part role",
        ),
        (
            "3D/3dmodel.model",
            b'printable="1"',
            b'printable="0"',
            "printable build items",
        ),
    ],
)
def test_normalization_rejects_unrepresentable_projects(
    tmp_path: Path, entry: str, before: bytes, after: bytes, message: str
):
    source = tmp_path / "input.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == entry:
                assert before in data
                data = data.replace(before, after, 1)
            target.writestr(item, data)
    output = tmp_path / "output.3mf"
    with pytest.raises(ValueError, match=message):
        normalize_3mf_for_prusa(source, output_file_path=output)
    assert not output.exists()


def test_normalization_rejects_non_bambu_project(tmp_path: Path):
    source = FIXTURE.parent / "prusa-fdm-roundtrip.3mf"
    with pytest.raises(ValueError, match="Bambu projects"):
        normalize_3mf_for_prusa(
            source, output_file_path=tmp_path / "output.3mf"
        )


def test_mesh_writer_rejects_duplicate_objects_and_dtd():
    writer = PrusaMeshWriter(1, Project3MFTransform(), BytesIO(), BytesIO(), 0)
    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartElementHandler = writer.start
    parser.EndElementHandler = writer.end
    parser.StartDoctypeDeclHandler = writer.doctype
    duplicate = (
        f'<model xmlns="{CORE_NAMESPACE}"><resources>'
        '<object id="1"/><object id="1"/>'
        "</resources></model>"
    )
    with pytest.raises(ValueError, match="Duplicate"):
        parser.Parse(duplicate, True)
    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartDoctypeDeclHandler = writer.doctype
    with pytest.raises(ValueError, match="DTD"):
        parser.Parse("<!DOCTYPE model><model/>", True)


def test_part_resolution_rejects_ambiguous_or_unsupported_data():
    project = inspect_3mf_structure(FIXTURE)
    objects = {(obj.model_path, obj.object_id): obj for obj in project.objects}
    instance = project.instances[0]
    root = objects[(instance.model_path, instance.object_id)]
    placement = instance.placed_objects[0]
    refs = list(iter_3mf_bambu_part_references(project))
    parts = {
        (ref.model_path, ref.object_id, ref.component_index): ref.part
        for ref in refs
    }
    with pytest.raises(ValueError, match="role is missing"):
        resolve_prusa_part(objects, {}, project, root, placement)
    direct = placement.model_copy(update={"component_indices": ()})
    with pytest.raises(ValueError, match="part ranges"):
        resolve_prusa_part(objects, parts, project, root, direct)
    direct_root = root.model_copy(update={"slicer_metadata": []})
    assert (
        resolve_prusa_part(objects, parts, project, direct_root, direct)[3]
        == Project3MFPartRole.MODEL
    )
    other_root = direct_root.model_copy(
        update={"object_type": Project3MFObjectType.OTHER}
    )
    with pytest.raises(ValueError, match="object role"):
        resolve_prusa_part(objects, parts, project, other_root, direct)
    leaf_key = (placement.model_path, placement.object_id)
    child = objects[leaf_key]
    nested_child = child.model_copy(update={"components": [root.components[0]]})
    nested = placement.model_copy(update={"component_indices": (0, 0)})
    root_key = (root.model_path, root.object_id, 0)
    nested_parts = {
        **parts,
        (child.model_path, child.object_id, 0): parts[root_key],
    }
    with pytest.raises(ValueError, match="Nested part metadata"):
        resolve_prusa_part(
            {**objects, leaf_key: nested_child},
            nested_parts,
            project,
            root,
            nested,
        )


@pytest.mark.parametrize("invalid", ["singular", "empty"])
def test_normalization_rejects_unusable_component_mesh(
    tmp_path: Path, invalid: str
):
    source = tmp_path / "input.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if invalid == "singular" and item.filename == "3D/3dmodel.model":
                before = b'transform="3.12499995 0 0 0 0.0156249998'
                assert before in data
                data = data.replace(
                    before, b'transform="0 0 0 0 0.0156249998', 1
                )
            if (
                invalid == "empty"
                and item.filename == "3D/Objects/object_1.model"
            ):
                data, count = re.subn(
                    rb"<triangle\s[^>]+/>", b"", data, count=12
                )
                assert count == 12
            target.writestr(item, data)
    with pytest.raises(ValueError, match=r"Singular|no mesh"):
        normalize_3mf_for_prusa(
            source, output_file_path=tmp_path / "output.3mf"
        )


def test_bambu_paint_survives_prusa_round_trip(tmp_path: Path):
    source = tmp_path / "painted.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "3D/Objects/object_1.model":
                data = data.replace(
                    b"<triangle ",
                    b'<triangle paint_color="441" paint_supports="4" paint_seam="8" ',
                    1,
                )
            target.writestr(item, data)
    source_bytes = source.read_bytes()
    orca_round_trip = tmp_path / "orca-round-trip.3mf"
    OrcaSlicer().export_project(source, output_file_path=orca_round_trip)
    orca_project = inspect_3mf_structure(orca_round_trip)
    orca_paint = list(
        iter_3mf_triangle_properties(orca_project, orca_project.root_model_path)
    )
    assert [triangle.bambu_paint_color for triangle in orca_paint] == [
        "441"
    ] * 8
    assert [triangle.bambu_paint_supports for triangle in orca_paint] == [
        "4"
    ] * 8
    assert [triangle.bambu_paint_seam for triangle in orca_paint] == ["8"] * 8
    normalized = tmp_path / "normalized.3mf"
    normalize_3mf_for_prusa(source, output_file_path=normalized)
    project = inspect_3mf_structure(normalized)
    paint = list(iter_3mf_triangle_properties(project, project.root_model_path))
    assert [triangle.bambu_paint_color for triangle in paint] == ["441"] * 8
    assert [triangle.prusa_custom_supports for triangle in paint] == ["4"] * 8
    assert [triangle.prusa_custom_seam for triangle in paint] == ["8"] * 8
    round_trip = tmp_path / "round-trip.3mf"
    PrusaSlicer().export_project(normalized, output_file_path=round_trip)
    project = inspect_3mf_structure(round_trip)
    paint = list(iter_3mf_triangle_properties(project, project.root_model_path))
    assert [triangle.prusa_mmu_segmentation for triangle in paint] == [
        "441"
    ] * 8
    assert [triangle.prusa_custom_supports for triangle in paint] == ["4"] * 8
    assert [triangle.prusa_custom_seam for triangle in paint] == ["8"] * 8
    assert source.read_bytes() == source_bytes


@pytest.mark.parametrize(
    ("value", "max_state", "error"),
    [
        ("", 15, None),
        ("4", 2, None),
        ("441", 15, None),
        ("0C", 15, None),
        ("G", 15, "Invalid 3MF paint encoding"),
        ("1", 15, "Incomplete 3MF paint encoding"),
        ("C", 15, "Incomplete 3MF paint encoding"),
        ("F", 15, "Invalid 3MF paint subdivision"),
        ("7", 15, "Invalid 3MF paint subdivision"),
        ("0C", 2, "Unsupported 3MF paint state"),
        ("44", 15, "Trailing 3MF paint encoding"),
    ],
)
def test_paint_encoding_validation(
    value: str, max_state: int, error: str | None
):
    if error is None:
        validate_paint(value, max_state)
    else:
        with pytest.raises(ValueError, match=error):
            validate_paint(value, max_state)


@pytest.mark.parametrize("paint", [b'paint_color="G"', b'paint_supports="0C"'])
def test_normalization_rejects_invalid_paint(tmp_path: Path, paint: bytes):
    source = tmp_path / "input.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "3D/Objects/object_1.model":
                data = data.replace(
                    b"<triangle ", b"<triangle " + paint + b" ", 1
                )
            target.writestr(item, data)
    before = source.read_bytes()
    output = tmp_path / "output.3mf"
    with pytest.raises(ValueError, match="3MF paint"):
        normalize_3mf_for_prusa(source, output_file_path=output)
    assert not output.exists()
    assert source.read_bytes() == before


@pytest.mark.parametrize("plate_count", [2, 4])
def test_multiple_bambu_plates_remain_selectable_in_prusa(
    tmp_path: Path, plate_count: int
):
    source = tmp_path / "two-plates.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "3D/3dmodel.model":
                root = ElementTree.fromstring(data)
                ElementTree.register_namespace("", CORE_NAMESPACE)
                ElementTree.register_namespace(
                    "p",
                    "http://schemas.microsoft.com/3dmanufacturing/production/2015/06",
                )
                build = root.find(f"{{{CORE_NAMESPACE}}}build")
                assert build is not None
                for index, child in enumerate(build):
                    plate = index // (8 // plate_count)
                    row, col = divmod(plate, 2)
                    values = child.attrib["transform"].split()
                    values[9] = str(float(values[9]) + col * 420)
                    values[10] = str(float(values[10]) - row * 384)
                    child.set("transform", " ".join(values))
                data = ElementTree.tostring(
                    root, encoding="utf-8", xml_declaration=True
                )
            elif item.filename == "Metadata/model_settings.config":
                root = ElementTree.fromstring(data)
                plate = root.find("plate")
                assert plate is not None
                instances = plate.findall("model_instance")
                root.remove(plate)
                per_plate = len(instances) // plate_count
                for plate_index in range(plate_count):
                    copy = ElementTree.fromstring(ElementTree.tostring(plate))
                    for index, instance in enumerate(
                        copy.findall("model_instance")
                    ):
                        if index // per_plate != plate_index:
                            copy.remove(instance)
                    next(
                        item
                        for item in copy.findall("metadata")
                        if item.get("key") == "plater_id"
                    ).set("value", str(plate_index + 1))
                    root.append(copy)
                data = ElementTree.tostring(
                    root, encoding="utf-8", xml_declaration=True
                )
            target.writestr(item, data)
    before = source.read_bytes()
    output = tmp_path / "prusa.3mf"
    result = normalize_3mf_for_prusa(source, output_file_path=output)
    assert result.bed_shape_mm is not None
    assert Project3MFNormalizationLoss.PLATES not in result.losses
    source_project = inspect_3mf_structure(source)
    output_project = inspect_3mf_structure(output)
    assert len(output_project.printers) == 1
    assert output_project.printers[0].bed_shape_mm == result.bed_shape_mm
    for index, (original, converted) in enumerate(
        zip(source_project.instances, output_project.instances, strict=True)
    ):
        row, col = divmod(index // (8 // plate_count), 2)
        assert converted.transform.values[9] == pytest.approx(
            original.transform.values[9] + 30 * col
        )
        assert converted.transform.values[10] == pytest.approx(
            original.transform.values[10] + 804 * row
        )
    engine = PrusaSlicer()
    results = [
        engine.estimate(
            output,
            settings=PSFDMSliceSettings(
                output=tmp_path,
                plate_id=i,
                options=PrintOptions(bed_shape=result.bed_shape_mm),
            ),
        )
        for i in range(1, plate_count + 1)
    ]
    volumes = []
    for plate_id, estimate in enumerate(results, 1):
        assert isinstance(estimate, PrusaPlateEstimate)
        assert estimate.plate_id == plate_id
        assert estimate.model_material_ml is not None
        assert estimate.model_material_ml > 0
        volumes.append(estimate.model_material_ml)
    assert sum(volumes) == pytest.approx(0.061326416, rel=1e-5)
    assert source.read_bytes() == before


def test_plate_mapping_is_not_guessed_for_incomplete_metadata():
    project = inspect_3mf_structure(FIXTURE)
    assert project.plates and project.printers
    plate = project.plates[0]
    printer = project.printers[0]
    assert prusa_plate_translations(project) is not None
    incompatible = [
        project.model_copy(update={"plates": None}),
        project.model_copy(update={"printers": []}),
        project.model_copy(
            update={"plates": [plate.model_copy(update={"plate_id": 2})]}
        ),
        project.model_copy(
            update={"plates": [plate.model_copy(update={"instances": []})]}
        ),
        project.model_copy(
            update={
                "plates": [
                    plate.model_copy(update={"plate_id": i})
                    for i in range(1, 11)
                ]
            }
        ),
        project.model_copy(
            update={
                "printers": [
                    printer.model_copy(
                        update={"bed_shape_mm": [(0, 0), (0, 2)]}
                    )
                ]
            }
        ),
        project.model_copy(
            update={
                "printers": [
                    printer.model_copy(
                        update={"bed_shape_mm": [(0, 0), (1.5, 2)]}
                    )
                ]
            }
        ),
        project.model_copy(
            update={
                "plates": [
                    plate.model_copy(update={"instances": plate.instances[:-1]})
                ]
            }
        ),
        project.model_copy(
            update={
                "plates": [
                    plate.model_copy(
                        update={
                            "instances": [plate.instances[0]]
                            * len(plate.instances)
                        }
                    )
                ]
            }
        ),
        project.model_copy(
            update={
                "plates": [
                    plate.model_copy(
                        update={
                            "instances": [
                                plate.instances[0].model_copy(
                                    update={
                                        "status": Project3MFPlateReferenceStatus.MISSING,
                                        "build_item_index": None,
                                    }
                                )
                            ]
                        }
                    )
                ]
            }
        ),
    ]
    for invalid in incompatible:
        assert prusa_plate_translations(invalid) is None
        if invalid.plates:
            assert Project3MFNormalizationLoss.PLATES in normalization_losses(
                invalid, None
            )
    named = project.model_copy(
        update={"plates": [plate.model_copy(update={"name": "Plate name"})]}
    )
    assert Project3MFNormalizationLoss.PLATE_NAMES in normalization_losses(
        named, prusa_plate_translations(named)
    )


def test_material_settings_round_trip_through_prusa(tmp_path: Path):
    output = tmp_path / "normalized.3mf"
    result = normalize_3mf_for_prusa(FIXTURE, output_file_path=output)
    source = inspect_3mf_structure(FIXTURE)
    normalized = inspect_3mf_structure(output)
    assert (
        source.material_slots is not None
        and normalized.material_slots is not None
    )
    assert len(source.material_slots) == len(normalized.material_slots) == 8
    for before, after in zip(
        source.material_slots, normalized.material_slots, strict=True
    ):
        assert after.source == Project3MFSource.PRUSA
        assert (
            after.color,
            after.material,
            after.density_g_cm3,
            after.diameter_mm,
        ) == (
            before.color,
            before.material,
            before.density_g_cm3,
            before.diameter_mm,
        )
        assert after.profile is None
    assert Project3MFNormalizationLoss.MATERIALS in result.losses
    with ZipFile(output) as archive:
        config = archive.read("Metadata/Slic3r_PE.config").decode()
    profile = tmp_path / "converted.ini"
    profile.write_text(
        "".join(
            line.removeprefix("; ") + "\n"
            for line in config.splitlines()
            if line.startswith("; ")
        )
    )
    engine = PrusaSlicer()
    profiles, options = engine.slicer.configuration(None)
    typed_options = json.loads(options)
    typed_options["nozzle_diameter"] = [0.4] * 8
    native = prusa.run(
        [str(output)],
        json.dumps(typed_options),
        [*(str(path) for path in profiles), str(profile)],
        "{}",
        "fdm",
        "",
        "",
        1,
        True,
        0,
    )
    actual = json.loads(native.settings_json)
    assert source.print_settings is not None
    expected_print = source.print_settings
    assert actual["layer_height"] == expected_print.layer_height_mm
    assert actual["first_layer_height"] == expected_print.first_layer_height_mm
    assert actual["perimeters"] == expected_print.perimeters
    assert actual["top_solid_layers"] == expected_print.top_solid_layers
    assert actual["bottom_solid_layers"] == expected_print.bottom_solid_layers
    assert (
        actual["top_solid_min_thickness"]
        == expected_print.top_solid_min_thickness_mm
    )
    assert (
        actual["bottom_solid_min_thickness"]
        == expected_print.bottom_solid_min_thickness_mm
    )
    assert actual["fill_density"] == expected_print.fill_density_percent
    assert actual["perimeter_generator"] == expected_print.perimeter_generator
    assert actual["filament_colour"] == [
        slot.color for slot in source.material_slots
    ]
    assert actual["filament_type"] == [
        slot.material for slot in source.material_slots
    ]
    assert actual["filament_density"] == [
        slot.density_g_cm3 for slot in source.material_slots
    ]
    assert actual["filament_diameter"] == [
        slot.diameter_mm for slot in source.material_slots
    ]


def test_partial_material_fields_are_reported_without_filling_gaps():
    project = inspect_3mf_structure(FIXTURE)
    project.material_slots = [
        Project3MFMaterialSlot(
            slot=1,
            color="#11223344",
            material='PLA; "quoted"\\name\nline',
            density_g_cm3=1.2,
            diameter_mm=1.75,
        ),
        Project3MFMaterialSlot(
            slot=2,
            color="#223344",
            material="PETG",
            density_g_cm3=None,
            diameter_mm=1.75,
        ),
    ]
    settings, losses = prusa_material_settings(project)
    assert Project3MFNormalizationLoss.MATERIAL_COLORS in losses
    assert Project3MFNormalizationLoss.MATERIAL_DENSITIES in losses
    assert not any(
        line.startswith("; filament_colour = ")
        or line.startswith("; filament_density = ")
        for line in settings
    )
    types = next(
        line for line in settings if line.startswith("; filament_type = ")
    ).split(" = ", 1)[1]
    assert parse_prusa_strings(types) == ['PLA; "quoted"\\name\nline', "PETG"]
    assert "; filament_diameter = 1.75,1.75" in settings


def test_material_settings_skip_unrepresentable_or_absent_values():
    project = inspect_3mf_structure(FIXTURE)
    project.material_slots = [
        Project3MFMaterialSlot(slot=1, material="PLA\x00PETG"),
        Project3MFMaterialSlot(slot=2, material="PETG"),
    ]
    settings, losses = prusa_material_settings(project)
    assert settings == []
    assert losses == [Project3MFNormalizationLoss.MATERIAL_TYPES]


def test_partial_materials_are_reported_in_normalized_project(tmp_path: Path):
    source = tmp_path / "partial-materials.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "Metadata/project_settings.config":
                settings = json.loads(data)
                settings["filament_colour"][0] = "#11223344"
                settings["filament_density"][1] = "nil"
                data = json.dumps(settings).encode()
            target.writestr(item, data)
    before = source.read_bytes()
    output = tmp_path / "output.3mf"
    result = normalize_3mf_for_prusa(source, output_file_path=output)
    assert Project3MFNormalizationLoss.MATERIAL_COLORS in result.losses
    assert Project3MFNormalizationLoss.MATERIAL_DENSITIES in result.losses
    assert "filament_colour" in result.project_setting_losses
    assert "filament_density" in result.project_setting_losses
    assert "filament_type" not in result.project_setting_losses
    assert Project3MFNormalizationLoss.MATERIAL_TYPES not in result.losses
    assert Project3MFNormalizationLoss.MATERIAL_DIAMETERS not in result.losses
    project = inspect_3mf_structure(output)
    assert project.material_slots is not None
    assert len(project.material_slots) == 8
    assert all(
        slot.color is None and slot.density_g_cm3 is None
        for slot in project.material_slots
    )
    assert all(
        slot.material == "PLA" and slot.diameter_mm == 1.75
        for slot in project.material_slots
    )
    assert source.read_bytes() == before


@pytest.mark.parametrize("include_layer", [True, False])
def test_incomplete_print_settings_do_not_create_defaults(
    tmp_path: Path, include_layer: bool
):
    source = tmp_path / "partial-settings.3mf"
    removed = (
        "initial_layer_print_height",
        "wall_loops",
        "top_shell_layers",
        "bottom_shell_layers",
        "top_shell_thickness",
        "bottom_shell_thickness",
        "sparse_infill_density",
        "wall_generator",
    )
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "Metadata/project_settings.config":
                settings = json.loads(data)
                for field in removed:
                    settings.pop(field, None)
                if not include_layer:
                    settings.pop("layer_height", None)
                data = json.dumps(settings).encode()
            target.writestr(item, data)
    output = tmp_path / "output.3mf"
    normalize_3mf_for_prusa(source, output_file_path=output)
    project = inspect_3mf_structure(source)
    with ZipFile(output) as archive:
        config = archive.read("Metadata/Slic3r_PE.config").decode()
    if include_layer:
        assert project.print_settings is not None
        assert project.print_settings.layer_height_mm == 0.2
        assert project.print_settings.perimeters is None
        assert "; layer_height = 0.2" in config
    else:
        assert project.print_settings is None
        assert "; layer_height = " not in config
    assert "; perimeters = " not in config
    assert "; fill_density = " not in config
    assert "; first_layer_height = " not in config


@pytest.mark.parametrize("value", ["101%", "-1%", "nan%"])
def test_invalid_infill_density_is_rejected(tmp_path: Path, value: str):
    source = tmp_path / "invalid-settings.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "Metadata/project_settings.config":
                settings = json.loads(data)
                settings["sparse_infill_density"] = value
                data = json.dumps(settings).encode()
            target.writestr(item, data)
    output = tmp_path / "output.3mf"
    with pytest.raises(ValidationError):
        normalize_3mf_for_prusa(source, output_file_path=output)
    assert not output.exists()


def test_modifier_speeds_survive_orca_and_prusa_round_trips(tmp_path: Path):
    source = inspect_3mf_structure(FIXTURE)
    assert source.material_slots is not None
    expected = Project3MFPartSettings(
        perimeter_speed=80,
        external_perimeter_speed=80,
        infill_speed=80,
        solid_infill_speed=80,
        top_solid_infill_speed=80,
    )
    source_parts = [
        part
        for obj in source.objects
        for metadata in obj.slicer_metadata
        for part in metadata.parts
        if part.role == Project3MFPartRole.MODIFIER
    ]
    assert len(source_parts) == 8
    assert all(part.settings == expected for part in source_parts)
    orca_export = tmp_path / "orca.3mf"
    OrcaSlicer().export_project(FIXTURE, output_file_path=orca_export)
    normalized = tmp_path / "normalized.3mf"
    normalize_3mf_for_prusa(FIXTURE, output_file_path=normalized)
    prusa_export = tmp_path / "prusa.3mf"
    PrusaSlicer().export_project(normalized, output_file_path=prusa_export)
    for path in (orca_export, normalized, prusa_export):
        project = inspect_3mf_structure(path)
        parts = [
            part
            for obj in project.objects
            for metadata in obj.slicer_metadata
            for part in metadata.parts
            if part.role == Project3MFPartRole.MODIFIER
        ]
        assert len(parts) == 8
        assert all(part.settings == expected for part in parts)


def test_part_speed_parsing_distinguishes_source_and_target_percentages():
    bambu = read_part_settings(
        {"outer_wall_speed": "80%", "inner_wall_speed": " 1.25e2,nil"},
        Project3MFSource.BAMBU_COMPATIBLE,
    )
    assert bambu is not None
    assert bambu.external_perimeter_speed == 80
    assert bambu.perimeter_speed == 125
    prusa_settings = read_part_settings(
        {"external_perimeter_speed": "80%", "perimeter_speed": "125"},
        Project3MFSource.PRUSA,
    )
    assert prusa_settings is not None
    assert prusa_settings.external_perimeter_speed == "80%"
    assert prusa_settings.perimeter_speed == 125
    assert read_part_settings({}, Project3MFSource.BAMBU_COMPATIBLE) is None
    with pytest.raises(ValueError, match="Missing 3MF part setting"):
        read_part_settings(
            {"inner_wall_speed": None}, Project3MFSource.BAMBU_COMPATIBLE
        )
    with pytest.raises(ValueError, match="Invalid 3MF part setting"):
        read_part_settings(
            {"inner_wall_speed": "nil,80"}, Project3MFSource.BAMBU_COMPATIBLE
        )
    with pytest.raises(ValidationError):
        read_part_settings(
            {"inner_wall_speed": "-1"}, Project3MFSource.BAMBU_COMPATIBLE
        )


def test_normalization_reports_unconverted_metadata_per_object_and_part(
    tmp_path: Path,
):
    source = tmp_path / "metadata.3mf"
    object_id: int | None = None
    part_id: int | None = None
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "Metadata/model_settings.config":
                root = ElementTree.fromstring(data)
                obj = root.find("object")
                assert obj is not None
                part = obj.find("part")
                assert part is not None
                object_id = int(obj.attrib["id"])
                part_id = int(part.attrib["id"])
                ElementTree.SubElement(
                    obj, "metadata", {"key": "wall_loops", "value": "4"}
                )
                ElementTree.SubElement(
                    part,
                    "metadata",
                    {"key": "sparse_infill_density", "value": "33%"},
                )
                data = ElementTree.tostring(
                    root, encoding="utf-8", xml_declaration=True
                )
            target.writestr(item, data)
    before = source.read_bytes()
    assert object_id is not None and part_id is not None
    result = normalize_3mf_for_prusa(
        source, output_file_path=tmp_path / "output.3mf"
    )
    assert Project3MFNormalizationLoss.OBJECT_METADATA in result.losses
    assert Project3MFNormalizationLoss.PART_METADATA in result.losses
    object_loss = next(
        loss
        for loss in result.metadata_losses
        if loss.object_id == object_id and loss.part_index is None
    )
    assert object_loss.model_path == "3D/3dmodel.model"
    assert object_loss.keys == ["wall_loops"]
    part_loss = next(
        loss
        for loss in result.metadata_losses
        if loss.object_id == object_id and loss.part_id == part_id
    )
    assert part_loss.part_index == 0
    assert "sparse_infill_density" in part_loss.keys
    assert "matrix" in part_loss.keys
    assert "source_file" in part_loss.keys
    assert "name" not in part_loss.keys
    assert "extruder" not in part_loss.keys
    assert source.read_bytes() == before


def test_converted_part_speeds_are_not_reported_as_lost(tmp_path: Path):
    result = normalize_3mf_for_prusa(
        FIXTURE, output_file_path=tmp_path / "output.3mf"
    )
    modifier_losses = [
        loss for loss in result.metadata_losses if loss.part_id == 2
    ]
    assert len(modifier_losses) == 8
    assert all(loss.keys == ["matrix"] for loss in modifier_losses)
    assert Project3MFNormalizationLoss.PART_METADATA in result.losses
    assert Project3MFNormalizationLoss.OBJECT_METADATA not in result.losses
    converted = inspect_3mf_structure(result.output_file_path)
    assert normalization_metadata_losses(converted) == []


def test_normalization_reports_unreferenced_geometry(tmp_path: Path):
    source = tmp_path / "unused.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "3D/3dmodel.model":
                root = ElementTree.fromstring(data)
                ElementTree.register_namespace("", CORE_NAMESPACE)
                ElementTree.register_namespace(
                    "p",
                    "http://schemas.microsoft.com/3dmanufacturing/production/2015/06",
                )
                resources = root.find(f"{{{CORE_NAMESPACE}}}resources")
                assert resources is not None
                unused_mesh = ElementTree.SubElement(
                    resources,
                    f"{{{CORE_NAMESPACE}}}object",
                    {"id": "999", "name": "spare"},
                )
                mesh = ElementTree.SubElement(
                    unused_mesh, f"{{{CORE_NAMESPACE}}}mesh"
                )
                vertices = ElementTree.SubElement(
                    mesh, f"{{{CORE_NAMESPACE}}}vertices"
                )
                for x, y, z in ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)):
                    ElementTree.SubElement(
                        vertices,
                        f"{{{CORE_NAMESPACE}}}vertex",
                        {"x": str(x), "y": str(y), "z": str(z)},
                    )
                triangles = ElementTree.SubElement(
                    mesh, f"{{{CORE_NAMESPACE}}}triangles"
                )
                for a, b, c in ((0, 1, 2), (0, 3, 1), (0, 2, 3), (1, 3, 2)):
                    ElementTree.SubElement(
                        triangles,
                        f"{{{CORE_NAMESPACE}}}triangle",
                        {"v1": str(a), "v2": str(b), "v3": str(c)},
                    )
                assembly = ElementTree.SubElement(
                    resources,
                    f"{{{CORE_NAMESPACE}}}object",
                    {"id": "998", "name": "unused assembly"},
                )
                components = ElementTree.SubElement(
                    assembly, f"{{{CORE_NAMESPACE}}}components"
                )
                ElementTree.SubElement(
                    components,
                    f"{{{CORE_NAMESPACE}}}component",
                    {"objectid": "999"},
                )
                ElementTree.SubElement(
                    components,
                    f"{{{CORE_NAMESPACE}}}component",
                    {"objectid": "3"},
                )
                data = ElementTree.tostring(
                    root, encoding="utf-8", xml_declaration=True
                )
            target.writestr(item, data)
    before = source.read_bytes()
    result = normalize_3mf_for_prusa(
        source, output_file_path=tmp_path / "output.3mf"
    )
    assert Project3MFNormalizationLoss.UNREFERENCED_OBJECTS in result.losses
    assert {
        (obj.model_path, obj.object_id, obj.name)
        for obj in result.omitted_objects
    } == {
        ("3D/3dmodel.model", 998, "unused assembly"),
        ("3D/3dmodel.model", 999, "spare"),
    }
    info = PrusaSlicer().info(result.output_file_path)[0]
    assert info.number_of_facets == 96
    assert info.volume == pytest.approx(62.577781677246094)
    assert source.read_bytes() == before


def test_object_and_part_speed_overrides_survive_native_round_trips(
    tmp_path: Path,
):
    source = tmp_path / "object-speeds.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "Metadata/model_settings.config":
                root = ElementTree.fromstring(data)
                obj = root.find("object[@id='4']")
                assert obj is not None
                ElementTree.SubElement(
                    obj, "metadata", {"key": "inner_wall_speed", "value": "33"}
                )
                ElementTree.SubElement(
                    obj, "metadata", {"key": "outer_wall_speed", "value": "22"}
                )
                data = ElementTree.tostring(
                    root, encoding="utf-8", xml_declaration=True
                )
            target.writestr(item, data)
    before = source.read_bytes()
    orca = tmp_path / "orca.3mf"
    OrcaSlicer().export_project(source, output_file_path=orca)
    normalized = tmp_path / "normalized.3mf"
    result = normalize_3mf_for_prusa(source, output_file_path=normalized)
    prusa_output = tmp_path / "prusa.3mf"
    PrusaSlicer().export_project(normalized, output_file_path=prusa_output)
    expected = Project3MFPartSettings(
        perimeter_speed=33, external_perimeter_speed=22
    )
    for path in (source, orca, normalized, prusa_output):
        project = inspect_3mf_structure(path)
        matched = [
            metadata
            for obj in project.objects
            for metadata in obj.slicer_metadata
            if metadata.settings == expected
        ]
        assert len(matched) == 1
        modifier = next(
            part
            for part in matched[0].parts
            if part.role == Project3MFPartRole.MODIFIER
        )
        assert modifier.settings is not None
        assert modifier.settings.perimeter_speed == 80
        assert modifier.settings.external_perimeter_speed == 80
    assert all(
        "inner_wall_speed" not in loss.keys
        and "outer_wall_speed" not in loss.keys
        for loss in result.metadata_losses
    )
    assert source.read_bytes() == before


def test_normalization_reports_unconverted_project_settings(tmp_path: Path):
    before = FIXTURE.read_bytes()
    result = normalize_3mf_for_prusa(
        FIXTURE, output_file_path=tmp_path / "output.3mf"
    )
    project = inspect_3mf_structure(FIXTURE)
    assert project.project_setting_keys is not None
    assert Project3MFNormalizationLoss.PROJECT_SETTINGS in result.losses
    assert "nozzle_diameter" in result.project_setting_losses
    assert "printer_settings_id" in result.project_setting_losses
    assert "machine_start_gcode" in result.project_setting_losses
    for converted in (
        "layer_height",
        "initial_layer_print_height",
        "wall_loops",
        "sparse_infill_density",
        "filament_colour",
        "filament_density",
        "printable_area",
    ):
        assert converted in project.project_setting_keys
        assert converted not in result.project_setting_losses
    assert result.project_setting_losses == sorted(
        result.project_setting_losses
    )
    assert all(
        key in project.project_setting_keys
        for key in result.project_setting_losses
    )
    assert FIXTURE.read_bytes() == before


def test_project_loss_report_does_not_confuse_source_and_target_names():
    project = inspect_3mf_structure(FIXTURE)
    project.project_setting_keys = [
        "wall_loops",
        "perimeters",
        "bed_shape",
        "printable_area",
    ]
    config_lines = ["; perimeters = 2"]
    bed_shape = [(0.0, 0.0), (100.0, 0.0), (100.0, 100.0)]
    assert unconverted_project_settings(project, bed_shape, config_lines) == [
        "perimeters",
        "bed_shape",
    ]
    project.project_setting_keys = ["bed_shape"]
    assert unconverted_project_settings(project, bed_shape, config_lines) == []
    project.project_setting_keys = None
    assert unconverted_project_settings(project, None, config_lines) == []


@pytest.mark.parametrize("reflection", ["component", "instance", "both"])
def test_reflected_component_matches_orca_and_keeps_paint(
    tmp_path: Path, reflection: str
):
    source = tmp_path / "reflected.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "3D/3dmodel.model":
                if reflection in ("component", "both"):
                    before = b'transform="3.12499995 0 0 0 0.0156249998'
                    assert before in data
                    data = data.replace(
                        before, b'transform="-3.12499995 0 0 0 0.0156249998', 1
                    )
                if reflection in ("instance", "both"):
                    before = b'transform="1.22222222 0 0 0 1 0 0 0 1 113.888889 50 0.1"'
                    assert before in data
                    data = data.replace(
                        before,
                        b'transform="-1.22222222 0 0 0 1 0 0 0 1 113.888889 50 0.1"',
                        1,
                    )
            elif item.filename == "3D/Objects/object_1.model":
                data = data.replace(
                    b"<triangle ",
                    b'<triangle paint_color="0C" paint_supports="4" paint_seam="4" ',
                    1,
                )
            target.writestr(item, data)
    original_bytes = source.read_bytes()
    normalized = tmp_path / "normalized.3mf"
    normalize_3mf_for_prusa(source, output_file_path=normalized)
    engine = OrcaSlicer()
    before = engine.info(source)[0]
    selected = engine.info_plate(source, plate_id=1)
    after = PrusaSlicer().info(normalized)[0]
    assert selected.volume == pytest.approx(before.volume, rel=1e-6)
    assert selected.number_of_facets == before.number_of_facets
    assert after.number_of_facets == before.number_of_facets
    unreflected = OrcaSlicer().info(FIXTURE)[0]
    assert after.volume == pytest.approx(unreflected.volume, rel=1e-6)
    assert before.volume == pytest.approx(unreflected.volume, rel=1e-6)
    for field in ("min_x", "min_y", "min_z", "max_x", "max_y", "max_z"):
        assert getattr(after, field) == pytest.approx(
            getattr(before, field), abs=1e-5
        )
    output = tmp_path / "round-trip.3mf"
    PrusaSlicer().export_project(normalized, output_file_path=output)
    project = inspect_3mf_structure(output)
    paint = list(iter_3mf_triangle_properties(project, project.root_model_path))
    assert [item.prusa_mmu_segmentation for item in paint] == ["0C"] * 8
    assert [item.prusa_custom_supports for item in paint] == ["4"] * 8
    assert [item.prusa_custom_seam for item in paint] == ["4"] * 8
    assert source.read_bytes() == original_bytes


def test_reflected_subdivided_paint_survives_prusa_round_trip(tmp_path: Path):
    source = tmp_path / "reflected-paint.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "3D/3dmodel.model":
                before = b'transform="3.12499995 0 0 0 0.0156249998'
                assert before in data
                data = data.replace(
                    before, b'transform="-3.12499995 0 0 0 0.0156249998', 1
                )
            elif item.filename == "3D/Objects/object_1.model":
                data = data.replace(
                    b"<triangle ", b'<triangle paint_color="841" ', 1
                )
            target.writestr(item, data)
    before = source.read_bytes()
    output = tmp_path / "output.3mf"
    normalize_3mf_for_prusa(source, output_file_path=output)
    round_trip = tmp_path / "round-trip.3mf"
    PrusaSlicer().export_project(output, output_file_path=round_trip)
    project = inspect_3mf_structure(round_trip)
    paint = list(iter_3mf_triangle_properties(project, project.root_model_path))
    assert [item.prusa_mmu_segmentation for item in paint].count("489") == 1
    assert [item.prusa_mmu_segmentation for item in paint].count("841") == 7
    assert source.read_bytes() == before


def test_orca_model_info_handles_mirrored_shared_instance(tmp_path: Path):
    source = tmp_path / "mixed-instances.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "3D/3dmodel.model":
                match = re.search(rb'<item objectid="3"[^>]*/>', data)
                assert match is not None
                original_item = match.group()
                assert b'transform="1.22222222 ' in original_item
                mirrored = original_item.replace(
                    b'transform="1.22222222 ', b'transform="-1.22222222 ', 1
                )
                data = data.replace(b"</build>", mirrored + b"</build>", 1)
            target.writestr(item, data)
    engine = OrcaSlicer()
    baseline = engine.info(FIXTURE)[0]
    result = engine.info(source)[0]
    assert result.number_of_facets == baseline.number_of_facets + 12
    assert result.volume == pytest.approx(baseline.volume * 9 / 8, rel=1e-6)


def test_orca_model_info_handles_mixed_parts_on_one_object(tmp_path: Path):
    original = tmp_path / "parts.3mf"
    reflected = tmp_path / "reflected-parts.3mf"
    for destination in (original, reflected):
        with (
            ZipFile(FIXTURE) as source,
            ZipFile(destination, "w", ZIP_DEFLATED) as target,
        ):
            for item in source.infolist():
                data = source.read(item.filename)
                if item.filename == "Metadata/model_settings.config":
                    root = ElementTree.fromstring(data)
                    part = root.find("object[@id='3']/part[@id='2']")
                    assert part is not None
                    part.set("subtype", "normal_part")
                    data = ElementTree.tostring(
                        root, encoding="utf-8", xml_declaration=True
                    )
                elif (
                    destination == reflected
                    and item.filename == "3D/3dmodel.model"
                ):
                    before = b'transform="3.12499995 0 0 0 0.0156249998'
                    assert before in data
                    data = data.replace(
                        before, b'transform="-3.12499995 0 0 0 0.0156249998', 1
                    )
                target.writestr(item, data)
    engine = OrcaSlicer()
    before = engine.info(original)[0]
    after = engine.info(reflected)[0]
    assert before.number_of_facets == after.number_of_facets == 108
    assert after.volume == pytest.approx(before.volume, rel=1e-6)
    output = tmp_path / "normalized.3mf"
    normalize_3mf_for_prusa(reflected, output_file_path=output)
    prusa_info = PrusaSlicer().info(output)[0]
    assert prusa_info.volume == pytest.approx(before.volume, rel=1e-6)
    assert prusa_info.number_of_facets == before.number_of_facets


def test_conflicting_project_settings_do_not_create_normalized_output(
    tmp_path: Path,
):
    source = tmp_path / "conflicting.3mf"
    with (
        ZipFile(FIXTURE) as original,
        ZipFile(source, "w", ZIP_DEFLATED) as target,
    ):
        for item in original.infolist():
            data = original.read(item.filename)
            if item.filename == "Metadata/project_settings.config":
                data = b'{"layer_height":"0.2","layer_height":"0.3"}'
            target.writestr(item, data)
    before = source.read_bytes()
    output = tmp_path / "output.3mf"
    with pytest.raises(
        ValueError, match="Duplicate 3MF JSON key: layer_height"
    ):
        normalize_3mf_for_prusa(source, output_file_path=output)
    assert source.read_bytes() == before
    assert not output.exists()
