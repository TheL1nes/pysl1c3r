from math import hypot, isqrt

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFPlateReferenceStatus,
    Project3MFSource,
)
from slicer_engine.utils.project_3mf.placement import UNIT_IN_MM

__all__ = ["prusa_plate_translations"]

MAX_PRUSA_PLATES = 9
BAMBU_PLATE_GAP_FACTOR = 0.2
PRUSA_MAX_PLATE_GAP_MM = 100.0
PRUSA_PLATE_GAP_FACTOR = 0.3


def prusa_plate_translations(project: Project3MF) -> list[tuple[float, float]]:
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
    if not plates or len(plates) > MAX_PRUSA_PLATES:
        raise ValueError("Cannot map an unsupported number of plates")
    if sorted(plate.plate_id for plate in plates) != list(
        range(1, len(plates) + 1)
    ) or any(not plate.instances for plate in plates):
        raise ValueError("Cannot map empty or nonconsecutive plates")
    plate_indices = resolved_plate_indices(project)
    if len(plates) == 1:
        return [(0.0, 0.0)] * len(project.instances)
    if not shape:
        raise ValueError("Cannot map plates without a supported bed shape")
    width = max(x for x, _ in shape) - min(x for x, _ in shape)
    height = max(y for _, y in shape) - min(y for _, y in shape)
    if any(size <= 0 or size != int(size) for size in (width, height)):
        raise ValueError("Cannot map plates with an unsupported bed size")
    cols = isqrt(len(plates) - 1) + 1
    gap = min(
        PRUSA_MAX_PLATE_GAP_MM, hypot(width, height) * PRUSA_PLATE_GAP_FACTOR
    )
    translations = [(0.0, 0.0)] * len(project.instances)
    scale = UNIT_IN_MM[project.unit]
    for plate, indices in zip(plates, plate_indices, strict=True):
        index = plate.plate_id - 1
        row, col = divmod(index, cols)
        side = isqrt(index)
        offset = index + 1 - side * side
        prusa_col, prusa_row = (
            (side, offset - 1) if offset <= side else (offset - side - 1, side)
        )
        dx = (
            prusa_col * (width + gap)
            - col * width * (1 + BAMBU_PLATE_GAP_FACTOR)
        ) / scale
        dy = (
            prusa_row * (height + gap)
            + row * height * (1 + BAMBU_PLATE_GAP_FACTOR)
        ) / scale
        for index in indices:
            translations[index] = (dx, dy)
    return translations


def resolved_plate_indices(project: Project3MF) -> list[list[int]]:
    plate_indices: list[list[int]] = []
    for plate in project.plates or []:
        indices = []
        for ref in plate.instances:
            if (
                ref.status != Project3MFPlateReferenceStatus.RESOLVED
                or ref.build_item_index is None
            ):
                raise ValueError("Cannot map unresolved plate instances")
            indices.append(ref.build_item_index)
        plate_indices.append(indices)
    if sorted(index for indices in plate_indices for index in indices) != list(
        range(len(project.instances))
    ):
        raise ValueError("Plate instances do not match build items")
    return plate_indices
