import json
import struct
import zlib
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import pytest
from PIL import Image
from pydantic import ValidationError
from typer.testing import CliRunner

from pysl1c3r import OrcaSlicer, PrusaSlicer
from pysl1c3r.cli import app
from pysl1c3r.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from pysl1c3r.schemas.engines.prusa_slicer import PSFDMSliceSettings
from pysl1c3r.utils.gcode import analyze_gcode, render_gcode_layer
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


def test_cli_preview_inspection_layers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    # given
    monkeypatch.chdir(tmp_path)
    gcode = tmp_path / "supports.gcode"
    gcode.write_text(
        "G90\nM83\n;LAYER_CHANGE\nG1 Z0.2 F1200\nG1 X1 Y2\n"
        ";TYPE:Support material interface\nG1 X11 Y2 E1\n"
    )
    output = tmp_path / "inspection.png"
    args = ["tool", "gcode-preview", str(gcode), "--inspection-layers"]
    # when
    runner = CliRunner()
    result = runner.invoke(app, [*args, "--output", str(output)])
    default = runner.invoke(app, args)
    conflict = runner.invoke(app, [*args, "--layer", "0"])
    # then
    assert result.exit_code == 0, result.output
    assert output.read_bytes().startswith(b"\x89PNG")
    assert default.exit_code == 0, default.output
    assert (tmp_path / "supports.inspection.png").is_file()
    assert conflict.exit_code != 0
    assert "Choose --layer or --inspection-layers" in conflict.output
    archive_path = tmp_path / "print.gcode.3mf"
    with ZipFile(archive_path, "w") as archive:
        archive.write(gcode, "Metadata/plate_2.gcode")
        archive.write(gcode, "Metadata/plate_3.gcode")
    archived_output = tmp_path / "archive.png"
    archived = runner.invoke(
        app,
        [
            "tool",
            "gcode-preview",
            str(archive_path),
            "--inspection-layers",
            "--plate",
            "2",
            "--output",
            str(archived_output),
        ],
    )
    assert archived.exit_code == 0, archived.output
    assert archived_output.read_bytes().startswith(b"\x89PNG")
    # when
    gcode.write_text(
        "G90\nM83\n;LAYER_CHANGE\nG1 Z0.2 F1200\nG1 X1 Y2\n"
        ";TYPE:Perimeter\nG1 X11 Y2 E1\n"
    )
    empty = runner.invoke(app, args)
    gcode.write_text(
        "G90\nM83\n"
        + "".join(
            f";LAYER_CHANGE\nG1 Z{0.2 * (i + 1)} F1200\nG1 X1 Y2\n"
            ";TYPE:Support material interface\nG1 X11 Y2 E1\n"
            for i in range(33)
        )
    )
    paged = runner.invoke(
        app,
        [
            "--json",
            *args,
            "--page-size",
            "16",
            "--width",
            "64",
            "--height",
            "64",
        ],
    )
    collision = runner.invoke(
        app,
        [
            "--json",
            *args,
            "--page-size",
            "16",
            "--width",
            "64",
            "--height",
            "64",
        ],
    )
    too_many = runner.invoke(
        app,
        ["tool", "gcode-preview", str(gcode)]
        + [item for number in range(33) for item in ("--layer", str(number))],
    )
    missing_inspection = runner.invoke(
        app,
        ["tool", "gcode-preview", str(gcode), "--inspection-role", "bridge"],
    )
    filtered = runner.invoke(
        app,
        [
            "--json",
            *args,
            "--inspection-role",
            "bridge",
            "--output",
            "bridge.png",
        ],
    )
    interface = runner.invoke(
        app,
        [
            "--json",
            *args,
            "--inspection-role",
            "support-interface",
            "--output",
            "interface.png",
            "--width",
            "64",
            "--height",
            "64",
        ],
    )
    # then
    assert empty.exit_code != 0 and "No layers marked" in empty.output
    assert paged.exit_code == 0, paged.output
    result = json.loads(paged.stdout)
    assert result["total_layers"] == 33
    assert result["pages"] == 3
    assert len(result["files"]) == 3
    assert all(
        Path(path).read_bytes().startswith(b"\x89PNG")
        for path in result["files"]
    )
    assert filtered.exit_code != 0 and "No layers marked" in filtered.output
    assert collision.exit_code != 0 and "already exists" in collision.output
    assert too_many.exit_code != 0 and "More than 32" in too_many.output
    assert (
        missing_inspection.exit_code != 0
        and "requires --inspection-layers" in missing_inspection.output
    )
    assert interface.exit_code == 0, interface.output
    assert json.loads(interface.stdout)["total_layers"] == 33


