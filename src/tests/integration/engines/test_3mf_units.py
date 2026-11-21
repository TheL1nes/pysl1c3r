from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from slicer_engine import OrcaSlicer
from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []

FIXTURE = (
    Path(__file__).parents[2]
    / "test_data"
    / "models"
    / "three_mf"
    / "bambu-auto-pa-line-dual.3mf"
)
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"


@pytest.mark.native_slicer
def test_mixed_units_match_native_orca_geometry(tmp_path):
    project_path = tmp_path / "mixed-units.3mf"
    with ZipFile(FIXTURE) as original, ZipFile(project_path, "w") as project:
        for entry in original.infolist():
            data = original.read(entry.filename)
            if entry.filename == "3D/Objects/object_1.model":
                data = data.replace(b'unit="millimeter"', b'unit="inch"', 1)
            project.writestr(entry, data)

    project = inspect_3mf_structure(project_path)
    with ZipFile(project_path) as archive:
        model = ElementTree.fromstring(
            archive.read("3D/Objects/object_1.model")
        )
    vertices = [
        tuple(float(vertex.attrib[axis]) for axis in ("x", "y", "z"))
        for vertex in model.findall(
            f"{{{CORE}}}resources/{{{CORE}}}object[@id='1']/"
            f"{{{CORE}}}mesh/{{{CORE}}}vertices/{{{CORE}}}vertex"
        )
    ]
    points = []
    for instance in project.instances:
        transform = instance.placed_objects[0].transform.values
        for vertex in vertices:
            points.append(
                tuple(
                    sum(
                        vertex[axis] * transform[axis * 3 + column]
                        for axis in range(3)
                    )
                    + transform[9 + column]
                    for column in range(3)
                )
            )
    dimensions = tuple(
        max(point[axis] for point in points)
        - min(point[axis] for point in points)
        for axis in range(3)
    )
    native = OrcaSlicer().info(project_path)[0]
    assert dimensions == pytest.approx(
        (native.size_x, native.size_y, native.size_z), abs=0.001
    )
