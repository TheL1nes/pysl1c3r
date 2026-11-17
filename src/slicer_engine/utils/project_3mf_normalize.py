from math import hypot, isfinite, isqrt
from os import link
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory, TemporaryFile
from typing import BinaryIO, Literal
from xml.parsers import expat
from xml.sax.saxutils import quoteattr
from zipfile import ZIP_DEFLATED, ZipFile

from pydantic import FilePath, validate_call

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFMetadataLoss,
    Project3MFNormalizationLoss,
    Project3MFNormalizationResult,
    Project3MFObject,
    Project3MFObjectType,
    Project3MFPart,
    Project3MFPartReferenceStatus,
    Project3MFPartRole,
    Project3MFPartSettings,
    Project3MFPlacedObject,
    Project3MFPlateReferenceStatus,
    Project3MFPropertyLoss,
    Project3MFSource,
    Project3MFTransform,
)
from slicer_engine.utils.project_3mf import (
    UNIT_IN_MM,
    compose_transforms,
    inspect_3mf_structure,
    transform_between_units,
)
from slicer_engine.utils.project_3mf_paint import reflect_paint
from slicer_engine.utils.project_3mf_parts import iter_3mf_bambu_part_references
from slicer_engine.utils.project_3mf_triangles import (
    CORE_NAMESPACE,
    READ_CHUNK_SIZE,
)

__all__ = [
    "normalize_3mf_for_prusa",
]

PRUSA_NAMESPACE = "http://schemas.slic3r.org/3mf/2017/06"
PRUSA_ROLES = {
    Project3MFPartRole.MODEL: "ModelPart",
    Project3MFPartRole.NEGATIVE: "NegativeVolume",
    Project3MFPartRole.MODIFIER: "ParameterModifier",
    Project3MFPartRole.SUPPORT_ENFORCER: "SupportEnforcer",
    Project3MFPartRole.SUPPORT_BLOCKER: "SupportBlocker",
}


BAMBU_PAINT_ATTRIBUTES = {
    "paint_color": ("paint_color", 15),
    "paint_supports": ("slic3rpe:custom_supports", 2),
    "paint_seam": ("slic3rpe:custom_seam", 2),
}


def validate_paint(value: str, max_state: int) -> None:
    if any(char not in "0123456789ABCDEF" for char in value):
        raise ValueError("Invalid 3MF paint encoding")
    codes = iter(reversed(value))
    pending = int(bool(value))
    while pending:
        digit = next(codes, None)
        if digit is None:
            raise ValueError("Incomplete 3MF paint encoding")
        code = int(digit, 16)
        split = code & 3
        pending -= 1
        if split:
            special_side = code >> 2
            if special_side == 3 or (split == 3 and special_side != 0):
                raise ValueError("Invalid 3MF paint subdivision")
            pending += split + 1
        else:
            state = code >> 2
            if state == 3:
                extra = next(codes, None)
                if extra is None:
                    raise ValueError("Incomplete 3MF paint encoding")
                state += int(extra, 16)
            if state > max_state:
                raise ValueError("Unsupported 3MF paint state")
    if next(codes, None) is not None:
        raise ValueError("Trailing 3MF paint encoding")


def format_paint_attributes(
    attrs: dict[str, str], *, reverse_winding: bool
) -> str:
    result = ""
    for source_name, (target_name, max_state) in BAMBU_PAINT_ATTRIBUTES.items():
        if source_name in attrs:
            value = attrs[source_name]
            validate_paint(value, max_state)
            if reverse_winding:
                value = reflect_paint(value)
            result += f" {target_name}={quoteattr(value)}"
    return result


