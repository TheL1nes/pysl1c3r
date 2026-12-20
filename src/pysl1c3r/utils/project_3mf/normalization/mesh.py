from math import isfinite
from typing import BinaryIO
from xml.sax.saxutils import quoteattr

from pysl1c3r.schemas.engines.project_3mf import Project3MFTransform
from pysl1c3r.utils.project_3mf.normalization.paint import (
    reflect_paint,
    validate_paint,
)

__all__ = ["PrusaMeshWriter"]

CORE_NAMESPACE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
BAMBU_PAINT_ATTRIBUTES = {
    "paint_color": ("paint_color", 15),
    "paint_supports": ("slic3rpe:custom_supports", 2),
    "paint_seam": ("slic3rpe:custom_seam", 2),
    "paint_fuzzy_skin": ("slic3rpe:fuzzy_skin", 1),
}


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
        self.transform: tuple[
            float,
            float,
            float,
            float,
            float,
            float,
            float,
            float,
            float,
            float,
            float,
            float,
        ] = transform.values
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
        self.reverse_winding: bool = determinant < 0
        self.vertices = vertices
        self.triangles = triangles
        self.vertex_offset = vertex_offset
        self.vertex_count: int = 0
        self.triangle_count: int = 0
        self.mesh_triangle_count: int = 0
        self.triangle_range = triangle_range
        self.property_overrides: bool = False
        self.face_properties: bool = False
        self.elements: list[str] = []
        self.active: bool = False
        self.found: bool = False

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
            "face_property",
            *BAMBU_PAINT_ATTRIBUTES,
            *property_names,
        }:
            raise ValueError("Unsupported 3MF triangle properties")
        self.face_properties |= "face_property" in attrs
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
