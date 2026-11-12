from xml.etree import ElementTree

__all__ = ["Safe3MFTreeBuilder"]


class Safe3MFTreeBuilder(ElementTree.TreeBuilder):
    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        raise ValueError("DTD is not permitted in 3MF XML")