class PrusaMeshWriter:
    def __init__(
        self,
        object_id: int,
        transform: Project3MFTransform,
        vertices: BinaryIO,
        triangles: BinaryIO,
        vertex_offset: int,
        triangle_range: tuple[int, int] | None = None,
    ) -> None:
        self.object_id = object_id
        self.transform = transform.values
        matrix = self.transform
        determinant = (
            matrix[0] * (matrix[4] * matrix[8] - matrix[5] * matrix[7])
            - matrix[1] * (matrix[3] * matrix[8] - matrix[5] * matrix[6])
            + matrix[2] * (matrix[3] * matrix[7] - matrix[4] * matrix[6])
        )
        if determinant == 0:
            raise ValueError(
                "Singular component transform cannot be normalized"
            )
        self.reverse_winding = determinant < 0
        self.vertices = vertices
        self.triangles = triangles
        self.vertex_offset = vertex_offset
        self.vertex_count = 0
        self.triangle_count = 0
        self.mesh_triangle_count = 0
        self.triangle_range = triangle_range
        self.property_overrides = False
        self.elements: list[str] = []
        self.active = False
        self.found = False

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        self.elements.append(tag)
        if tag == f"{CORE_NAMESPACE}}}object":
            self.active = int(attrs["id"]) == self.object_id
            if self.active:
                if self.found:
                    raise ValueError("Duplicate 3MF object ID")
                self.found = True
        if not self.active:
            return
        if self.elements[-3:] == [
            f"{CORE_NAMESPACE}}}mesh",
            f"{CORE_NAMESPACE}}}vertices",
            f"{CORE_NAMESPACE}}}vertex",
        ]:
            coords = tuple(float(attrs[key]) for key in ("x", "y", "z"))
            values = tuple(
                sum(coords[j] * self.transform[j * 3 + i] for j in range(3))
                + self.transform[9 + i]
                for i in range(3)
            )
            if not all(isfinite(value) for value in values):
                raise ValueError("Non-finite 3MF vertex")
            self.vertices.write(
                (
                    f'<vertex x="{values[0]}" y="{values[1]}" z="{values[2]}"/>'
                ).encode()
            )
            self.vertex_count += 1
        if self.elements[-3:] == [
            f"{CORE_NAMESPACE}}}mesh",
            f"{CORE_NAMESPACE}}}triangles",
            f"{CORE_NAMESPACE}}}triangle",
        ]:
            index = self.mesh_triangle_count
            self.mesh_triangle_count += 1
            if self.triangle_range is None or (
                self.triangle_range[0] <= index <= self.triangle_range[1]
            ):
                self.write_triangle(attrs)

    def write_triangle(self, attrs: dict[str, str]) -> None:
        property_names = {"pid", "p1", "p2", "p3"}
        if set(attrs) - {
            "v1",
            "v2",
            "v3",
            *BAMBU_PAINT_ATTRIBUTES,
            *property_names,
        }:
            raise ValueError("Unsupported 3MF triangle properties")
        for name in property_names & attrs.keys():
            if int(attrs[name]) < (1 if name == "pid" else 0):
                raise ValueError("Invalid 3MF triangle property")
            self.property_overrides = True
        indices = tuple(int(attrs[key]) for key in ("v1", "v2", "v3"))
        if any(index < 0 or index >= self.vertex_count for index in indices):
            raise ValueError("Invalid 3MF triangle vertex index")
        a, b, c = (index + self.vertex_offset for index in indices)
        if self.reverse_winding:
            a, c = c, a
        paint_attributes = format_paint_attributes(
            attrs, reverse_winding=self.reverse_winding
        )
        self.triangles.write(
            (
                f'<triangle v1="{a}" v2="{b}" v3="{c}"{paint_attributes}/>'
            ).encode()
        )
        self.triangle_count += 1

    def end(self, tag: str) -> None:
        if tag == f"{CORE_NAMESPACE}}}object":
            self.active = False
        self.elements.pop()

    def validate(self, expected_triangles: int | None) -> None:
        if not self.found or not self.vertex_count or not self.triangle_count:
            raise ValueError("3MF part has no mesh")
        if (
            expected_triangles is not None
            and self.mesh_triangle_count != expected_triangles
        ):
            raise ValueError("3MF part triangle ranges do not cover the mesh")

    def doctype(
        self,
        name: str,
        system_id: str | None,
        public_id: str | None,
        internal: int,
    ) -> None:
        raise ValueError("DTD is not permitted in 3MF XML")


