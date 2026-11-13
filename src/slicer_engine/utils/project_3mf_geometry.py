from array import array
from collections.abc import Iterator
from math import isfinite
from xml.parsers import expat
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFBoundingBox,
    Project3MFMeshBounds,
    Project3MFPart,
    Project3MFPartBounds,
    Project3MFPartBoundsStatus,
    Project3MFPlacedObject,
    Project3MFSource,
)
from slicer_engine.utils.project_3mf import UNIT_IN_MM
from slicer_engine.utils.project_3mf_triangles import (
    CORE_NAMESPACE,
    MESH_TAG,
    MODEL_TAG,
    OBJECT_TAG,
    READ_CHUNK_SIZE,
    TRIANGLE_TAG,
    TRIANGLES_TAG,
)

__all__ = ["iter_3mf_mesh_bounds", "iter_3mf_prusa_part_bounds"]

VERTICES_TAG = f"{CORE_NAMESPACE}}}vertices"
VERTEX_TAG = f"{CORE_NAMESPACE}}}vertex"
MAX_VERTICES_PER_MESH = 5_000_000
MAX_PART_BITMAP_BYTES = 64 * 1024 * 1024


class MeshBoundsAccumulator:
    def __init__(
        self,
        placed: Project3MFPlacedObject,
        instance_index: int,
        placed_index: int,
        unit_in_mm: float,
    ) -> None:
        self.placed = placed
        self.instance_index = instance_index
        self.placed_index = placed_index
        self.unit_in_mm = unit_in_mm
        self.minimum = [float("inf")] * 3
        self.maximum = [float("-inf")] * 3
        self.triangle_count = 0

    def add_vertex(self, coordinates: array, index: int) -> None:
        transform = self.placed.transform.values
        x, y, z = coordinates[index * 3 : index * 3 + 3]
        for column in range(3):
            value = (
                x * transform[column]
                + y * transform[3 + column]
                + z * transform[6 + column]
                + transform[9 + column]
            ) * self.unit_in_mm
            if not isfinite(value):
                raise ValueError("3MF transformed coordinate is not finite")
            self.minimum[column] = min(self.minimum[column], value)
            self.maximum[column] = max(self.maximum[column], value)

    def result(self) -> Project3MFMeshBounds:
        bounds = None
        if self.triangle_count:
            bounds = Project3MFBoundingBox.model_validate(
                {
                    "min_mm": self.minimum,
                    "max_mm": self.maximum,
                    "size_mm": [
                        high - low
                        for low, high in zip(
                            self.minimum, self.maximum, strict=True
                        )
                    ],
                }
            )
        return Project3MFMeshBounds(
            model_path=self.placed.model_path,
            object_id=self.placed.object_id,
            instance_index=self.instance_index,
            placed_index=self.placed_index,
            triangle_count=self.triangle_count,
            bounds=bounds,
        )


class MeshBoundsGroup:
    def __init__(
        self,
        targets: list[MeshBoundsAccumulator],
        part_index: int | None = None,
        part: Project3MFPart | None = None,
    ) -> None:
        self.targets = targets
        self.part_index = part_index
        self.part = part
        self.used_vertices = bytearray()
        self.triangle_count = 0
        if (
            part is not None
            and part.first_triangle is not None
            and part.last_triangle is not None
            and part.first_triangle > part.last_triangle
        ):
            raise ValueError("Invalid 3MF part triangle range")

    def matches(self, triangle_index: int) -> bool:
        if self.part is None:
            return True
        first, last = self.part.first_triangle, self.part.last_triangle
        return (
            first is not None
            and last is not None
            and first <= triangle_index <= last
        )

    def has_range(self) -> bool:
        return self.part is None or (
            self.part.first_triangle is not None
            and self.part.last_triangle is not None
        )


