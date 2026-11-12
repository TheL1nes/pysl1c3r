from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

from slicer_engine.utils.project_3mf_xml import Safe3MFTreeBuilder

__all__ = ["archive_path", "read_package_relationships", "read_root_model_path"]

RELATIONSHIPS_PATH = "_rels/.rels"
RELATIONSHIPS_NAMESPACE = (
    "http://schemas.openxmlformats.org/package/2006/relationships"
)
MODEL_RELATIONSHIP = (
    "http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"
)
RELATIONSHIP_SIZE_LIMIT = 64 * 1024 * 1024
DEFAULT_MODEL_PATH = "3D/3dmodel.model"


def archive_path(target: str, base: str = "") -> str:
    uri = urlsplit(target)
    if uri.scheme or uri.netloc or uri.query or uri.fragment:
        raise ValueError("3MF reference must refer to a local archive entry")
    path = unquote(uri.path)
    if "\\" in path:
        raise ValueError("Invalid 3MF archive reference")
    parts = [] if path.startswith("/") else list(PurePosixPath(base).parts)
    for part in path.split("/"):
        if part == "..":
            if not parts:
                raise ValueError("Invalid 3MF archive reference")
            parts.pop()
        elif part not in ("", "."):
            parts.append(part)
    if not parts:
        raise ValueError("Invalid 3MF archive reference")
    return "/".join(parts)


def read_package_relationships(archive: ZipFile) -> ElementTree.Element | None:
    if RELATIONSHIPS_PATH not in archive.namelist():
        return None
    info = archive.getinfo(RELATIONSHIPS_PATH)
    if info.file_size > RELATIONSHIP_SIZE_LIMIT:
        raise ValueError("3MF relationships exceed size limit")
    with archive.open(info) as stream:
        parser = ElementTree.XMLParser(target=Safe3MFTreeBuilder())
        return ElementTree.parse(stream, parser=parser).getroot()


def read_root_model_path(relationships: ElementTree.Element | None) -> str:
    if relationships is None:
        return DEFAULT_MODEL_PATH
    targets = [
        relation
        for relation in relationships.findall(
            f"{{{RELATIONSHIPS_NAMESPACE}}}Relationship"
        )
        if relation.get("Type") == MODEL_RELATIONSHIP
    ]
    if not targets:
        return DEFAULT_MODEL_PATH
    if len(targets) != 1:
        raise ValueError("3MF package has multiple root model relationships")
    relation = targets[0]
    if relation.get("TargetMode") == "External":
        raise ValueError("3MF root model must refer to a local archive entry")
    target = relation.get("Target")
    if not target:
        raise ValueError("3MF root model relationship has no target")
    return archive_path(target)