def resolve_prusa_part(
    objects: dict[tuple[str, int], Project3MFObject],
    parts: dict[tuple[str, int, int | None], Project3MFPart],
    project: Project3MF,
    root: Project3MFObject,
    placement: Project3MFPlacedObject,
    direct_part: Project3MFPart | None = None,
) -> tuple[
    Project3MFObject,
    Project3MFTransform,
    Project3MFPart | None,
    Project3MFPartRole,
]:
    current = root
    transform = transform_between_units(
        Project3MFTransform(), root.unit, project.unit
    )
    part = direct_part
    for index in placement.component_indices:
        component = current.components[index]
        candidate = parts.get((current.model_path, current.object_id, index))
        if candidate is not None:
            if part is not None:
                raise ValueError(
                    "Nested part metadata is not yet supported by normalization"
                )
            part = candidate
        child = objects[(component.model_path, component.object_id)]
        transform = compose_transforms(
            transform_between_units(
                component.transform, child.unit, current.unit
            ),
            transform,
        )
        current = child
    if placement.component_indices and part is None:
        raise ValueError("Component role is missing from Bambu metadata")
    if (
        part is None
        and not placement.component_indices
        and any(metadata.parts for metadata in root.slicer_metadata)
    ):
        raise ValueError(
            "Mesh part ranges are not yet supported by normalization"
        )
    if part is None:
        if current.object_type != Project3MFObjectType.MODEL:
            raise ValueError("Unsupported 3MF object role")
        role = Project3MFPartRole.MODEL
    elif part.role is None:
        raise ValueError("Unsupported Bambu part role")
    else:
        role = part.role
    return current, transform, part, role


def write_prusa_speeds(
    config: BinaryIO,
    scope: Literal["object", "volume"],
    settings: Project3MFPartSettings,
) -> None:
    for key, value in (
        ("perimeter_speed", settings.perimeter_speed),
        ("external_perimeter_speed", settings.external_perimeter_speed),
        ("infill_speed", settings.infill_speed),
        ("solid_infill_speed", settings.solid_infill_speed),
        ("top_solid_infill_speed", settings.top_solid_infill_speed),
    ):
        if value is not None:
            config.write(
                f'<metadata type="{scope}" key="{key}" value={quoteattr(str(value))}/>'.encode()
            )


def write_prusa_object_metadata(
    config: BinaryIO, obj: Project3MFObject, output_id: int
) -> None:
    config.write(f'<object id="{output_id}">'.encode())
    name = next(
        (metadata.name for metadata in obj.slicer_metadata if metadata.name),
        obj.name or "",
    )
    config.write(
        f'<metadata type="object" key="name" value={quoteattr(name)}/>'.encode()
    )
    bambu = next(
        (
            metadata
            for metadata in obj.slicer_metadata
            if metadata.source == Project3MFSource.BAMBU_COMPATIBLE
        ),
        None,
    )
    if bambu is not None and bambu.settings is not None:
        write_prusa_speeds(config, "object", bambu.settings)


