from collections.abc import Iterator
from xml.parsers import expat
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFTriangleProperty,
)

__all__ = ["iter_3mf_triangle_properties"]

CORE_NAMESPACE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
PRUSA_NAMESPACE = "http://schemas.slic3r.org/3mf/2017/06"
MODEL_TAG = f"{CORE_NAMESPACE}}}model"
OBJECT_TAG = f"{CORE_NAMESPACE}}}object"
MESH_TAG = f"{CORE_NAMESPACE}}}mesh"
TRIANGLES_TAG = f"{CORE_NAMESPACE}}}triangles"
TRIANGLE_TAG = f"{CORE_NAMESPACE}}}triangle"
READ_CHUNK_SIZE = 64 * 1024


class TrianglePropertyReader:
    def __init__(
        self, model_path: str, object_ids: set[int], include_unassigned: bool
    ) -> None:
        self.model_path = model_path
        self.include_unassigned = include_unassigned
        self.object_ids = object_ids
        self.seen_ids: set[int] = set()
        self.elements: list[str] = []
        self.object_id: int | None = None
        self.triangle_index = 0
        self.properties: list[Project3MFTriangleProperty] = []

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        if not self.elements and tag != MODEL_TAG:
            raise ValueError("Invalid 3MF model namespace")
        self.elements.append(tag)
        if tag == OBJECT_TAG:
            self.object_id = int(attrs["id"])
            if (
                self.object_id not in self.object_ids
                or self.object_id in self.seen_ids
            ):
                raise ValueError("3MF model objects changed since inspection")
            self.seen_ids.add(self.object_id)
            self.triangle_index = 0
        if self.elements[-4:] != [
            OBJECT_TAG,
            MESH_TAG,
            TRIANGLES_TAG,
            TRIANGLE_TAG,
        ]:
            return
        if self.include_unassigned or any(
            key in attrs
            for key in (
                "pid",
                "p1",
                "p2",
                "p3",
                "paint_color",
                "paint_supports",
                "paint_seam",
                f"{PRUSA_NAMESPACE}}}mmu_segmentation",
                f"{PRUSA_NAMESPACE}}}custom_supports",
                f"{PRUSA_NAMESPACE}}}custom_seam",
                f"{PRUSA_NAMESPACE}}}fuzzy_skin",
            )
        ):
            self.properties.append(
                Project3MFTriangleProperty.model_validate(
                    {
                        "model_path": self.model_path,
                        "object_id": self.object_id,
                        "triangle_index": self.triangle_index,
                        "property_group_id": attrs.get("pid"),
                        "first_property_index": attrs.get("p1"),
                        "second_property_index": attrs.get("p2"),
                        "third_property_index": attrs.get("p3"),
                        "bambu_paint_color": attrs.get("paint_color"),
                        "bambu_paint_supports": attrs.get("paint_supports"),
                        "bambu_paint_seam": attrs.get("paint_seam"),
                        "prusa_mmu_segmentation": attrs.get(
                            f"{PRUSA_NAMESPACE}}}mmu_segmentation"
                        ),
                        "prusa_custom_supports": attrs.get(
                            f"{PRUSA_NAMESPACE}}}custom_supports"
                        ),
                        "prusa_custom_seam": attrs.get(
                            f"{PRUSA_NAMESPACE}}}custom_seam"
                        ),
                        "prusa_fuzzy_skin": attrs.get(
                            f"{PRUSA_NAMESPACE}}}fuzzy_skin"
                        ),
                    }
                )
            )
        self.triangle_index += 1

    def end(self, tag: str) -> None:
        if tag == OBJECT_TAG:
            self.object_id = None
        self.elements.pop()

    def doctype(
        self,
        name: str,
        system_id: str | None,
        public_id: str | None,
        internal: int,
    ) -> None:
        raise ValueError("DTD is not permitted in 3MF XML")


def iter_3mf_triangle_properties(
    project: Project3MF, model_path: str, *, include_unassigned: bool = False
) -> Iterator[Project3MFTriangleProperty]:
    object_ids = {
        obj.object_id for obj in project.objects if obj.model_path == model_path
    }
    if not object_ids and model_path != project.root_model_path:
        raise ValueError("Model does not belong to the inspected 3MF project")
    reader = TrianglePropertyReader(model_path, object_ids, include_unassigned)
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
                yield from reader.properties
                reader.properties.clear()
            parser.Parse(b"", True)
            if reader.seen_ids != reader.object_ids:
                raise ValueError("3MF model objects changed since inspection")
