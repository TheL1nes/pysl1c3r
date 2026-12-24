from copy import copy
from os import link
from pathlib import Path, PurePosixPath
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

from pysl1c3r.core.consts.common import THREE_MF_EXTENSION
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFObject,
    Project3MFPlate,
    Project3MFPreview,
    Project3MFPreviewFormat,
    Project3MFPreviewScope,
)
from pysl1c3r.utils.project_3mf.archive import validate_3mf_archive

__all__ = ["read_3mf_preview", "write_3mf_preview"]

RELATIONSHIPS_PATH = "_rels/.rels"
RELATIONSHIPS_NAMESPACE = (
    "http://schemas.openxmlformats.org/package/2006/relationships"
)
THUMBNAIL_RELATIONSHIP = f"{RELATIONSHIPS_NAMESPACE}/metadata/thumbnail"
RELATIONSHIP_SIZE_LIMIT = 64 * 1024 * 1024
PREVIEW_SIZE_LIMIT = 16 * 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"
CONTENT_TYPES_NAMESPACE = (
    "http://schemas.openxmlformats.org/package/2006/content-types"
)


def preview_path(target: str, base: str = "") -> str:
    uri = urlsplit(target)
    if uri.scheme or uri.netloc or uri.query or uri.fragment:
        raise ValueError("3MF preview must refer to a local archive entry")
    path = unquote(uri.path)
    if "\\" in path:
        raise ValueError("Invalid 3MF preview path")
    parts = [] if path.startswith("/") else list(PurePosixPath(base).parts)
    for part in path.split("/"):
        if part == "..":
            if not parts:
                raise ValueError("Invalid 3MF preview path")
            parts.pop()
        elif part not in ("", "."):
            parts.append(part)
    if not parts:
        raise ValueError("Invalid 3MF preview path")
    return "/".join(parts)


def preview_format(archive: ZipFile, path: str) -> Project3MFPreviewFormat:
    info = archive.getinfo(path)
    if info.file_size > PREVIEW_SIZE_LIMIT:
        raise ValueError("3MF preview exceeds size limit")
    with archive.open(info) as stream:
        header = stream.read(len(PNG_SIGNATURE))
    if header.startswith(PNG_SIGNATURE):
        return Project3MFPreviewFormat.PNG
    if header.startswith(JPEG_SIGNATURE):
        return Project3MFPreviewFormat.JPEG
    raise ValueError(f"Unsupported 3MF preview format: {path}")


def read_project_previews(archive: ZipFile) -> list[Project3MFPreview]:
    previews: list[Project3MFPreview] = []
    names = set(archive.namelist())
    if RELATIONSHIPS_PATH in archive.namelist():
        info = archive.getinfo(RELATIONSHIPS_PATH)
        if info.file_size > RELATIONSHIP_SIZE_LIMIT:
            raise ValueError("3MF relationships exceed size limit")
        with archive.open(info) as stream:
            root = ElementTree.parse(stream).getroot()
        for relation in root.findall(
            f"{{{RELATIONSHIPS_NAMESPACE}}}Relationship"
        ):
            if relation.get("Type") != THUMBNAIL_RELATIONSHIP:
                continue
            if relation.get("TargetMode") == "External":
                raise ValueError(
                    "3MF preview must refer to a local archive entry"
                )
            path = preview_path(relation.attrib["Target"])
            if path not in names:
                continue
            previews.append(
                Project3MFPreview(
                    path=path,
                    format=preview_format(archive, path),
                    scope=Project3MFPreviewScope.PROJECT,
                )
            )
    return previews


def read_previews(
    archive: ZipFile,
    objects: list[Project3MFObject],
    plates: list[Project3MFPlate] | None,
) -> list[Project3MFPreview]:
    previews = read_project_previews(archive)
    names = set(archive.namelist())
    for plate in plates or []:
        if plate.thumbnail_path:
            path = preview_path(plate.thumbnail_path)
            if path not in names:
                continue
            previews.append(
                Project3MFPreview(
                    path=path,
                    format=preview_format(archive, path),
                    scope=Project3MFPreviewScope.PLATE,
                    plate_id=plate.plate_id,
                )
            )
    for obj in objects:
        if obj.thumbnail_path:
            path = preview_path(
                obj.thumbnail_path, str(PurePosixPath(obj.model_path).parent)
            )
            if path not in names:
                continue
            previews.append(
                Project3MFPreview(
                    path=path,
                    format=preview_format(archive, path),
                    scope=Project3MFPreviewScope.OBJECT,
                    object_id=obj.object_id,
                    model_path=obj.model_path,
                )
            )
    return previews


