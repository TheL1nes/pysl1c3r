from typing import IO, BinaryIO, NamedTuple
from xml.parsers import expat
from xml.sax.saxutils import quoteattr

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFPaintColor,
    Project3MFPaintMaterial,
    Project3MFSource,
)
from slicer_engine.utils.project_3mf.xml import CORE_NAMESPACE

__all__ = ["ModelPaintWriter", "TriangleEdit"]

PRUSA_NAMESPACE = "http://schemas.slic3r.org/3mf/2017/06"
READ_SIZE = 64 * 1024


class TriangleEdit(NamedTuple):
    material: Project3MFPaintMaterial | None = None
    color: Project3MFPaintColor | None = None
    material_source: Project3MFSource = Project3MFSource.BAMBU_COMPATIBLE


class TrianglePatch(NamedTuple):
    offset: int
    name: str
    attributes: dict[str, str]
    namespaces: dict[str, str]
    edit: TriangleEdit
    object_pid: str | None
    object_pindex: str | None


class ModelPaintWriter:
    def __init__(self, edits: dict[tuple[int, int], TriangleEdit]) -> None:
        self.edits = edits
        self.seen: set[tuple[int, int]] = set()
        self.namespaces: list[dict[str, str]] = []
        self.elements: list[str] = []
        self.patches: list[TrianglePatch] = []
        self.resource_ids: set[int] = set()
        self.resources_end: int | None = None
        self.object_id = 0
        self.object_pid: str | None = None
        self.object_pindex: str | None = None
        self.triangle_index = 0
        self.parser = expat.ParserCreate()
        self.parser.StartElementHandler = self.start
        self.parser.EndElementHandler = self.end
        self.parser.StartDoctypeDeclHandler = self.doctype
        self.parser.XmlDeclHandler = self.xml_declaration

    def xml_declaration(
        self, version: str, encoding: str | None, standalone: int
    ) -> None:
        if encoding and encoding.lower().replace("-", "") != "utf8":
            raise ValueError("Only UTF-8 3MF models can be painted")

    def start(self, name: str, attributes: dict[str, str]) -> None:
        namespaces = self.namespaces[-1].copy() if self.namespaces else {}
        for key, value in attributes.items():
            if key == "xmlns":
                namespaces[""] = value
            elif key.startswith("xmlns:"):
                namespaces[key[6:]] = value
        self.namespaces.append(namespaces)
        prefix, separator, local = name.partition(":")
        tag = f"{namespaces.get(prefix if separator else '', '')}}}{local if separator else prefix}"
        self.elements.append(tag)
        if len(self.elements) == 1 and tag != f"{CORE_NAMESPACE}}}model":
            raise ValueError("Invalid 3MF model namespace")
        if (
            len(self.elements) == 3
            and self.elements[-2] == f"{CORE_NAMESPACE}}}resources"
        ):
            if "id" in attributes:
                resource_id = int(attributes["id"])
                if resource_id in self.resource_ids:
                    raise ValueError("Duplicate 3MF resource ID")
                self.resource_ids.add(resource_id)
        if (
            len(self.elements) == 3
            and self.elements[-2] == f"{CORE_NAMESPACE}}}resources"
            and tag == f"{CORE_NAMESPACE}}}object"
        ):
            self.object_id = int(attributes["id"])
            self.object_pid = attributes.get("pid")
            self.object_pindex = attributes.get("pindex")
            self.triangle_index = 0
        self.add_triangle_patch(name, attributes, namespaces)

    def add_triangle_patch(
        self, name: str, attributes: dict[str, str], namespaces: dict[str, str]
    ) -> None:
        if self.elements == [
            f"{CORE_NAMESPACE}}}model",
            f"{CORE_NAMESPACE}}}resources",
            f"{CORE_NAMESPACE}}}object",
            f"{CORE_NAMESPACE}}}mesh",
            f"{CORE_NAMESPACE}}}triangles",
            f"{CORE_NAMESPACE}}}triangle",
        ]:
            key = (self.object_id, self.triangle_index)
            if edit := self.edits.get(key):
                self.seen.add(key)
                self.patches.append(
                    TrianglePatch(
                        self.parser.CurrentByteIndex,
                        name,
                        attributes.copy(),
                        namespaces,
                        edit,
                        self.object_pid,
                        self.object_pindex,
                    )
                )
            self.triangle_index += 1

    def end(self, name: str) -> None:
        tag = self.elements.pop()
        if tag == f"{CORE_NAMESPACE}}}resources" and len(self.elements) == 1:
            self.resources_end = self.parser.CurrentByteIndex
        if (
            tag == f"{CORE_NAMESPACE}}}object"
            and len(self.elements) == 2
            and self.elements[-1] == f"{CORE_NAMESPACE}}}resources"
        ):
            self.object_id = 0
        self.namespaces.pop()

    def doctype(
        self,
        name: str,
        system_id: str | None,
        public_id: str | None,
        internal: int,
    ) -> None:
        raise ValueError("DTD is not permitted in 3MF XML")

    def parse(self, source: BinaryIO) -> None:
        while chunk := source.read(READ_SIZE):
            self.parser.Parse(chunk, False)
        self.parser.Parse(b"", True)
        if self.seen != self.edits.keys():
            raise ValueError(
                "Paint region refers to a missing object or triangle"
            )
        if self.resources_end is None:
            raise ValueError("3MF model has no resources")

    def write_materials(
        self,
        source: BinaryIO,
        output: IO[bytes],
        *,
        colors: dict[int, dict[str, str]] | None = None,
        resources: bytes = b"",
    ) -> None:
        source.seek(0)
        header = source.read(4)
        if header.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in header:
            raise ValueError("UTF-16 3MF models are not supported for painting")
        source.seek(0)
        for patch in self.patches:
            copy_until(source, output, patch.offset)
            tag = read_tag(source)
            attrs = (colors or {}).get(patch.offset)
            if patch.edit.color is not None and attrs is None:
                raise ValueError("Missing 3MF color properties")
            output.write(material_tag(patch, tag, attrs))
        if resources:
            if self.resources_end is None:
                raise ValueError("3MF model has no resources")
            copy_until(source, output, self.resources_end)
            output.write(resources)
        while chunk := source.read(READ_SIZE):
            output.write(chunk)