class MeshBoundsReader:
    def __init__(
        self,
        objects: set[int],
        groups: dict[int, list[MeshBoundsGroup]],
        max_vertices: int,
    ) -> None:
        self.objects = objects
        self.groups = groups
        self.max_vertices = max_vertices
        self.seen: set[int] = set()
        self.elements: list[str] = []
        self.object_id: int | None = None
        self.coordinates: array = array("d")
        self.triangle_index = 0
        self.results: list[MeshBoundsGroup] = []

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        if not self.elements and tag != MODEL_TAG:
            raise ValueError("Invalid 3MF model namespace")
        self.elements.append(tag)
        if tag == OBJECT_TAG:
            self.object_id = int(attrs["id"])
            if (
                self.object_id not in self.objects
                or self.object_id in self.seen
            ):
                raise ValueError("3MF model objects changed since inspection")
            self.seen.add(self.object_id)
            self.coordinates = array("d")
            self.triangle_index = 0
        if self.object_id is None or self.object_id not in self.groups:
            return
        if self.elements[-4:] == [
            OBJECT_TAG,
            MESH_TAG,
            VERTICES_TAG,
            VERTEX_TAG,
        ]:
            self.add_vertex(attrs)
        elif self.elements[-4:] == [
            OBJECT_TAG,
            MESH_TAG,
            TRIANGLES_TAG,
            TRIANGLE_TAG,
        ]:
            self.add_triangle(attrs)

    def add_vertex(self, attrs: dict[str, str]) -> None:
        if len(self.coordinates) // 3 >= self.max_vertices:
            raise ValueError("3MF mesh vertex limit exceeded")
        try:
            vertex = tuple(float(attrs[axis]) for axis in ("x", "y", "z"))
        except (KeyError, ValueError) as exc:
            raise ValueError("Invalid 3MF vertex coordinates") from exc
        if not all(isfinite(value) for value in vertex):
            raise ValueError("3MF vertex coordinate is not finite")
        groups = (
            self.groups[self.object_id] if self.object_id is not None else []
        )
        vertex_count = len(self.coordinates) // 3
        if vertex_count % 8 == 0:
            measurable = [group for group in groups if group.has_range()]
            if (vertex_count // 8 + 1) * len(
                measurable
            ) > MAX_PART_BITMAP_BYTES:
                raise ValueError("3MF part bitmap memory limit exceeded")
            for group in measurable:
                group.used_vertices.append(0)
        self.coordinates.extend(vertex)

    def add_triangle(self, attrs: dict[str, str]) -> None:
        try:
            indices = (int(attrs["v1"]), int(attrs["v2"]), int(attrs["v3"]))
        except (KeyError, ValueError) as exc:
            raise ValueError("Invalid 3MF triangle vertex index") from exc
        if any(
            index < 0 or index >= len(self.coordinates) // 3
            for index in indices
        ):
            raise ValueError("Invalid 3MF triangle vertex index")
        groups = (
            self.groups[self.object_id] if self.object_id is not None else []
        )
        for group in groups:
            if group.matches(self.triangle_index):
                for index in indices:
                    group.used_vertices[index // 8] |= 1 << (index % 8)
                group.triangle_count += 1
        self.triangle_index += 1

    def end(self, tag: str) -> None:
        if tag == OBJECT_TAG:
            if self.object_id is not None:
                for group in self.groups.get(self.object_id, []):
                    self.finish_group(group)
            self.object_id = None
            self.coordinates = array("d")
        self.elements.pop()

    def finish_group(self, group: MeshBoundsGroup) -> None:
        if group.part is not None and group.has_range():
            last = group.part.last_triangle
            if last is not None and last >= self.triangle_index:
                raise ValueError("3MF part triangle range exceeds mesh")
        for byte_index, bits in enumerate(group.used_vertices):
            for bit in range(8):
                if bits & (1 << bit):
                    index = byte_index * 8 + bit
                    for target in group.targets:
                        target.add_vertex(self.coordinates, index)
        for target in group.targets:
            target.triangle_count = group.triangle_count
        self.results.append(group)

    def doctype(
        self,
        name: str,
        system_id: str | None,
        public_id: str | None,
        internal: int,
    ) -> None:
        raise ValueError("DTD is not permitted in 3MF XML")


def iter_mesh_groups(
    project: Project3MF,
    model_path: str,
    groups: dict[int, list[MeshBoundsGroup]],
    max_vertices: int,
) -> Iterator[MeshBoundsGroup]:
    if max_vertices < 1:
        raise ValueError("max_vertices must be positive")
    object_ids = {
        obj.object_id for obj in project.objects if obj.model_path == model_path
    }
    if not object_ids and model_path != project.root_model_path:
        raise ValueError("Model does not belong to the inspected 3MF project")
    reader = MeshBoundsReader(object_ids, groups, max_vertices)
    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartElementHandler = reader.start
    parser.EndElementHandler = reader.end
    parser.StartDoctypeDeclHandler = reader.doctype
    with ZipFile(project.file_path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("3MF archive contains duplicate paths")
        with archive.open(model_path) as stream:
            while chunk := stream.read(READ_CHUNK_SIZE):
                parser.Parse(chunk, False)
                yield from reader.results
                reader.results.clear()
            parser.Parse(b"", True)
            if reader.seen != reader.objects:
                raise ValueError("3MF model objects changed since inspection")


def mesh_targets(
    project: Project3MF, model_path: str
) -> dict[int, list[MeshBoundsAccumulator]]:
    targets: dict[int, list[MeshBoundsAccumulator]] = {}
    for instance_index, instance in enumerate(project.instances):
        for placed_index, placed in enumerate(instance.placed_objects):
            if placed.model_path == model_path:
                targets.setdefault(placed.object_id, []).append(
                    MeshBoundsAccumulator(
                        placed,
                        instance_index,
                        placed_index,
                        UNIT_IN_MM[project.unit],
                    )
                )
    return targets


def iter_3mf_mesh_bounds(
    project: Project3MF,
    model_path: str,
    *,
    max_vertices: int = MAX_VERTICES_PER_MESH,
) -> Iterator[Project3MFMeshBounds]:
    groups = {
        key: [MeshBoundsGroup(targets)]
        for key, targets in mesh_targets(project, model_path).items()
    }
    for group in iter_mesh_groups(project, model_path, groups, max_vertices):
        for target in group.targets:
            yield target.result()


def iter_3mf_prusa_part_bounds(
    project: Project3MF,
    model_path: str,
    *,
    max_vertices: int = MAX_VERTICES_PER_MESH,
) -> Iterator[Project3MFPartBounds]:
    targets = mesh_targets(project, model_path)
    groups: dict[int, list[MeshBoundsGroup]] = {}
    for obj in project.objects:
        if obj.model_path != model_path or obj.object_id not in targets:
            continue
        for metadata in obj.slicer_metadata:
            if metadata.source == Project3MFSource.PRUSA:
                groups[obj.object_id] = [
                    MeshBoundsGroup(
                        [
                            MeshBoundsAccumulator(
                                target.placed,
                                target.instance_index,
                                target.placed_index,
                                target.unit_in_mm,
                            )
                            for target in targets[obj.object_id]
                        ],
                        index,
                        part,
                    )
                    for index, part in enumerate(metadata.parts)
                ]
    for group in iter_mesh_groups(project, model_path, groups, max_vertices):
        status = (
            Project3MFPartBoundsStatus.MEASURED
            if group.has_range()
            else Project3MFPartBoundsStatus.MISSING_RANGE
        )
        for target in group.targets:
            mesh = target.result()
            yield Project3MFPartBounds.model_validate(
                {
                    "model_path": mesh.model_path,
                    "object_id": mesh.object_id,
                    "instance_index": mesh.instance_index,
                    "placed_index": mesh.placed_index,
                    "part_index": group.part_index,
                    "part": group.part,
                    "status": status,
                    "triangle_count": mesh.triangle_count
                    if group.has_range()
                    else None,
                    "bounds": mesh.bounds,
                }
            )