def write_prusa_part(
    archive: ZipFile,
    objects: dict[tuple[str, int], Project3MFObject],
    parts: dict[tuple[str, int, int | None], Project3MFPart],
    project: Project3MF,
    root: Project3MFObject,
    placement: Project3MFPlacedObject,
    vertices: BinaryIO,
    triangles: BinaryIO,
    config: BinaryIO,
    vertex_offset: int,
    triangle_offset: int,
    property_losses: dict[tuple[str, int], Project3MFPropertyLoss],
    direct_part: Project3MFPart | None = None,
    triangle_range: tuple[int, int] | None = None,
    expected_triangles: int | None = None,
) -> tuple[int, int]:
    current, transform, part, role = resolve_prusa_part(
        objects, parts, project, root, placement, direct_part
    )
    reader = PrusaMeshWriter(
        current.object_id,
        transform,
        vertices,
        triangles,
        vertex_offset,
        triangle_range,
    )
    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartElementHandler = reader.start
    parser.EndElementHandler = reader.end
    parser.StartDoctypeDeclHandler = reader.doctype
    with archive.open(current.model_path) as stream:
        while chunk := stream.read(READ_CHUNK_SIZE):
            parser.Parse(chunk, False)
        parser.Parse(b"", True)
    reader.validate(expected_triangles)
    if reader.property_overrides:
        key = (current.model_path, current.object_id)
        if key not in property_losses:
            property_losses[key] = Project3MFPropertyLoss(
                model_path=current.model_path, object_id=current.object_id
            )
        property_losses[key].triangle_overrides = True
    config.write(
        f'<volume firstid="{triangle_offset}" lastid="{triangle_offset + reader.triangle_count - 1}">'
        f'<metadata type="volume" key="volume_type" value={quoteattr(PRUSA_ROLES[role])}/>'.encode()
    )
    if part and part.name:
        config.write(
            f'<metadata type="volume" key="name" value={quoteattr(part.name)}/>'.encode()
        )
    extruder = part.declared_extruder if part else None
    if extruder is None:
        extruder = next(
            (
                metadata.declared_extruder
                for metadata in root.slicer_metadata
                if metadata.source == Project3MFSource.BAMBU_COMPATIBLE
            ),
            None,
        )
    if extruder is not None:
        config.write(
            f'<metadata type="volume" key="extruder" value="{extruder}"/>'.encode()
        )
    if part and part.settings:
        write_prusa_speeds(config, "volume", part.settings)
    config.write(b"</volume>")
    return reader.vertex_count, reader.triangle_count


# Limits and spacing follow the pinned PrusaSlicer and OrcaSlicer sources.
MAX_PRUSA_PLATES = 9
BAMBU_PLATE_GAP_FACTOR = 0.2
PRUSA_MAX_PLATE_GAP_MM = 100.0
PRUSA_PLATE_GAP_FACTOR = 0.3


def prusa_plate_translations(
    project: Project3MF,
) -> list[tuple[float, float]] | None:
    plates = project.plates
    printer = next(
        (
            item
            for item in project.printers
            if item.source == Project3MFSource.BAMBU_COMPATIBLE
        ),
        None,
    )
    shape = printer.bed_shape_mm if printer else None
    if not plates or not shape or len(plates) > MAX_PRUSA_PLATES:
        return None
    if sorted(plate.plate_id for plate in plates) != list(
        range(1, len(plates) + 1)
    ):
        return None
    width = max(x for x, _ in shape) - min(x for x, _ in shape)
    height = max(y for _, y in shape) - min(y for _, y in shape)
    if (
        width <= 0
        or height <= 0
        or width != int(width)
        or height != int(height)
    ):
        return None
    if any(not plate.instances for plate in plates):
        return None
    refs = [ref for plate in plates for ref in plate.instances]
    if any(
        ref.status != Project3MFPlateReferenceStatus.RESOLVED
        or ref.build_item_index is None
        for ref in refs
    ):
        return None
    if sorted(
        ref.build_item_index for ref in refs if ref.build_item_index is not None
    ) != list(range(len(project.instances))):
        return None
    cols = isqrt(len(plates) - 1) + 1
    gap = min(
        PRUSA_MAX_PLATE_GAP_MM, hypot(width, height) * PRUSA_PLATE_GAP_FACTOR
    )
    translations = [(0.0, 0.0)] * len(project.instances)
    scale = UNIT_IN_MM[project.unit]
    for plate in plates:
        index = plate.plate_id - 1
        row, col = divmod(index, cols)
        if index == 0:
            prusa_col = prusa_row = 0
        else:
            side = isqrt(index)
            offset = index + 1 - side * side
            prusa_col, prusa_row = (
                (side, offset - 1)
                if offset <= side
                else (offset - side - 1, side)
            )
        dx = (
            prusa_col * (width + gap)
            - col * width * (1 + BAMBU_PLATE_GAP_FACTOR)
        ) / scale
        dy = (
            prusa_row * (height + gap)
            + row * height * (1 + BAMBU_PLATE_GAP_FACTOR)
        ) / scale
        for ref in plate.instances:
            assert ref.build_item_index is not None
            translations[ref.build_item_index] = (dx, dy)
    return translations


