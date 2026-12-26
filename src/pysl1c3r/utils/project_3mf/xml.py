from xml.etree import ElementTree
from zipfile import ZipFile

__all__ = ["read_xml"]

CORE_NAMESPACE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
XML_SIZE_LIMIT = 64 * 1024 * 1024
MODEL_XML_SIZE_LIMIT = 512 * 1024 * 1024
MODEL_STRUCTURE_ELEMENT_LIMIT = 100_000
MODEL_STRUCTURE_TEXT_LIMIT = 16 * 1024 * 1024


class ModelStructureBuilder:
    def __init__(self) -> None:
        self.builder: ElementTree.TreeBuilder = ElementTree.TreeBuilder()
        self.skipped_depth: int = 0
        self.element_count: int = 0
        self.text_length: int = 0

    def start(self, tag: str, attrs: dict[str, str]) -> None:
        if self.skipped_depth or tag in (
            f"{{{CORE_NAMESPACE}}}vertices",
            f"{{{CORE_NAMESPACE}}}triangles",
        ):
            self.skipped_depth += 1
            return
        self.element_count += 1
        if self.element_count > MODEL_STRUCTURE_ELEMENT_LIMIT:
            raise ValueError("3MF model structure contains too many elements")
        self.builder.start(tag, attrs)

    def end(self, tag: str) -> None:
        if self.skipped_depth:
            self.skipped_depth -= 1
            return
        self.builder.end(tag)

    def data(self, data: str) -> None:
        if not self.skipped_depth:
            self.text_length += len(data)
            if self.text_length > MODEL_STRUCTURE_TEXT_LIMIT:
                raise ValueError("3MF model structure contains too much text")
            self.builder.data(data)

    def close(self) -> ElementTree.Element:
        return self.builder.close()


def read_xml(
    archive: ZipFile, path: str, *, model: bool = False
) -> ElementTree.Element:
    info = archive.getinfo(path)
    size_limit = MODEL_XML_SIZE_LIMIT if model else XML_SIZE_LIMIT
    if info.file_size > size_limit:
        raise ValueError(f"3MF XML entry exceeds size limit: {path}")
    with archive.open(info) as stream:
        if model:
            parser = ElementTree.XMLParser(target=ModelStructureBuilder())
            return ElementTree.parse(stream, parser=parser).getroot()
        return ElementTree.parse(stream).getroot()
