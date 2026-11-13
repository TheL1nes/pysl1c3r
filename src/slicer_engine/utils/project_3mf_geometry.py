from array import array
from collections.abc import Iterator
from math import isfinite
from xml.parsers import expat
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFBoundingBox,
    Project3MFMeshBounds,
    Project3MFPlacedObject,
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

__all__ = ["iter_3mf_mesh_bounds"]

VERTICES_TAG = f"{CORE_NAMESPACE}}}vertices"
VERTEX_TAG = f"{CORE_NAMESPACE}}}vertex"
MAX_VERTICES_PER_MESH = 5_000_000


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


class MeshBoundsReader:
    def __init__(
        self,
        objects: set[int],
        targets: dict[int, list[MeshBoundsAccumulator]],
        max_vertices: int,
    ) -> None:
        self.objects = objects
        self.targets = targets
        self.max_vertices = max_vertices
        self.seen: set[int] = set()
        self.elements: list[str] = []
        self.object_id: int | None = None
        self.coordinates: array = array("d")
        self.used_vertices = bytearray()
        self.triangle_count = 0
        self.results: list[Project3MFMeshBounds] = []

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
            self.used_vertices = bytearray()
            self.triangle_count = 0
        if self.object_id is None or self.object_id not in self.targets:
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
        self.coordinates.extend(vertex)
        self.used_vertices.append(0)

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
        for index in indices:
            self.used_vertices[index] = 1
        self.triangle_count += 1

    def end(self, tag: str) -> None:
        if tag == OBJECT_TAG:
            if self.object_id is not None:
                targets = self.targets.get(self.object_id, [])
                for index, used in enumerate(self.used_vertices):
                    if used:
                        for target in targets:
                            target.add_vertex(self.coordinates, index)
                for target in targets:
                    target.triangle_count = self.triangle_count
                    self.results.append(target.result())
            self.object_id = None
            self.coordinates = array("d")
        self.elements.pop()

    def doctype(
        self,
        name: str,
        system_id: str | None,
        public_id: str | None,
        internal: int,
    ) -> None:
        raise ValueError("DTD is not permitted in 3MF XML")


def iter_3mf_mesh_bounds(
    project: Project3MF,
    model_path: str,
    *,
    max_vertices: int = MAX_VERTICES_PER_MESH,
) -> Iterator[Project3MFMeshBounds]:
    if max_vertices < 1:
        raise ValueError("max_vertices must be positive")
    object_ids = {
        obj.object_id for obj in project.objects if obj.model_path == model_path
    }
    if not object_ids and model_path != project.root_model_path:
        raise ValueError("Model does not belong to the inspected 3MF project")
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
    reader = MeshBoundsReader(object_ids, targets, max_vertices)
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