def prusa_material_settings(
    project: Project3MF,
) -> tuple[list[str], list[Project3MFNormalizationLoss]]:
    slots = [
        slot
        for slot in project.material_slots or []
        if slot.source == Project3MFSource.BAMBU_COMPATIBLE
    ]
    settings: list[str] = []
    losses: list[Project3MFNormalizationLoss] = []
    fields = (
        (
            "filament_colour",
            [slot.color for slot in slots],
            Project3MFNormalizationLoss.MATERIAL_COLORS,
        ),
        (
            "filament_type",
            [slot.material for slot in slots],
            Project3MFNormalizationLoss.MATERIAL_TYPES,
        ),
        (
            "filament_density",
            [
                str(slot.density_g_cm3)
                if slot.density_g_cm3 is not None
                else None
                for slot in slots
            ],
            Project3MFNormalizationLoss.MATERIAL_DENSITIES,
        ),
        (
            "filament_diameter",
            [
                str(slot.diameter_mm) if slot.diameter_mm is not None else None
                for slot in slots
            ],
            Project3MFNormalizationLoss.MATERIAL_DIAMETERS,
        ),
    )
    for field, values, loss in fields:
        if not any(value is not None for value in values):
            continue
        if any(
            value is None
            or "\x00" in value
            or (field == "filament_colour" and len(value) != 7)
            for value in values
        ):
            losses.append(loss)
            continue
        if field in ("filament_colour", "filament_type"):
            escaped = [
                '"'
                + value.replace("\\", "\\\\")
                .replace('"', '\\"')
                .replace("\n", "\\n")
                .replace("\r", "\\r")
                + '"'
                for value in values
                if value is not None
            ]
            settings.append(f"; {field} = {';'.join(escaped)}")
        else:
            settings.append(
                f"; {field} = {','.join(value for value in values if value is not None)}"
            )
    return settings, losses


def prusa_print_settings(project: Project3MF) -> list[str]:
    options = project.print_settings
    if options is None:
        return []
    fields = (
        ("layer_height", options.layer_height_mm),
        ("first_layer_height", options.first_layer_height_mm),
        ("perimeters", options.perimeters),
        ("top_solid_layers", options.top_solid_layers),
        ("bottom_solid_layers", options.bottom_solid_layers),
        ("top_solid_min_thickness", options.top_solid_min_thickness_mm),
        ("bottom_solid_min_thickness", options.bottom_solid_min_thickness_mm),
        ("perimeter_generator", options.perimeter_generator),
    )
    result = [
        f"; {key} = {value}" for key, value in fields if value is not None
    ]
    if options.fill_density_percent is not None:
        result.append(f"; fill_density = {options.fill_density_percent}%")
    return result


BAMBU_PROJECT_TO_PRUSA = {
    "printable_area": "bed_shape",
    "filament_colour": "filament_colour",
    "filament_type": "filament_type",
    "filament_density": "filament_density",
    "filament_diameter": "filament_diameter",
    "layer_height": "layer_height",
    "initial_layer_print_height": "first_layer_height",
    "wall_loops": "perimeters",
    "top_shell_layers": "top_solid_layers",
    "bottom_shell_layers": "bottom_solid_layers",
    "top_shell_thickness": "top_solid_min_thickness",
    "bottom_shell_thickness": "bottom_solid_min_thickness",
    "sparse_infill_density": "fill_density",
    "wall_generator": "perimeter_generator",
}


