from collections import Counter, defaultdict
from collections.abc import Iterator

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFComponent,
    Project3MFPartReference,
    Project3MFPartReferenceStatus,
    Project3MFSource,
)

__all__ = ["iter_3mf_bambu_part_references"]


def iter_3mf_bambu_part_references(
    project: Project3MF,
) -> Iterator[Project3MFPartReference]:
    for obj in project.objects:
        components: dict[int, list[tuple[int, Project3MFComponent]]] = (
            defaultdict(list)
        )
        for index, component in enumerate(obj.components):
            components[component.object_id].append((index, component))
        for metadata in obj.slicer_metadata:
            if metadata.source != Project3MFSource.BAMBU_COMPATIBLE:
                continue
            part_ids = Counter(part.part_id for part in metadata.parts)
            for index, part in enumerate(metadata.parts):
                matching = (
                    components.get(part.part_id, [])
                    if part.part_id is not None
                    else []
                )
                if part.part_id is None:
                    status = Project3MFPartReferenceStatus.MISSING_ID
                elif not matching:
                    status = Project3MFPartReferenceStatus.MISSING_COMPONENT
                elif len(matching) > 1 or part_ids[part.part_id] > 1:
                    status = Project3MFPartReferenceStatus.AMBIGUOUS
                else:
                    status = Project3MFPartReferenceStatus.RESOLVED
                yield Project3MFPartReference(
                    model_path=obj.model_path,
                    object_id=obj.object_id,
                    part_index=index,
                    part=part,
                    status=status,
                    component_index=matching[0][0]
                    if status == Project3MFPartReferenceStatus.RESOLVED
                    else None,
                    component=matching[0][1]
                    if status == Project3MFPartReferenceStatus.RESOLVED
                    else None,
                )