def read_3mf_preview(project: Project3MF, preview: Project3MFPreview) -> bytes:
    if preview not in project.previews:
        raise ValueError("Preview does not belong to the inspected 3MF project")
    path = preview_path(preview.path)
    with ZipFile(project.file_path) as archive:
        validate_3mf_archive(archive)
        if preview_format(archive, path) != preview.format:
            raise ValueError("3MF preview format has changed")
        return archive.read(path)


def write_3mf_preview(
    source: Path, image: Path, *, output_file_path: Path
) -> Path:
    if output_file_path.suffix.lower() != THREE_MF_EXTENSION:
        raise ValueError("Output must be a 3MF file")
    with image.open("rb") as stream:
        data = stream.read(PREVIEW_SIZE_LIMIT + 1)
    if len(data) > PREVIEW_SIZE_LIMIT or not data.startswith(PNG_SIGNATURE):
        raise ValueError("Preview must be a PNG within the size limit")
    with TemporaryDirectory(dir=output_file_path.parent) as directory:
        staged = Path(directory) / "preview.3mf"
        with ZipFile(source) as original, ZipFile(staged, "w") as target:
            validate_3mf_archive(original)
            path, relations, types = preview_metadata(original)
            for root, namespace in (
                (relations, RELATIONSHIPS_NAMESPACE),
                (types, CONTENT_TYPES_NAMESPACE),
            ):
                for element in root.iter():
                    if element.tag.startswith(f"{{{namespace}}}"):
                        element.tag = element.tag.removeprefix(
                            f"{{{namespace}}}"
                        )
                root.set("xmlns", namespace)
            target.comment = original.comment
            for info in original.infolist():
                if info.filename == RELATIONSHIPS_PATH:
                    target.writestr(
                        copy(info),
                        ElementTree.tostring(
                            relations, encoding="utf-8", xml_declaration=True
                        ),
                    )
                elif info.filename == "[Content_Types].xml":
                    target.writestr(
                        copy(info),
                        ElementTree.tostring(
                            types, encoding="utf-8", xml_declaration=True
                        ),
                    )
                else:
                    with (
                        original.open(info) as input_stream,
                        target.open(copy(info), "w") as output_stream,
                    ):
                        copyfileobj(input_stream, output_stream)
            target.writestr(path, data)
        link(staged, output_file_path)
    return output_file_path


def preview_metadata(
    original: ZipFile,
) -> tuple[str, ElementTree.Element, ElementTree.Element]:
    names = set(original.namelist())
    if any(
        original.getinfo(path).file_size > RELATIONSHIP_SIZE_LIMIT
        for path in (RELATIONSHIPS_PATH, "[Content_Types].xml")
    ):
        raise ValueError("3MF package metadata exceeds size limit")
    relations = ElementTree.fromstring(original.read(RELATIONSHIPS_PATH))
    types = ElementTree.fromstring(original.read("[Content_Types].xml"))
    if (
        relations.tag != f"{{{RELATIONSHIPS_NAMESPACE}}}Relationships"
        or types.tag != f"{{{CONTENT_TYPES_NAMESPACE}}}Types"
    ):
        raise ValueError("Invalid 3MF package metadata")
    for relation in relations.findall(
        f"{{{RELATIONSHIPS_NAMESPACE}}}Relationship"
    ):
        if relation.get("Type") == THUMBNAIL_RELATIONSHIP:
            relations.remove(relation)
    ids = {relation.get("Id") for relation in relations}
    overrides = types.findall(f"{{{CONTENT_TYPES_NAMESPACE}}}Override")
    reserved = {item.get("PartName", "").lstrip("/") for item in overrides}
    index = 1
    path = f"Metadata/pysl1c3r-thumbnail-{index}.png"
    while (
        path in names
        or path in reserved
        or f"pysl1c3r-thumbnail-{index}" in ids
    ):
        index += 1
        path = f"Metadata/pysl1c3r-thumbnail-{index}.png"
    ElementTree.SubElement(
        relations,
        f"{{{RELATIONSHIPS_NAMESPACE}}}Relationship",
        {
            "Id": f"pysl1c3r-thumbnail-{index}",
            "Type": THUMBNAIL_RELATIONSHIP,
            "Target": f"/{path}",
        },
    )
    defaults = types.findall(f"{{{CONTENT_TYPES_NAMESPACE}}}Default")
    png = next(
        (
            item
            for item in defaults
            if item.get("Extension", "").lower() == "png"
        ),
        None,
    )
    if png is None:
        ElementTree.SubElement(
            types,
            f"{{{CONTENT_TYPES_NAMESPACE}}}Default",
            {"Extension": "png", "ContentType": "image/png"},
        )
    elif png.get("ContentType") != "image/png":
        ElementTree.SubElement(
            types,
            f"{{{CONTENT_TYPES_NAMESPACE}}}Override",
            {"PartName": f"/{path}", "ContentType": "image/png"},
        )
    return path, relations, types