def unconverted_project_settings(
    project: Project3MF,
    bed_shape: list[tuple[float, float]] | None,
    config_lines: list[str],
) -> list[str]:
    emitted = {
        line.removeprefix("; ").split(" = ", 1)[0] for line in config_lines
    }
    if bed_shape:
        emitted.add("bed_shape")
    source_keys = project.project_setting_keys or []
    mapping = dict(BAMBU_PROJECT_TO_PRUSA)
    if "printable_area" not in source_keys:
        mapping["bed_shape"] = "bed_shape"
    return [
        key
        for key in source_keys
        if key not in mapping or mapping[key] not in emitted
    ]


def write_prusa_settings(
    archive: ZipFile,
    bed_shape: list[tuple[float, float]] | None,
    config_lines: list[str],
) -> None:
    if bed_shape:
        points = ",".join(f"{x}x{y}" for x, y in bed_shape)
        config_lines.insert(0, f"; bed_shape = {points}")
    if config_lines:
        archive.writestr(
            "Metadata/Slic3r_PE.config",
            "\n" + "\n".join(config_lines) + "\n",
        )


def normalization_metadata_losses(
    project: Project3MF,
) -> list[Project3MFMetadataLoss]:
    losses: list[Project3MFMetadataLoss] = []
    for obj in project.objects:
        for metadata in obj.slicer_metadata:
            if metadata.source != Project3MFSource.BAMBU_COMPATIBLE:
                continue
            if metadata.other_metadata_keys:
                losses.append(
                    Project3MFMetadataLoss(
                        model_path=obj.model_path,
                        object_id=obj.object_id,
                        keys=metadata.other_metadata_keys,
                    )
                )
            for index, part in enumerate(metadata.parts):
                keys = list(part.other_metadata_keys)
                if part.volume_matrix is not None:
                    keys.append("matrix")
                if keys:
                    losses.append(
                        Project3MFMetadataLoss(
                            model_path=obj.model_path,
                            object_id=obj.object_id,
                            part_index=index,
                            part_id=part.part_id,
                            keys=sorted(keys),
                        )
                    )
    return losses


def unreferenced_objects(project: Project3MF) -> list[Project3MFObject]:
    objects = {(obj.model_path, obj.object_id): obj for obj in project.objects}
    pending = [
        (instance.model_path, instance.object_id)
        for instance in project.instances
    ]
    visited: set[tuple[str, int]] = set()
    while pending:
        key = pending.pop()
        if key in visited:
            continue
        visited.add(key)
        pending.extend(
            (item.model_path, item.object_id)
            for item in objects[key].components
        )
    return [
        obj
        for obj in project.objects
        if (obj.model_path, obj.object_id) not in visited
    ]


def normalization_losses(
    project: Project3MF,
    translations: list[tuple[float, float]] | None,
    *,
    metadata_losses: list[Project3MFMetadataLoss] | None = None,
    omitted_objects: list[Project3MFObject] | None = None,
    project_setting_losses: list[str] | None = None,
) -> list[Project3MFNormalizationLoss]:
    if metadata_losses is None:
        metadata_losses = normalization_metadata_losses(project)
    if omitted_objects is None:
        omitted_objects = unreferenced_objects(project)
    losses = [Project3MFNormalizationLoss.SOURCE_METADATA]
    if project_setting_losses:
        losses.append(Project3MFNormalizationLoss.PROJECT_SETTINGS)
    if omitted_objects:
        losses.append(Project3MFNormalizationLoss.UNREFERENCED_OBJECTS)
    if any(item.part_index is None for item in metadata_losses):
        losses.append(Project3MFNormalizationLoss.OBJECT_METADATA)
    if any(item.part_index is not None for item in metadata_losses):
        losses.append(Project3MFNormalizationLoss.PART_METADATA)
    if project.plates and translations is None:
        losses.append(Project3MFNormalizationLoss.PLATES)
    if project.plates and any(plate.name for plate in project.plates):
        losses.append(Project3MFNormalizationLoss.PLATE_NAMES)
    if (
        project.color_groups
        or project.base_material_groups
        or any(
            slot.source != Project3MFSource.BAMBU_COMPATIBLE
            or slot.profile is not None
            or slot.manufacturer is not None
            or slot.filament_id is not None
            for slot in project.material_slots or []
        )
    ):
        losses.append(Project3MFNormalizationLoss.MATERIALS)
    losses.extend(
        loss
        for available, loss in (
            (project.previews, Project3MFNormalizationLoss.PREVIEWS),
            (project.saved_estimates, Project3MFNormalizationLoss.ESTIMATES),
        )
        if available
    )
    return losses


