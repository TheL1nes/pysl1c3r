from pathlib import PurePosixPath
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
from slicer_engine.utils.project_3mf_package import (
    RELATIONSHIPS_NAMESPACE,
    archive_path,
)

__all__ = ["read_3mf_preview"]

THUMBNAIL_RELATIONSHIP = f"{RELATIONSHIPS_NAMESPACE}/metadata/thumbnail"
PREVIEW_SIZE_LIMIT = 16 * 1024 * 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE = b"\xff\xd8\xff"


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


def read_project_previews(
    archive: ZipFile,
    relationships: ElementTree.Element | None,
    names: set[str],
) -> list[Project3MFPreview]:
    previews: list[Project3MFPreview] = []
    if relationships is not None:
        root = relationships
        for relation in root.findall(
            f"{{{RELATIONSHIPS_NAMESPACE}}}Relationship"
        ):
            if relation.get("Type") != THUMBNAIL_RELATIONSHIP:
                continue
            if relation.get("TargetMode") == "External":
                raise ValueError(
                    "3MF preview must refer to a local archive entry"
                )
            path = archive_path(relation.attrib["Target"])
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
    relationships: ElementTree.Element | None,
) -> list[Project3MFPreview]:
    names = set(archive.namelist())
    previews = read_project_previews(archive, relationships, names)
    for plate in plates or []:
        if plate.thumbnail_path:
            path = archive_path(plate.thumbnail_path)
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
            path = archive_path(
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
    path = archive_path(preview.path)
    with ZipFile(project.file_path) as archive:
        if len(archive.namelist()) != len(set(archive.namelist())):
            raise ValueError("3MF archive contains duplicate paths")
        if preview_format(archive, path) != preview.format:
            raise ValueError("3MF preview format has changed")
        return archive.read(path)
