from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFObject,
    Project3MFPlate,
    Project3MFPreview,
    Project3MFPreviewFormat,
    Project3MFPreviewScope,
)

__all__ = ["read_3mf_preview"]

RELATIONSHIPS_PATH = "_rels/.rels"
RELATIONSHIPS_NAMESPACE = (
    "http://schemas.openxmlformats.org/package/2006/relationships"
)
THUMBNAIL_RELATIONSHIP = f"{RELATIONSHIPS_NAMESPACE}/metadata/thumbnail"
RELATIONSHIP_SIZE_LIMIT = 64 * 1024 * 1024
PREVIEW_SIZE_LIMIT = 16 * 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"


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
        if len(archive.namelist()) != len(set(archive.namelist())):
            raise ValueError("3MF archive contains duplicate paths")
        if preview_format(archive, path) != preview.format:
            raise ValueError("3MF preview format has changed")
        return archive.read(path)