def direct_mesh_part_ranges(
    project: Project3MF,
) -> dict[
    tuple[str, int], tuple[list[tuple[Project3MFPart, tuple[int, int]]], int]
]:
    direct_ranges: dict[
        tuple[str, int],
        tuple[list[tuple[Project3MFPart, tuple[int, int]]], int],
    ] = {}
    for obj in project.objects:
        if obj.components:
            continue
        for metadata in obj.slicer_metadata:
            if (
                metadata.source != Project3MFSource.BAMBU_COMPATIBLE
                or not metadata.parts
            ):
                continue
            ranges: list[tuple[int, int]] = []
            for part in metadata.parts:
                if part.first_triangle is None or part.last_triangle is None:
                    raise ValueError("Missing 3MF part triangle range")
                ranges.append((part.first_triangle, part.last_triangle))
            end = 0
            for first, last in sorted(ranges):
                if first != end or last < first:
                    raise ValueError(
                        "Overlapping or incomplete 3MF part triangle ranges"
                    )
                end = last + 1
            direct_ranges[(obj.model_path, obj.object_id)] = (
                list(zip(metadata.parts, ranges, strict=True)),
                end,
            )
    return direct_ranges


def normalization_part_lookup(
    project: Project3MF,
    direct_ranges: dict[
        tuple[str, int],
        tuple[list[tuple[Project3MFPart, tuple[int, int]]], int],
    ],
) -> dict[tuple[str, int, int | None], Project3MFPart]:
    references = [
        ref
        for ref in iter_3mf_bambu_part_references(project)
        if (ref.model_path, ref.object_id) not in direct_ranges
    ]
    if not references and not direct_ranges:
        raise ValueError(
            "Only Bambu projects with part metadata are currently supported"
        )
    if any(
        ref.status != Project3MFPartReferenceStatus.RESOLVED
        for ref in references
    ):
        raise ValueError("Cannot resolve Bambu part references")
    return {
        (ref.model_path, ref.object_id, ref.component_index): ref.part
        for ref in references
    }