def encoded_material(slot: int) -> str:
    return f"{slot * 4:X}" if slot < 3 else f"{slot - 3:X}C"


def read_tag(source: BinaryIO) -> bytes:
    quote = b""
    tag = bytearray()
    while True:
        char = source.read(1)
        if not char:
            raise ValueError("Unexpected end of 3MF model tag")
        tag.extend(char)
        if quote:
            if char == quote:
                quote = b""
        elif char in (b'"', b"'"):
            quote = char
        elif char == b">":
            return bytes(tag)


def copy_until(source: BinaryIO, output: IO[bytes], offset: int) -> None:
    remaining = offset - source.tell()
    if remaining < 0:
        raise ValueError("Invalid 3MF model offsets")
    while remaining:
        chunk = source.read(min(remaining, READ_SIZE))
        if not chunk:
            raise ValueError("Unexpected end of 3MF model")
        output.write(chunk)
        remaining -= len(chunk)


def material_tag(
    patch: TrianglePatch, tag: bytes, attributes: dict[str, str] | None = None
) -> bytes:
    attributes = (attributes or patch.attributes).copy()
    if patch.edit.material is not None:
        for name in tuple(attributes):
            prefix, separator, local = name.partition(":")
            if name == "paint_color" or (
                separator
                and local == "mmu_segmentation"
                and patch.namespaces.get(prefix) == PRUSA_NAMESPACE
            ):
                del attributes[name]
        slot = patch.edit.material.material_slot
        if slot is not None:
            if patch.edit.material_source == Project3MFSource.PRUSA:
                namespace = patch.namespaces.get("slic3rpe")
                if namespace and namespace != PRUSA_NAMESPACE:
                    raise ValueError("Conflicting Prusa 3MF namespace")
                if not namespace:
                    attributes["xmlns:slic3rpe"] = PRUSA_NAMESPACE
                attributes["slic3rpe:mmu_segmentation"] = encoded_material(slot)
            else:
                attributes["paint_color"] = encoded_material(slot)
    return write_tag(
        patch.name, attributes, empty=tag.rstrip().endswith(b"/>")
    ).encode("utf-8")


def write_tag(name: str, attributes: dict[str, str], *, empty: bool) -> str:
    values = "".join(
        f" {key}={quoteattr(value)}" for key, value in attributes.items()
    )
    return f"<{name}{values}{'/' if empty else ''}>"