def test_preview_colors_and_layer_bounds(tmp_path: Path):
    # given
    file = tmp_path / "model.gcode"
    file.write_text(
        "G90\nM83\n;LAYER_CHANGE\nG1 Z0.2 F1200\nG1 X1 Y2\n"
        "G1 X11 Y2 E1\nT1\nG1 X11 Y12 E1\nG1 X1 Y12\n"
    )
    original = file.read_bytes()

    # when
    image = render_gcode_layer(file, layer=0, width=96, height=64)

    # then
    assert image.startswith(b"\x89PNG\r\n\x1a\n")
    assert struct.unpack_from(">II", image, 16) == (96, 64)
    offset = 8
    compressed = bytearray()
    while offset < len(image):
        length = int.from_bytes(image[offset : offset + 4], "big")
        if image[offset + 4 : offset + 8] == b"IDAT":
            compressed.extend(image[offset + 8 : offset + 8 + length])
        offset += length + 12
    pixels = zlib.decompress(compressed)
    row_size = 1 + 96 * 4
    colors = {
        pixels[y * row_size + 1 + x * 4 : y * row_size + 5 + x * 4]
        for y in range(64)
        for x in range(96)
    }
    assert bytes((190, 190, 190, 255)) in colors
    assert (
        len(colors - {bytes((255, 255, 255, 255)), bytes((190, 190, 190, 255))})
        >= 2
    )
    assert file.read_bytes() == original
    with pytest.raises(ValueError, match="no printable or travel moves"):
        render_gcode_layer(file, layer=5)
    with pytest.raises(ValidationError):
        render_gcode_layer(file, layer=-1)
    file.write_text("G90\nM83\nG1 Z0.2\nG1 X1 Y2 E1\nG1 Z0.4\nG1 X11 Y2 E1\n")
    with pytest.raises(ValueError, match="no recognized layer markers"):
        render_gcode_layer(file, layer=0)


@pytest.mark.native_slicer
@pytest.mark.parametrize("engine_type", [PrusaSlicer, OrcaSlicer])
def test_preview_gcode_from_slicers(
    engine_type: type[PrusaSlicer] | type[OrcaSlicer], tmp_path: Path
):
    # given
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    engine = engine_type()
    settings = (
        PSFDMSliceSettings(output=tmp_path)
        if isinstance(engine, PrusaSlicer)
        else OrcaSlicerBBLSliceSettings(outputdir=tmp_path)
    )

    # when
    if isinstance(engine, PrusaSlicer):
        assert isinstance(settings, PSFDMSliceSettings)
        result = engine.slice(model, settings=settings)
    else:
        assert isinstance(settings, OrcaSlicerBBLSliceSettings)
        result = engine.slice(model, settings=settings)
    first = render_gcode_layer(result.output_path, layer=0)
    second = render_gcode_layer(result.output_path, layer=1)

    # then
    assert first.startswith(b"\x89PNG\r\n\x1a\n")
    assert second.startswith(b"\x89PNG\r\n\x1a\n")
    assert first != second


@pytest.mark.parametrize(
    "producer", ["PrusaSlicer", "OrcaSlicer", "BambuStudio"]
)
def test_support_legend(
    tmp_path: Path, producer: str, capfd: pytest.CaptureFixture[str]
):
    # given
    file = tmp_path / "supports.gcode"
    if producer == "PrusaSlicer":
        header = ";LAYER_CHANGE"
        support = ";TYPE:Support material"
        interface = ";TYPE:Support material interface"
    else:
        header = "T1000\nT1100\nT255\n; CHANGE_LAYER"
        support = "; FEATURE: Support"
        interface = "; FEATURE: Support interface"
    producer_tag = (
        "" if producer == "PrusaSlicer" else f"; generated by {producer}\n"
    )
    file.write_text(
        f"{producer_tag}G90\nM83\n{header}\nG1 Z0.2 F1200\nG1 X1 Y2\n"
        f"{support}\nG1 X11 Y2 E1\n{interface}\nG1 X11 Y12 E1\n"
    )
    # when
    png = render_gcode_layer(file, layer=0, color_by="feature", legend=True)
    # then
    with Image.open(BytesIO(png)) as image:
        assert image.height > 512
        for region in [(0, 0, 512, 512), (0, 512, 512, image.height)]:
            colors = {
                pixel for _, pixel in image.crop(region).getcolors(10000) or []
            }
            assert (0, 139, 80, 255) in colors
            assert (213, 20, 118, 255) in colors
    captured = capfd.readouterr()
    assert "invalid toolchange" not in captured.out + captured.err


