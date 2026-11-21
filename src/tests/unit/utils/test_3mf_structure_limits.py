from zipfile import ZipFile

import pytest

from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []


@pytest.mark.parametrize(
    ("limit", "value", "error"),
    [
        ("MODEL_STRUCTURE_ELEMENT_LIMIT", 1, "too many elements"),
        ("MODEL_STRUCTURE_TEXT_LIMIT", 1, "too much text"),
    ],
)
def test_model_structure_limits(tmp_path, monkeypatch, limit, value, error):
    project = tmp_path / "structure.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<metadata name="Application">example</metadata></model>',
        )
    monkeypatch.setattr(f"slicer_engine.utils.project_3mf_xml.{limit}", value)
    with pytest.raises(ValueError, match=error):
        inspect_3mf_structure(project)
