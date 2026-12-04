from xml.etree import ElementTree

from slicer_engine.utils.project_3mf.paint.model import TrianglePatch
from slicer_engine.utils.project_3mf.xml import CORE_NAMESPACE

__all__ = ["ColorProperties"]

MATERIAL_NAMESPACE = (
    "http://schemas.microsoft.com/3dmanufacturing/material/2015/02"
)
COLOR_GROUP = f"{{{MATERIAL_NAMESPACE}}}colorgroup"
MULTIPROPERTIES = f"{{{MATERIAL_NAMESPACE}}}multiproperties"
MULTI = f"{{{MATERIAL_NAMESPACE}}}multi"


class ColorProperties:
    def __init__(
        self, model: ElementTree.Element, resource_ids: set[int]
    ) -> None:
        resources = model.find(f"{{{CORE_NAMESPACE}}}resources")
        if resources is None:
            raise ValueError("3MF model has no resources")
        self.groups = {
            element.attrib["id"]: element
            for element in resources
            if "id" in element.attrib
        }
        self.next_id = max(resource_ids, default=0) + 1
        self.created: list[ElementTree.Element] = []
        self.palette: ElementTree.Element | None = None
        self.colors: dict[str, int] = {}
        self.combinations: dict[
            tuple[tuple[str, ...], tuple[str, ...]],
            tuple[ElementTree.Element, dict[tuple[int, ...], int]],
        ] = {}

    def allocate(self) -> str:
        if self.next_id > 2**31 - 1:
            raise ValueError("3MF resource ID limit exceeded")
        result = str(self.next_id)
        self.next_id += 1
        return result

    def color(self, value: str) -> tuple[str, int]:
        if self.palette is None:
            self.palette = ElementTree.Element(
                COLOR_GROUP, {"id": self.allocate()}
            )
            self.created.append(self.palette)
        value = value.upper()
        if value not in self.colors:
            self.colors[value] = len(self.colors)
            ElementTree.SubElement(
                self.palette, f"{{{MATERIAL_NAMESPACE}}}color", {"color": value}
            )
        return self.palette.attrib["id"], self.colors[value]

    def layers(
        self, patch: TrianglePatch
    ) -> tuple[list[str], list[list[int]], list[str]]:
        if patch.object_pid is None or patch.object_pindex is None:
            raise ValueError("Object has no explicit default 3MF property")
        group_id = patch.attributes.get("pid", patch.object_pid)
        first = patch.attributes.get("p1", patch.object_pindex)
        if (
            "pid" in patch.attributes
            and "p1" not in patch.attributes
            and group_id != patch.object_pid
        ):
            raise ValueError("Ambiguous inherited 3MF property index")
        group = self.groups.get(group_id)
        if group is None:
            raise ValueError("3MF property group is missing")
        indices = [
            int(patch.attributes.get("p1", first)),
            int(patch.attributes.get("p2", patch.attributes.get("p1", first))),
            int(patch.attributes.get("p3", patch.attributes.get("p1", first))),
        ]
        if group.tag != MULTIPROPERTIES:
            if any(index < 0 or index >= len(group) for index in indices):
                raise ValueError("3MF property index is out of range")
            return [group_id], [[index] for index in indices], []
        return self.multi_layers(group, indices)

    def multi_layers(
        self, group: ElementTree.Element, indices: list[int]
    ) -> tuple[list[str], list[list[int]], list[str]]:
        if set(group.attrib) - {"id", "pids", "blendmethods"}:
            raise ValueError("Unsupported 3MF multiproperty metadata")
        group_ids = group.attrib["pids"].split()
        if not group_ids or any(
            group_id not in self.groups for group_id in group_ids
        ):
            raise ValueError("3MF multiproperty references a missing group")
        if any(
            self.groups[group_id].tag == MULTIPROPERTIES
            for group_id in group_ids
        ):
            raise ValueError("Nested 3MF multiproperties are not supported")
        blending = group.get("blendmethods", "").split()
        rows = list(group.findall(MULTI))
        if any(index < 0 or index >= len(rows) for index in indices):
            raise ValueError("3MF property index is out of range")
        values = []
        for index in indices:
            if set(rows[index].attrib) - {"pindices"}:
                raise ValueError("Unsupported 3MF multiproperty metadata")
            if "pindices" not in rows[index].attrib:
                raise ValueError("3MF multiproperty indices are missing")
            row = [
                int(value) for value in rows[index].attrib["pindices"].split()
            ]
            row = (row + [0] * len(group_ids))[: len(group_ids)]
            if any(
                value < 0 or value >= len(self.groups[group_id])
                for group_id, value in zip(group_ids, row, strict=True)
            ):
                raise ValueError("3MF multiproperty index is out of range")
            values.append(row)
        return group_ids, values, blending

    def apply(self, patch: TrianglePatch) -> dict[str, str]:
        assert patch.edit.color is not None
        if (
            patch.edit.color.color is None
            and patch.object_pid is None
            and patch.object_pindex is None
            and not any(
                key in patch.attributes for key in ("pid", "p1", "p2", "p3")
            )
        ):
            return patch.attributes.copy()
        group_ids, indices, blending = self.layers(patch)
        self.update_layers(group_ids, indices, blending, patch.edit.color.color)
        attrs = patch.attributes.copy()
        if not group_ids:
            for key in ("pid", "p1", "p2", "p3"):
                attrs.pop(key, None)
            return attrs
        if len(group_ids) == 1:
            attrs["pid"] = group_ids[0]
            for key, row in zip(("p1", "p2", "p3"), indices, strict=True):
                attrs[key] = str(row[0])
            return attrs
        group_key = (tuple(group_ids), tuple(blending))
        if group_key not in self.combinations:
            group = ElementTree.Element(
                MULTIPROPERTIES,
                {"id": self.allocate(), "pids": " ".join(group_ids)},
            )
            if blending:
                group.set("blendmethods", " ".join(blending))
            self.created.append(group)
            self.combinations[group_key] = (group, {})
        group, combinations = self.combinations[group_key]
        for index, row in enumerate(indices):
            key = tuple(row)
            if key not in combinations:
                combinations[key] = len(combinations)
                ElementTree.SubElement(
                    group, MULTI, {"pindices": " ".join(map(str, row))}
                )
            attrs[f"p{index + 1}"] = str(combinations[key])
        attrs["pid"] = group.attrib["id"]
        return attrs

    def update_layers(
        self,
        group_ids: list[str],
        indices: list[list[int]],
        blending: list[str],
        value: str | None,
    ) -> None:
        color_indices = [
            i
            for i, group_id in enumerate(group_ids)
            if group_id in self.groups
            and self.groups[group_id].tag == COLOR_GROUP
        ]
        if len(color_indices) > 1:
            raise ValueError("3MF properties contain multiple color groups")
        if color_indices:
            index = color_indices[0]
            self.validate_color_group(group_ids[index], indices, index)
        if color_indices and value is not None:
            index = color_indices[0]
            self.replace_color(group_ids, indices, index, value)
            return
        if color_indices:
            index = color_indices[0]
            if index != len(group_ids) - 1:
                raise ValueError(
                    "Cannot preserve 3MF layers after color removal"
                )
            group_ids.pop(index)
            for row in indices:
                row.pop(index)
            if len(blending) >= len(group_ids) and blending:
                blending.pop()
        if value is not None:
            group_id, color_index = self.color(value)
            group_ids.append(group_id)
            for row in indices:
                row.append(color_index)

    def validate_color_group(
        self, group_id: str, indices: list[list[int]], index: int
    ) -> None:
        group = self.groups[group_id]
        if set(group.attrib) - {"id"} or any(
            set(group[row[index]].attrib) - {"color"} for row in indices
        ):
            raise ValueError("Unsupported 3MF color group metadata")

    def replace_color(
        self,
        group_ids: list[str],
        indices: list[list[int]],
        index: int,
        value: str,
    ) -> None:
        if index == 0 and len(value) == 9 and value[-2:].upper() != "FF":
            raise ValueError(
                "Transparent color requires an underlying 3MF property"
            )
        group_id, color_index = self.color(value)
        group_ids[index] = group_id
        for row in indices:
            row[index] = color_index

    def xml(self) -> bytes:
        return b"".join(
            ElementTree.tostring(group, encoding="utf-8")
            for group in self.created
        )
