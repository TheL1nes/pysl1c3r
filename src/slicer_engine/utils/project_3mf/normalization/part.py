from typing import BinaryIO, NamedTuple
from xml.parsers import expat
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFObject,
    Project3MFPart,
    Project3MFPlacedObject,
    Project3MFPropertyLoss,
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

__all__ = ["write_normalized_part"]

READ_CHUNK_SIZE = 64 * 1024


class NormalizedPart(NamedTuple):
    vertices: int
    triangles: int
    metadata: Project3MFPart | None
    property_losses: list[Project3MFPropertyLoss]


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
    if writer.property_overrides or defaults:
        losses.append(
            Project3MFPropertyLoss(
                model_path=current.model_path,
                object_id=current.object_id,
                object_defaults=defaults,
                triangle_overrides=writer.property_overrides,
            )
        )
    return NormalizedPart(
        writer.vertex_count, writer.triangle_count, part, losses
    )