def test_preview_plate_selection(tmp_path: Path):
    # given
    project = tmp_path / "print.gcode.3mf"
    file = tmp_path / "print.gcode"
    file.write_text("G90\nM83\nG1 Z0.2 F1200\nG1 X1 Y2\nG1 X11 Y2 E1\n")
    # when
    with ZipFile(project, "w") as archive:
        archive.write(file, "Metadata/plate_3.gcode")
    expected = render_gcode_layer(file, layer=0)
    # then
    assert render_gcode_layer(project, layer=0) == expected
    with ZipFile(project, "a") as archive:
        archive.writestr("Metadata/plate_1.gcode", "")
    assert render_gcode_layer(project, layer=0, plate=3) == expected
    with pytest.raises(ValueError, match="Multiple plates"):
        render_gcode_layer(project, layer=0)
    with pytest.raises(ValueError, match="No G-code for plate"):
        render_gcode_layer(project, layer=0, plate=2)
    with pytest.raises(ValueError, match="requires a 3MF"):
        render_gcode_layer(file, layer=0, plate=1)
    with ZipFile(project, "w") as archive:
        archive.writestr("3D/3dmodel.model", "")
    with pytest.raises(ValueError, match="No sliced G-code"):
        render_gcode_layer(project, layer=0)
    project.write_bytes(b"bad")
    with pytest.raises(ValueError, match="Invalid 3MF"):
        render_gcode_layer(project, layer=0)


def test_layer_analysis_and_views(tmp_path: Path):
    # given
    file = tmp_path / "test.gcode.3mf"
    with ZipFile(file, "w") as archive:
        archive.writestr(
            "Metadata/plate_1.gcode",
            "G90\nM83\n;LAYER_CHANGE\nG1 Z0.2 F1200\nG1 X1 Y2\n"
            ";TYPE:Support material\nG1 X11 Y2 E1\n"
            ";LAYER_CHANGE\nG1 Z0.4\n;TYPE:Support material interface\nG1 X11 Y12 E1\n"
            ";TYPE:Bridge infill\nG1 X1 Y12 E1\n",
        )
    # when
    report = analyze_gcode(file)
    support = analyze_gcode(file, supports_only=True)
    # then
    assert report.extrusion_mm[1]["Bridge infill"] == 10
    assert report.toolpath_length_mm == report.extrusion_mm
    assert support.extrusion_mm[1] == {"Support material interface": 10}
    assert support.critical_layers == [1]
    assert support.inspection_layers == support.critical_layers
    assert "support_accessibility" in support.unavailable
    image = render_gcode_layer(
        file, layer=[0, 1], travel=False, color_by="feature"
    )
    with Image.open(BytesIO(image)) as grid:
        assert grid.size == (1024, 534)
    for palette in ("speed", "flow"):
        png = render_gcode_layer(
            file,
            layer=[0, 1],
            view="isometric",
            travel=False,
            overlay=True,
            color_by=palette,
            legend=True,
        )
        with Image.open(BytesIO(png)) as view:
            assert view.width == 512 and view.height > 512
    section = render_gcode_layer(
        file, layer=1, view="section", roles=["interface"], travel=False
    )
    assert section.startswith(b"\x89PNG")
    with pytest.raises(ValueError, match="unique"):
        render_gcode_layer(file, layer=[0, 0])
    with pytest.raises(ValueError, match="filtering"):
        render_gcode_layer(file, layer=0, roles=["interface"], travel=False)
    for action in ("support-analysis", "gcode-analyze"):
        result = CliRunner().invoke(app, ["--json", "tool", action, str(file)])
        assert result.exit_code == 0, result.output
        assert json.loads(result.stdout)["inspection_layers"] == [1]
    empty = tmp_path / "empty.gcode"
    empty.write_text("G90\nG1 X1 Y1\n")
    assert (
        CliRunner().invoke(app, ["tool", "gcode-analyze", str(empty)]).exit_code
        == 1
    )
