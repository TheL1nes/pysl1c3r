import struct
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest
from typer.testing import CliRunner

from pysl1c3r import OrcaSlicer, PrusaSlicer
from pysl1c3r.cli import app
from pysl1c3r.schemas.engines.model_preview import ModelPreviewSettings
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFCreate,
    Project3MFPaintMaterial,
    Project3MFPaintRegion,
)
from pysl1c3r.utils.project_3mf import (
    inspect_3mf_structure,
    paint_3mf,
    write_3mf_preview,
)
from tests.fixtures.meshes import box_triangles
from tests.integration.engines.test_model_preview import png_pixels

__all__: list[str] = []


def green_pixels(data: bytes, width: int, height: int) -> int:
    return sum(
        data[1 + y * (1 + width * 4) + x * 4 + 1] > 0
        and data[1 + y * (1 + width * 4) + x * 4] == 0
        and data[1 + y * (1 + width * 4) + x * 4 + 2] == 0
        for y in range(height)
        for x in range(width)
    )


@pytest.mark.parametrize("engine", [OrcaSlicer, PrusaSlicer])
def test_3mf_material_preview(
    engine: type[OrcaSlicer] | type[PrusaSlicer], tmp_path: Path
) -> None:
    # given
    model = tmp_path / "model.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    settings = Project3MFCreate.model_validate(
        {
            "plates": [
                {
                    "plate_id": 1,
                    "objects": [
                        {
                            "parts": [
                                {"file_path": str(model), "material_slot": 1}
                            ]
                        }
                    ],
                }
            ],
            "material_slots": [
                {"slot": 1, "color": "#FF0000"},
                {"slot": 2, "color": "#00FF00"},
            ],
        }
    )
    source = engine().create_project(
        settings, output_file_path=tmp_path / "source.3mf"
    )
    project = inspect_3mf_structure(source)
    mesh = project.instances[0].placed_objects[0]
    with ZipFile(source) as archive:
        root = ElementTree.fromstring(archive.read(mesh.model_path))
    namespace = {
        "c": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    }
    obj = root.find(f".//c:object[@id='{mesh.object_id}']", namespace)
    assert obj is not None
    vertices = obj.findall("c:mesh/c:vertices/c:vertex", namespace)
    triangles = obj.findall("c:mesh/c:triangles/c:triangle", namespace)
    top = max(float(vertex.attrib["z"]) for vertex in vertices)
    top_triangle = next(
        i
        for i, face in enumerate(triangles)
        if all(
            float(vertices[int(face.attrib[key])].attrib["z"]) == top
            for key in ("v1", "v2", "v3")
        )
    )
    edit = Project3MFPaintMaterial(
        region=Project3MFPaintRegion(
            model_path=mesh.model_path,
            object_id=mesh.object_id,
            triangle_indices=(top_triangle,),
        ),
        material_slot=2,
    )
    painted = tmp_path / "painted.3mf"
    paint_3mf(source, edit, output_file_path=painted)
    options = ModelPreviewSettings(
        width=128, height=128, view="top", material_colors=True
    )
    # when
    preview = OrcaSlicer().preview_model(painted, settings=options)
    # then
    assert preview.material_colors == "rendered"
    pixels = png_pixels(preview.data)
    colors = {
        tuple(
            pixels[
                1 + y * (1 + 128 * 4) + x * 4 : 1
                + y * (1 + 128 * 4)
                + x * 4
                + 3
            ]
        )
        for y in range(128)
        for x in range(128)
    }
    assert any(r > 0 and g == 0 and b == 0 for r, g, b in colors)
    assert any(g > 0 and r == 0 and b == 0 for r, g, b in colors)
    split = tmp_path / "split.3mf"
    with ZipFile(painted) as original, ZipFile(split, "w") as modified:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == mesh.model_path:
                attribute = (
                    b"paint_color"
                    if engine is OrcaSlicer
                    else b"slic3rpe:mmu_segmentation"
                )
                assert data.count(attribute + b'="8"') == 1
                data = data.replace(attribute + b'="8"', attribute + b'="481"')
            modified.writestr(entry, data)
    split_pixels = png_pixels(
        OrcaSlicer().preview_model(split, settings=options).data
    )
    assert (
        0
        < green_pixels(split_pixels, 128, 128)
        < green_pixels(pixels, 128, 128)
    )
    output = tmp_path / "thumbnail.png"
    result = CliRunner().invoke(
        app,
        [
            "tool",
            "thumbnail",
            str(painted),
            "--view",
            "top",
            "--material-colors",
            "--output",
            str(output),
        ],
    )
    assert result.exit_code == 0, result.output
    assert png_pixels(output.read_bytes())
    with_preview = write_3mf_preview(
        painted, output, output_file_path=tmp_path / "with-preview.3mf"
    )
    assert OrcaSlicer().preview_model(with_preview, settings=options).data