@validate_call
def normalize_3mf_for_prusa(
    source: FilePath, *, output_file_path: Path
) -> Project3MFNormalizationResult:
    project = inspect_3mf_structure(source)
    if output_file_path.exists():
        raise FileExistsError(output_file_path)
    if output_file_path.suffix.lower() != ".3mf":
        raise ValueError("Output must be a 3MF file")
    objects = {(obj.model_path, obj.object_id): obj for obj in project.objects}
    direct_ranges = direct_mesh_part_ranges(project)
    part_lookup = normalization_part_lookup(project, direct_ranges)
    translations = prusa_plate_translations(project)
    bed_shape = (
        next(
            (
                printer.bed_shape_mm
                for printer in project.printers
                if printer.source == Project3MFSource.BAMBU_COMPATIBLE
            ),
            None,
        )
        if translations is not None
        else None
    )
    metadata_losses = normalization_metadata_losses(project)
    omitted_objects = unreferenced_objects(project)
    config_lines, material_losses = prusa_material_settings(project)
    config_lines.extend(prusa_print_settings(project))
    project_setting_losses = unconverted_project_settings(
        project, bed_shape, config_lines
    )
    losses = normalization_losses(
        project,
        translations,
        metadata_losses=metadata_losses,
        omitted_objects=omitted_objects,
        project_setting_losses=project_setting_losses,
    )
    losses.extend(material_losses)
    property_losses = {
        (obj.model_path, obj.object_id): Project3MFPropertyLoss(
            model_path=obj.model_path,
            object_id=obj.object_id,
            object_defaults=True,
        )
        for obj in project.objects
        if obj.property_group_id is not None or obj.property_index is not None
    }
    part_count = 0
    with TemporaryDirectory(dir=output_file_path.parent) as directory:
        staged = Path(directory) / "normalized.3mf"
        with (
            ZipFile(source) as original,
            ZipFile(staged, "w", ZIP_DEFLATED) as target,
        ):
            target.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="application/xml"/></Types>',
            )
            target.writestr(
                "_rels/.rels",
                '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="r1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
            )
            with (
                TemporaryFile() as build,
                TemporaryFile() as config,
                TemporaryFile() as model,
            ):
                model.write(
                    (
                        f'<?xml version="1.0"?><model xmlns="{CORE_NAMESPACE}" xmlns:slic3rpe="{PRUSA_NAMESPACE}" unit={quoteattr(project.unit.value)}><metadata name="slic3rpe:Version3mf">1</metadata><resources>'
                    ).encode()
                )
                config.write(b"<config>")
                for output_id, instance in enumerate(project.instances, 1):
                    root = objects[(instance.model_path, instance.object_id)]
                    if not instance.printable or not instance.placed_objects:
                        raise ValueError(
                            "Normalization requires printable build items with meshes"
                        )
                    model.write(
                        f'<object id="{output_id}" type="model"><mesh><vertices>'.encode()
                    )
                    write_prusa_object_metadata(config, root, output_id)
                    vertex_offset = 0
                    triangle_offset = 0
                    with (
                        TemporaryFile() as vertices,
                        TemporaryFile() as triangles,
                    ):
                        for placement in instance.placed_objects:
                            direct, expected = direct_ranges.get(
                                (root.model_path, root.object_id), ([], 0)
                            )
                            for direct_part, triangle_range in [*direct] or [
                                (None, None)
                            ]:
                                vertex_count, triangle_count = write_prusa_part(
                                    original,
                                    objects,
                                    part_lookup,
                                    project,
                                    root,
                                    placement,
                                    vertices,
                                    triangles,
                                    config,
                                    vertex_offset,
                                    triangle_offset,
                                    property_losses,
                                    direct_part,
                                    triangle_range,
                                    expected or None,
                                )
                                vertex_offset += vertex_count
                                triangle_offset += triangle_count
                                part_count += 1
                        vertices.seek(0)
                        copyfileobj(vertices, model)
                        model.write(b"</vertices><triangles>")
                        triangles.seek(0)
                        copyfileobj(triangles, model)
                    model.write(b"</triangles></mesh></object>")
                    config.write(b"</object>")
                    transform = list(instance.transform.values)
                    if translations is not None:
                        dx, dy = translations[output_id - 1]
                        transform[9] += dx
                        transform[10] += dy
                    transform_values = " ".join(map(str, transform))
                    build.write(
                        f'<item objectid="{output_id}" transform={quoteattr(transform_values)}/>'.encode()
                    )
                model.write(b"</resources><build>")
                build.seek(0)
                copyfileobj(build, model)
                model.write(b"</build></model>")
                model.seek(0)
                with target.open("3D/3dmodel.model", "w") as output_model:
                    copyfileobj(model, output_model)
                config.write(b"</config>")
                config.seek(0)
                with target.open(
                    "Metadata/Slic3r_PE_model.config", "w"
                ) as metadata:
                    copyfileobj(config, metadata)
            write_prusa_settings(target, bed_shape, config_lines)
        link(staged, output_file_path)
    if property_losses:
        losses.append(Project3MFNormalizationLoss.VISUAL_PROPERTIES)
    return Project3MFNormalizationResult(
        output_file_path=output_file_path,
        object_count=len(project.instances),
        part_count=part_count,
        bed_shape_mm=bed_shape,
        losses=losses,
        metadata_losses=metadata_losses,
        property_losses=list(property_losses.values()),
        omitted_objects=omitted_objects,
        project_setting_losses=project_setting_losses,
    )
