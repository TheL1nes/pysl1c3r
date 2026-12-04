from typing import BinaryIO, NamedTuple
from xml.parsers import expat
from xml.sax.saxutils import quoteattr
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFObject,
    Project3MFPart,
    Project3MFPlacedObject,
    Project3MFPropertyLoss,
    Project3MFSource,
    Project3MFTransform,
    Project3MFUnit,
)
from slicer_engine.utils.project_3mf.normalization.mesh import PrusaMeshWriter
from slicer_engine.utils.project_3mf.normalization.parts import (
    resolve_bambu_parts,
)
from slicer_engine.utils.project_3mf.placement import (
    compose_transforms,
    transform_between_units,
)
from slicer_engine.utils.project_3mf.xml import MODEL_XML_SIZE_LIMIT

__all__ = ["write_normalized_part", "write_volume_metadata"]

READ_CHUNK_SIZE = 64 * 1024
ROLES = {
    "normal_part": "ModelPart",
    "negative_part": "NegativeVolume",
    "modifier_part": "ParameterModifier",
    "support_enforcer": "SupportEnforcer",
    "support_blocker": "SupportBlocker",
}


class NormalizedPart(NamedTuple):
    vertices: int
    triangles: int
    metadata: Project3MFPart | None
    property_losses: list[Project3MFPropertyLoss]


def write_volume_metadata(
    config: BinaryIO,
    root: Project3MFObject,
    part: NormalizedPart,
    triangle_offset: int,
) -> None:
    kind = part.metadata.kind if part.metadata else "normal_part"
    if kind not in ROLES:
        raise ValueError(f"Unsupported Bambu part type: {kind}")
    config.write(
        f'<volume firstid="{triangle_offset}" lastid="{triangle_offset + part.triangles - 1}"><metadata type="volume" key="volume_type" value={quoteattr(ROLES[kind])}/>'.encode()
    )
    if part.metadata and part.metadata.name:
        config.write(
            f'<metadata type="volume" key="name" value={quoteattr(part.metadata.name)}/>'.encode()
        )
    extruder = part.metadata.declared_extruder if part.metadata else None
    if extruder is None:
        extruder = next(
            (
                item.declared_extruder
                for item in root.slicer_metadata
                if item.source == Project3MFSource.BAMBU_COMPATIBLE
                and item.declared_extruder is not None
            ),
            None,
        )
    if extruder is not None:
        config.write(
            f'<metadata type="volume" key="extruder" value="{extruder}"/>'.encode()
        )
    config.write(b"</volume>")


def write_normalized_part(
    archive: ZipFile,
    objects: dict[tuple[str, int], Project3MFObject],
    root: Project3MFObject,
    placement: Project3MFPlacedObject,
    output_unit: Project3MFUnit,
    vertices: BinaryIO,
    triangles: BinaryIO,
    vertex_offset: int,
    direct_part: Project3MFPart | None = None,
    triangle_range: tuple[int, int] | None = None,
    expected_triangles: int | None = None,
) -> NormalizedPart:
    current = root
    transform = transform_between_units(
        Project3MFTransform(), root.unit, output_unit
    )
    part = direct_part
    losses = []
    for component_index in placement.component_indices:
        if (
            current.property_group_id is not None
            or current.property_index is not None
        ):
            losses.append(
                Project3MFPropertyLoss(
                    model_path=current.model_path,
                    object_id=current.object_id,
                    object_defaults=True,
                )
            )
        parts = resolve_bambu_parts(current)
        candidate = parts.get(component_index)
        if part is not None and candidate is not None:
            raise ValueError("Nested Bambu part assignments are ambiguous")
        if candidate is not None:
            part = candidate
        component = current.components[component_index]
        child = objects[(component.model_path, component.object_id)]
        transform = compose_transforms(
            transform_between_units(
                component.transform, child.unit, current.unit
            ),
            transform,
        )
        current = child
    if (current.model_path, current.object_id) != (
        placement.model_path,
        placement.object_id,
    ):
        raise ValueError("3MF placement does not match its component path")
    if placement.component_indices and part is None:
        raise ValueError("3MF component has no Bambu part assignment")
    if archive.getinfo(current.model_path).file_size > MODEL_XML_SIZE_LIMIT:
        raise ValueError("3MF model XML exceeds size limit")
    writer = PrusaMeshWriter(
        current.object_id,
        transform,
        vertices,
        triangles,
        vertex_offset,
        triangle_range,
    )
    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartElementHandler = writer.start
    parser.EndElementHandler = writer.end
    parser.StartDoctypeDeclHandler = writer.doctype
    with archive.open(current.model_path) as source:
        while chunk := source.read(READ_CHUNK_SIZE):
            parser.Parse(chunk, False)
        parser.Parse(b"", True)
    writer.validate(expected_triangles)
    defaults = (
        current.property_group_id is not None
        or current.property_index is not None
    )
    if writer.property_overrides or writer.face_properties or defaults:
        losses.append(
            Project3MFPropertyLoss(
                model_path=current.model_path,
                object_id=current.object_id,
                object_defaults=defaults,
                triangle_overrides=writer.property_overrides,
                face_properties=writer.face_properties,
            )
        )
    return NormalizedPart(
        writer.vertex_count, writer.triangle_count, part, losses
    )