def test_material_preview_requires_3mf(tmp_path: Path) -> None:
    model = tmp_path / "model.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    with pytest.raises(ValueError, match="3MF"):
        OrcaSlicer().preview_model(
            model, settings=ModelPreviewSettings(material_colors=True)
        )


def test_material_thumbnail_rejects_invalid_project(tmp_path: Path) -> None:
    # given
    project = tmp_path / "invalid.3mf"
    project.write_bytes(b"not a zip")
    output = tmp_path / "preview.png"

    # when
    result = CliRunner().invoke(
        app,
        [
            "tool",
            "thumbnail",
            str(project),
            "--material-colors",
            "--output",
            str(output),
        ],
    )

    # then
    assert result.exit_code == 1
    assert not output.exists()


@pytest.mark.parametrize("engine", [OrcaSlicer, PrusaSlicer])
def test_3mf_material_preview_with_colored_parts(
    engine: type[OrcaSlicer] | type[PrusaSlicer], tmp_path: Path
) -> None:
    # given
    parts = []
    for index, start in enumerate((0, 6), start=1):
        model = tmp_path / f"part-{index}.stl"
        model.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((start, 0, 0), (start + 5, 5, 5))
        )
        parts.append({"file_path": str(model), "material_slot": index})
    settings = Project3MFCreate.model_validate(
        {
            "plates": [{"plate_id": 1, "objects": [{"parts": parts}]}],
            "material_slots": [
                {"slot": 1, "color": "#FF0000"},
                {"slot": 2, "color": "#00FF00"},
            ],
        }
    )
    project = engine().create_project(
        settings, output_file_path=tmp_path / "project.3mf"
    )

    # when
    preview = OrcaSlicer().preview_model(
        project,
        settings=ModelPreviewSettings(
            width=128, height=128, view="top", material_colors=True
        ),
    )

    # then
    pixels = png_pixels(preview.data)
    assert green_pixels(pixels, 128, 128) > 0
    assert any(
        pixels[1 + y * (1 + 128 * 4) + x * 4] > 0
        and pixels[1 + y * (1 + 128 * 4) + x * 4 + 1] == 0
        and pixels[1 + y * (1 + 128 * 4) + x * 4 + 2] == 0
        for y in range(128)
        for x in range(128)
    )


def test_material_thumbnail_rejects_conflicting_project_settings(
    tmp_path: Path,
) -> None:
    # given
    model = tmp_path / "model.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    settings = Project3MFCreate.model_validate(
        {
            "plates": [
                {
                    "plate_id": 1,
                    "objects": [{"parts": [{"file_path": str(model)}]}],
                }
            ],
            "material_slots": [{"slot": 1, "color": "#FF0000"}],
        }
    )
    project = PrusaSlicer().create_project(
        settings, output_file_path=tmp_path / "project.3mf"
    )
    with ZipFile(project, "a") as archive:
        archive.writestr(
            "Metadata/project_settings.config",
            '{"filament_colour":["#00FF00"]}',
        )

    # when / then
    with pytest.raises(ValueError, match="conflicting material settings"):
        OrcaSlicer().preview_model(
            project, settings=ModelPreviewSettings(material_colors=True)
        )
