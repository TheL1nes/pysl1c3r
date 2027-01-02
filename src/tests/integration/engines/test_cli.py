import errno
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import sysconfig
from pathlib import Path
from threading import Thread
from typing import BinaryIO, Literal
from unittest.mock import patch
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest
import typer
from pydantic import TypeAdapter, ValidationError
from rich.console import Console
from typer.testing import CliRunner

from pysl1c3r import (
    DragonfruitSlicer,
    OrcaSlicer,
    PrusaSlicer,
    Slicer,
)
from pysl1c3r.cli import app, execute
from pysl1c3r.cli.output import (
    display,
    failure,
    json_mode,
    progress,
    publish_slice,
)
from pysl1c3r.cli.slicers import (
    get_engine,
    run,
    selected_backend,
    selected_operation,
    settings_schema,
)
from pysl1c3r.core import BaseSlicerError
from pysl1c3r.core.catalog import ORCA, PRUSA, bundle, preset
from pysl1c3r.engines.orca_slicer import orca
from pysl1c3r.engines.orca_slicer.slicer import OrcaSlicerSlicer
from pysl1c3r.schemas.engines.auto import (
    AutoSliceSettings,
    MaterialProfile,
    PrinterProfile,
    ProcessProfile,
)
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.dragonfruit import DragonfruitSliceSettings
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerPrusaSliceSettings,
    OrcaSlicerSliceSettingsType,
)
from pysl1c3r.schemas.engines.project_3mf import Project3MFCreate
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from pysl1c3r.utils.project_3mf import inspect_3mf_structure
from tests.fixtures.meshes import box_triangles
from tests.integration.engines.test_model_preview import png_pixels

__all__: list[str] = []


def test_progress_uses_one_terminal_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # given
    stream = io.StringIO()
    monkeypatch.setattr("sys.stderr.isatty", lambda: True)
    monkeypatch.setattr(
        "pysl1c3r.cli.output.Console",
        lambda **kwargs: Console(file=stream, force_terminal=True, width=80),
    )

    # when
    with progress("slice"):
        pass

    # then
    assert "Slicing model" in stream.getvalue()
    assert "\x1b[1A" in stream.getvalue()

    # given
    stream.seek(0)
    stream.truncate()
    token = json_mode.set(True)
    try:
        # when
        with progress("slice"):
            pass
    finally:
        json_mode.reset(token)

    # then
    assert not stream.getvalue()

    # given
    monkeypatch.setattr("sys.stderr.isatty", lambda: False)

    # when
    with progress("slice"):
        pass

    # then
    assert not stream.getvalue()


@pytest.mark.skipif(
    not hasattr(os, "openpty"), reason="POSIX pseudo-terminals are unavailable."
)
@pytest.mark.parametrize(
    "backend", ["orca", "prusa-fdm", "prusa-sla", "dragonfruit", "auto"]
)
@pytest.mark.parametrize("json_output", [False, True])
def test_real_slicer_terminal_progress(
    backend: str, json_output: bool, model: Path
) -> None:
    # given
    executable = shutil.which("pysl1c3r", path=sysconfig.get_path("scripts"))
    assert executable is not None
    command = [
        executable,
        *(["--json"] if json_output else []),
        "slicer",
        backend,
        "estimate",
        str(model),
    ]
    if backend == "auto":
        command += ["--printer", "Original Prusa MINI & MINI+"]
    master, slave = os.openpty()
    chunks: list[bytes] = []

    def read_terminal() -> None:
        while True:
            try:
                chunk = os.read(master, 65536)
            except OSError as error:
                if error.errno != errno.EIO:
                    raise
                return
            if not chunk:
                return
            chunks.append(chunk)

    reader = Thread(target=read_terminal, daemon=True)
    reader.start()

    # when
    try:
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=slave,
            text=True,
            env={**os.environ, "TERM": "xterm-256color"},
            check=False,
            timeout=90,
        )
    finally:
        os.close(slave)
        reader.join(timeout=5)
        os.close(master)

    # then
    assert not reader.is_alive()
    terminal = b"".join(chunks).decode()
    assert result.returncode == 0, terminal
    assert json.loads(result.stdout)["material_g"] > 0
    assert ("Estimating print time and material" in terminal) != json_output
    assert terminal.count("\n") <= 1
    assert "Progress:" not in terminal


@pytest.mark.parametrize(
    ("backend", "extension"),
    [
        (backend, "stl")
        for backend in ("orca", "prusa-fdm", "prusa-sla", "dragonfruit", "auto")
    ]
    + [
        ("dragonfruit", extension)
        for extension in ("obj", "3mf", "step", "stp")
    ],
)
def test_slicer_error_keeps_json_output_clean(
    backend: str, extension: str, tmp_path: Path
) -> None:
    # given
    executable = shutil.which("pysl1c3r", path=sysconfig.get_path("scripts"))
    assert executable is not None
    model = tmp_path / f"broken.{extension}"
    model.write_bytes(b"not an STL")
    command = [executable, "--json", "slicer", backend, "estimate", str(model)]
    if backend == "auto":
        command += ["--printer", "Original Prusa MINI & MINI+"]

    # when
    result = subprocess.run(command, capture_output=True, text=True, timeout=90)

    # then
    assert result.returncode != 0
    assert json.loads(result.stdout)["error"]["backend"] == backend
    assert result.stderr
    assert "Progress:" not in result.stderr
    if backend == "dragonfruit" and extension != "stl":
        assert "Not allowed model formats" in result.stderr


def test_installed_cli(model: Path) -> None:
    # given
    executable = shutil.which("pysl1c3r", path=sysconfig.get_path("scripts"))
    assert executable is not None

    # when
    result = subprocess.run(
        [executable, "tool", "validate-geometry", str(model)],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    invalid = subprocess.run(
        [executable, "tool", "validate-geometry", str(model), "--unknown"],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )

    # then
    assert result.returncode == 0, result.stderr
    assert "checked" in json.loads(result.stdout)
    assert invalid.returncode != 0
    assert "--unknown" in invalid.stderr


def test_step_info_outputs_json_without_progress() -> None:
    # given
    executable = shutil.which("pysl1c3r", path=sysconfig.get_path("scripts"))
    assert executable is not None
    model = Path(__file__).parents[2] / "test_data" / "models" / "box.step"

    # when
    result = subprocess.run(
        [executable, "--json", "tool", "info", str(model)],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )

    # then
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["filename"] == model.name
    assert "Progress:" not in result.stderr


@pytest.fixture
def formatted_model(
    backend: str, extension: str, model: Path, tmp_path: Path
) -> Path:
    source = tmp_path / f"model.{extension}"
    if extension == "stl":
        source = model
    elif extension in {"step", "stp"}:
        fixture = (
            Path(__file__).parents[2] / "test_data" / "models" / "box.step"
        )
        shutil.copyfile(fixture, source)
    elif extension == "3mf":
        slicer = OrcaSlicer() if backend == "auto-orca" else PrusaSlicer()
        slicer.export_project(model, output_file_path=source)
    else:
        data = model.read_bytes()
        positions = b"".join(
            data[96 + index * 50 : 132 + index * 50] for index in range(12)
        )
        if extension == "bin":
            source.write_bytes(positions)
        else:
            values = struct.unpack("<108f", positions)
            vertices = [
                f"v {values[index]} {values[index + 1]} {values[index + 2]}"
                for index in range(0, len(values), 3)
            ]
            faces = [
                f"f {index + 1} {index + 2} {index + 3}"
                for index in range(0, 36, 3)
            ]
            source.write_text("\n".join([*vertices, *faces]))
    return source


@pytest.mark.parametrize(
    ("backend", "extension"),
    [
        (backend, extension)
        for backend in ("orca", "prusa-fdm", "prusa-sla", "auto")
        for extension in ("stl", "obj", "3mf", "step", "stp")
    ]
    + [
        ("auto-orca", extension)
        for extension in ("stl", "obj", "3mf", "step", "stp")
    ]
    + [("dragonfruit", extension) for extension in ("stl", "bin")],
)
@pytest.mark.parametrize("operation", ["estimate", "slice"])
def test_slicing_outputs_clean_json_for_supported_formats(
    backend: str,
    extension: str,
    operation: str,
    formatted_model: Path,
    tmp_path: Path,
) -> None:
    # given
    executable = shutil.which("pysl1c3r", path=sysconfig.get_path("scripts"))
    assert executable is not None
    if backend == "auto-orca":
        backend = "auto"
        options = ["--printer", "Bambu Lab H2C 0.4 nozzle"]
    elif backend == "auto":
        options = ["--printer", "Original Prusa MINI & MINI+"]
        if extension == "3mf":
            options += ["--material-profile", "Prusament PLA @MINIIS"]
    else:
        options = []
    if operation == "slice":
        options += ["--output-directory", str(tmp_path)]
        if backend == "prusa-sla":
            options += [
                "--options",
                '{"display_pixels_x":128,"display_pixels_y":128}',
            ]
        elif backend == "dragonfruit":
            options += [
                "--width-px",
                "128",
                "--height-px",
                "128",
                "--source-width-px",
                "128",
                "--source-height-px",
                "128",
            ]

    # when
    result = subprocess.run(
        [
            executable,
            "--json",
            "slicer",
            backend,
            operation,
            str(formatted_model),
            *options,
        ],
        capture_output=True,
        text=True,
        check=False,
        timeout=90,
    )

    # then
    assert result.returncode == 0, result.stderr
    output = json.loads(result.stdout)
    if operation == "estimate":
        assert output["material_g"] > 0
    else:
        assert Path(output["output_path"]).stat().st_size > 0
    assert "Progress:" not in result.stderr


def test_cli_orca_material_assignments(tmp_path: Path) -> None:
    # given
    files = []
    for index in range(2):
        path = tmp_path / f"part-{index}.stl"
        path.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((index * 20, 0, 0), (index * 20 + 10, 10, 5))
        )
        files.append(str(path))
    settings = tmp_path / "settings.json"
    settings.write_text(
        json.dumps(
            {
                "options": {
                    "curr_bed_type": "Textured PEI Plate",
                    "enable_prime_tower": True,
                    "wipe_tower_y": [120],
                }
            }
        )
    )
    command = [
        "slicer",
        "orca",
        "estimate",
        *files,
        "--settings",
        str(settings),
        "--printer",
        "Bambu Lab P1P 0.4 nozzle",
        "--process",
        "0.20mm Standard @BBL P1P",
        "--filament",
        "Generic PLA @BBL P1P",
        "--filament",
        "Generic PETG @BBL P1P",
    ]

    # when
    result = CliRunner().invoke(
        app,
        [
            *command,
            "--material-assignment",
            '{"object_index":0,"filament_slot":1}',
            "--material-assignment",
            '{"object_index":1,"filament_slot":2}',
        ],
    )
    invalid = CliRunner().invoke(
        app,
        [
            *command,
            "--material-assignment",
            '{"object_index":0,"filament_slot":0}',
        ],
    )

    # then
    assert result.exit_code == 0, result.output
    assert {
        item["filament_slot"] for item in json.loads(result.stdout)["filaments"]
    } == {1, 2}
    assert invalid.exit_code == 1
    assert "filament_slot" in invalid.stderr


def test_cli_orca_process_and_filament_options(
    model: Path, tmp_path: Path
) -> None:
    # given
    settings = tmp_path / "settings.json"
    settings.write_text(
        json.dumps({"options": {"wall_loops": 2, "nozzle_temperature": [200]}})
    )
    command = [
        "slicer",
        "orca",
        "slice",
        str(model),
        "--settings",
        str(settings),
    ]

    # when
    result = CliRunner().invoke(
        app,
        [
            *command,
            "--process-options",
            '{"layers_and_perimeters":{"wall_loops":3}}',
            "--filament-options",
            '{"temperature":{"nozzle_temperature":[215]}}',
            "--wall-loops",
            "4",
            "--output-directory",
            str(tmp_path),
        ],
    )
    invalid = CliRunner().invoke(
        app, [*command, "--process-options", '{"unknown":1}']
    )

    # then
    assert result.exit_code == 0, result.output
    output = json.loads(result.stdout)
    assert output["settings"]["wall_loops"] == 4
    assert output["settings"]["nozzle_temperature"] == [215]
    assert Path(output["output_path"]).is_file()
    assert invalid.exit_code == 1
    assert "unknown" in invalid.stderr


def test_cli_prusa_gcode_options(model: Path, tmp_path: Path) -> None:
    # given
    settings = tmp_path / "settings.json"
    settings.write_text(
        json.dumps(
            {"output": str(tmp_path), "options": {"layer_gcode": "; old"}}
        )
    )
    command = [
        "slicer",
        "prusa-fdm",
        "slice",
        str(model),
        "--settings",
        str(settings),
    ]

    # when
    result = CliRunner().invoke(
        app, [*command, "--gcode-options", '{"layer_gcode":"; new marker"}']
    )
    invalid = CliRunner().invoke(
        app, [*command, "--gcode-options", '{"unknown":1}']
    )

    # then
    assert result.exit_code == 0, result.output
    output = json.loads(result.stdout)
    gcode = Path(output["output_path"]).read_text()
    assert "; new marker" in gcode
    assert "; old" not in gcode
    assert invalid.exit_code == 1
    assert "unknown" in invalid.stderr


@pytest.mark.parametrize("backend", ["orca", "prusa-fdm", "prusa-sla"])
def test_cli_applies_and_validates_transform(backend: str, model: Path) -> None:
    # when
    command = ["slicer", backend, "estimate", str(model)]
    original = CliRunner().invoke(app, command)
    scaled = CliRunner().invoke(app, [*command, "--transform", '{"scale":0.5}'])
    invalid = CliRunner().invoke(
        app, [*command, "--transform", '{"scales":0.5}']
    )

    # then
    assert original.exit_code == 0, original.output
    assert scaled.exit_code == 0, scaled.output
    assert (
        json.loads(scaled.stdout)["model_material_g"]
        < json.loads(original.stdout)["model_material_g"]
    )
    assert invalid.exit_code == 1
    assert "scales" in invalid.stderr


def test_cli_without_arguments_shows_help() -> None:
    # when
    result = CliRunner().invoke(app, [])

    # then
    assert result.exit_code == 0
    assert "slicer" in result.stdout
    assert "tool" in result.stdout


def test_backend_requires_slicer_context() -> None:
    # given
    context = typer.Context(typer.main.get_command(app))

    # when / then
    with pytest.raises(typer.BadParameter, match="slicer must be selected"):
        selected_backend(context)


def test_unknown_backend_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    # given
    parent = typer.Context(typer.main.get_command(app), info_name="unknown")
    context = typer.Context(typer.main.get_command(app), parent=parent)

    # when / then
    with pytest.raises(typer.BadParameter, match="slicer must be selected"):
        selected_backend(context)
    with pytest.raises(typer.BadParameter, match="slicer must be selected"):
        get_engine("unknown")
    with pytest.raises(typer.BadParameter, match="slicer must be selected"):
        run("unknown", [], None, "estimate")
    monkeypatch.setitem(
        settings_schema.__globals__, "selected_backend", lambda _: "unknown"
    )
    with pytest.raises(typer.BadParameter, match="slicer must be selected"):
        settings_schema(context)


@pytest.mark.parametrize(
    "slicer", ["orca", "prusa-fdm", "prusa-sla", "dragonfruit"]
)
def test_cli_estimate_and_settings_schema(slicer: str, model: Path) -> None:
    # given
    runner = CliRunner()

    # when
    schema = runner.invoke(app, ["slicer", slicer, "settings-schema"])
    info = runner.invoke(app, ["slicer", slicer, "info", str(model)])
    validation = runner.invoke(
        app, ["slicer", slicer, "validate-configuration", str(model)]
    )
    result = runner.invoke(app, ["slicer", slicer, "estimate", str(model)])

    # then
    assert schema.exit_code == 0
    expected_schema = {
        "orca": TypeAdapter(OrcaSlicerSliceSettingsType).json_schema(),
        "prusa-fdm": PSFDMSliceSettings.model_json_schema(),
        "prusa-sla": PSSLASliceSettings.model_json_schema(),
        "dragonfruit": DragonfruitSliceSettings.model_json_schema(),
    }
    assert json.loads(schema.stdout) == expected_schema[slicer]
    assert info.exit_code == 0
    assert len(json.loads(info.stdout)) == 1
    report = ConfigurationValidation.model_validate_json(validation.stdout)
    assert validation.exit_code == (
        1 if report.errors or not report.fits else 0
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["material_g"] >= 0


def test_cli_reports_invalid_settings(tmp_path: Path) -> None:
    # given
    settings = tmp_path / "settings.json"
    settings.write_text("{")

    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "orca",
            "estimate",
            "model.stl",
            "--settings",
            str(settings),
        ],
    )

    # then
    assert result.exit_code != 0
    assert "json_invalid" in result.stderr


@pytest.mark.parametrize(
    "backend", ["orca", "prusa-fdm", "prusa-sla", "dragonfruit"]
)
@pytest.mark.parametrize("with_override", [False, True])
def test_cli_rejects_unknown_settings(
    backend: str, with_override: bool, model: Path, tmp_path: Path
) -> None:
    # given
    settings = tmp_path / "settings.json"
    values: dict[str, int | str] = {"unknown_setting": 1}
    if backend.startswith("prusa"):
        values["output"] = str(tmp_path)
    settings.write_text(json.dumps(values))
    command = [
        "slicer",
        backend,
        "estimate",
        str(model),
        "--settings",
        str(settings),
    ]
    if with_override:
        command.extend(
            [
                "--layer-height-mm"
                if backend == "dragonfruit"
                else "--layer-height",
                "0.1",
            ]
        )

    # when
    result = CliRunner().invoke(app, command)

    # then
    assert result.exit_code == 1
    assert "unknown_setting" in result.stderr


@pytest.mark.parametrize(
    ("backend", "field"),
    [
        ("orca", "process_options"),
        ("prusa-fdm", "layers_and_perimeters_options"),
        ("prusa-sla", "layers_perimeters_options"),
        ("dragonfruit", "job"),
    ],
)
def test_cli_rejects_unknown_nested_settings(
    backend: str, field: str, model: Path, tmp_path: Path
) -> None:
    # given
    settings = tmp_path / "settings.json"
    settings.write_text(
        json.dumps({"output": str(tmp_path), field: {"unknown_setting": 1}})
    )

    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            backend,
            "estimate",
            str(model),
            "--settings",
            str(settings),
        ],
    )

    # then
    assert result.exit_code == 1
    assert "unknown_setting" in result.stderr


@pytest.mark.parametrize(
    ("backend", "settings"),
    [
        (
            "orca",
            {
                "process_options": {
                    "layers_and_perimeters": {"layer_height": "invalid"}
                }
            },
        ),
        (
            "prusa-fdm",
            {"layers_and_perimeters_options": {"layer_height": "invalid"}},
        ),
        (
            "prusa-sla",
            {"layers_perimeters_options": {"layer_height": "invalid"}},
        ),
        ("dragonfruit", {"job": {"layer_height_mm": "invalid"}}),
    ],
)
def test_cli_validates_nested_model_settings(
    backend: str,
    settings: dict[str, dict[str, str] | dict[str, dict[str, str]]],
    model: Path,
    tmp_path: Path,
) -> None:
    # given
    path = tmp_path / "settings.json"
    data = (
        {"output": str(tmp_path), **settings}
        if backend.startswith("prusa")
        else settings
    )
    path.write_text(json.dumps(data))

    # when
    result = CliRunner().invoke(
        app,
        ["slicer", backend, "estimate", str(model), "--settings", str(path)],
    )

    # then
    assert result.exit_code == 1
    assert "float_parsing" in result.stderr


@pytest.mark.parametrize(
    "backend", ["orca", "prusa-fdm", "prusa-sla", "dragonfruit"]
)
def test_cli_exports_project(backend: str, model: Path, tmp_path: Path) -> None:
    # given
    output = tmp_path / "project.3mf"
    arguments = [
        "slicer",
        backend,
        "export-project",
        str(model),
        "--output",
        str(output),
    ]
    runner = CliRunner()

    # when
    result = runner.invoke(app, arguments)
    duplicate = runner.invoke(app, arguments)

    # then
    assert result.exit_code == 0, result.output
    with ZipFile(output) as archive:
        assert any(name.endswith(".model") for name in archive.namelist())
    assert duplicate.exit_code == 1


@pytest.mark.parametrize("technology", ["fdm", "sla"])
def test_auto_cli_exports_project(
    technology: str, model: Path, tmp_path: Path
) -> None:
    # given
    output = tmp_path / "project.3mf"
    arguments = [
        "slicer",
        "auto",
        "export-project",
        str(model),
        "--output",
        str(output),
        "--technology",
        technology,
        "--printer",
        "Bambu Lab A1 0.4 nozzle"
        if technology == "fdm"
        else "photon_mono_m7_max",
    ]
    runner = CliRunner()

    # when
    result = runner.invoke(app, arguments)
    duplicate = runner.invoke(app, arguments)

    # then
    assert result.exit_code == 0, result.output
    with ZipFile(output) as archive:
        assert any(name.endswith(".model") for name in archive.namelist())
    assert duplicate.exit_code == 1


def test_auto_cli_exports_project_for_printer(
    model: Path, tmp_path: Path
) -> None:
    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "export-project",
            str(model),
            "--output",
            str(tmp_path / "project.3mf"),
            "--printer",
            "photon_mono_m7_max",
        ],
    )

    # then
    assert result.exit_code == 0, result.output


@pytest.mark.parametrize(
    "slicer", ["orca", "prusa-fdm", "prusa-sla", "dragonfruit"]
)
def test_cli_slices_model(slicer: str, model: Path, tmp_path: Path) -> None:
    # given
    settings = tmp_path / "settings.json"
    if slicer == "orca":
        settings.write_text(json.dumps({"outputdir": str(tmp_path)}))
    elif slicer == "prusa-sla":
        settings.write_text(
            json.dumps(
                {
                    "output": str(tmp_path),
                    "options": {
                        "display_pixels_x": 128,
                        "display_pixels_y": 128,
                        "sla_archive_format": "SL1",
                    },
                }
            )
        )
    elif slicer == "dragonfruit":
        settings.write_text(
            json.dumps(
                {
                    "output": str(tmp_path),
                    "job": {
                        "width_px": 128,
                        "height_px": 128,
                        "source_width_px": 128,
                        "source_height_px": 128,
                    },
                }
            )
        )
    else:
        settings.write_text(json.dumps({"output": str(tmp_path)}))

    # when
    result = CliRunner().invoke(
        app,
        ["slicer", slicer, "slice", str(model), "--settings", str(settings)],
    )

    # then
    assert result.exit_code == 0, result.output
    output = Path(json.loads(result.stdout)["output_path"])
    assert output.is_file() and output.stat().st_size > 0
    if slicer == "dragonfruit":
        arguments = [
            "slicer",
            slicer,
            "preview-layers",
            str(output),
            "--output-directory",
            str(tmp_path),
            "--start",
            "2",
            "--stop",
            "0",
            "--step",
            "-1",
        ]
        previews = CliRunner().invoke(app, arguments)
        duplicate = CliRunner().invoke(app, arguments)
        assert previews.exit_code == 0, previews.output
        assert (
            (tmp_path / "layer-1.png")
            .read_bytes()
            .startswith(b"\x89PNG\r\n\x1a\n")
        )
        assert (tmp_path / "layer-2.png").is_file()
        assert duplicate.exit_code == 1


@pytest.mark.parametrize(
    ("backend", "start", "stop", "step"),
    [
        ("dragonfruit", "1", "2", "0"),
        ("dragonfruit", "0", "1", "1"),
        ("dragonfruit", "1", "1", "1"),
    ],
)
def test_cli_rejects_invalid_preview_ranges(
    backend: str, start: str, stop: str, step: str, tmp_path: Path
) -> None:
    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            backend,
            "preview-layers",
            "missing.ctb",
            "--output-directory",
            str(tmp_path),
            "--start",
            start,
            "--stop",
            stop,
            "--step",
            step,
        ],
    )

    # then
    assert result.exit_code == 1
    assert result.stderr


@pytest.mark.parametrize(
    ("backend", "command"),
    [
        ("orca", "preview-layers"),
        ("prusa-fdm", "preview-layers"),
        ("prusa-sla", "preview-layers"),
        ("prusa-sla", "create-project"),
        ("dragonfruit", "create-project"),
    ],
)
def test_cli_hides_unsupported_operations(backend: str, command: str) -> None:
    # given
    runner = CliRunner()

    # when
    help_result = runner.invoke(app, ["slicer", backend, "--help"])
    result = runner.invoke(app, ["slicer", backend, command])

    # then
    assert help_result.exit_code == 0
    assert command not in help_result.stdout
    assert result.exit_code != 0
    assert "No such command" in result.stderr


def test_orca_cli_uses_settings_profile_family(
    model: Path, tmp_path: Path
) -> None:
    # given
    settings = tmp_path / "settings.json"
    settings.write_text(
        OrcaSlicerPrusaSliceSettings(
            printer="Prusa CORE One 0.4 nozzle",
            filaments=["Prusament PLA @CORE One"],
            process="0.20mm SPEED @CORE One 0.4",
        ).model_dump_json(exclude_unset=True)
    )

    # when
    result = CliRunner().invoke(
        app,
        ["slicer", "orca", "estimate", str(model), "--settings", str(settings)],
    )

    # then
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["material_g"] > 0


def test_cli_auto_orients_model(model: Path, tmp_path: Path) -> None:
    # given
    output = tmp_path / "oriented.stl"

    # when
    result = CliRunner().invoke(
        app,
        [
            "tool",
            "auto-orient",
            str(model),
            "--output",
            str(output),
            "--rotate-z",
            "45",
            "--center",
        ],
    )

    # then
    assert result.exit_code == 0, result.output
    assert output.is_file() and output.stat().st_size > 0
    assert Path(json.loads(result.stdout)["output_path"]) == output


def test_cli_repair_and_inspect_3mf(model: Path, tmp_path: Path) -> None:
    # given
    output = tmp_path / "repaired.stl"
    project = tmp_path / "project.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1" name="box"/></resources>'
            '<build><item objectid="1"/></build></model>',
        )

    # when
    runner = CliRunner()
    repaired = runner.invoke(
        app, ["tool", "repair", str(model), "--output", str(output)]
    )
    inspected = runner.invoke(app, ["tool", "inspect-3mf", str(project)])
    validated = runner.invoke(app, ["tool", "validate-geometry", str(model)])
    duplicate = runner.invoke(
        app, ["tool", "repair", str(model), "--output", str(output)]
    )

    # then
    assert repaired.exit_code == 0, repaired.output
    assert output.is_file()
    assert inspected.exit_code == 0, inspected.output
    assert json.loads(inspected.stdout)["objects"][0]["name"] == "box"
    assert validated.exit_code == 0, validated.output
    assert "checked" in json.loads(validated.stdout)
    assert duplicate.exit_code != 0


def test_cli_thumbnail(model: Path, tmp_path: Path) -> None:
    # given
    output = tmp_path / "thumbnail.png"
    directory = CliRunner().invoke(
        app, ["tool", "thumbnail", str(model), "--output", str(tmp_path)]
    )
    assert directory.exit_code == 0, directory.output
    assert (tmp_path / f"{model.stem}.png").is_file()

    # when
    runner = CliRunner()
    args = [
        "tool",
        "thumbnail",
        str(model),
        "--output",
        str(output),
        "--width",
        "200",
        "--height",
        "100",
        "--model-color",
        "255",
        "0",
        "0",
        "--background",
        "1",
        "2",
        "3",
        "0",
    ]
    result = runner.invoke(app, args)
    duplicate = runner.invoke(app, args)

    # then
    assert result.exit_code == 0, result.output
    png = output.read_bytes()
    assert png.startswith(b"\x89PNG\r\n\x1a\n")
    assert struct.unpack_from(">II", png, 16) == (200, 100)
    pixels = png_pixels(png)
    assert bytes((1, 2, 3, 0)) in pixels
    assert any(
        pixels[i] > 0 and pixels[i + 1 : i + 4] == b"\x00\x00\xff"
        for i in range(len(pixels) - 3)
    )
    assert duplicate.exit_code != 0


def test_cli_project_preview_and_gcode(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "pysl1c3r.utils.project_3mf.xml.MODEL_STRUCTURE_TEXT_LIMIT", 4
    )
    # given
    project = tmp_path / "project.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            '<resources><object id="1" thumbnail="../Metadata/preview.png">'
            '<mesh><vertices>        <vertex x="0" y="0" z="0"/></vertices>'
            '<triangles>        <triangle v1="0" v2="0" v3="0"/></triangles></mesh></object>'
            '</resources><build><item objectid="1"/></build></model>',
        )
        archive.writestr("Metadata/preview.png", b"\x89PNG\r\n\x1a\nexample")
    gcode = tmp_path / "model.gcode"
    gcode.write_text(
        "G90\nM83\n;LAYER_CHANGE\nG1 Z0.2 F1200\nG1 X1 Y2\n"
        "G1 X11 Y2 E1\nT1\nG1 X11 Y12 E1\n"
    )
    extracted = tmp_path / "extracted.png"
    rendered = tmp_path / "rendered.png"

    # when
    runner = CliRunner()
    default = runner.invoke(app, ["tool", "3mf-preview", str(project)])
    assert default.exit_code == 0, default.output
    assert (
        tmp_path / "project.preview-0.png"
    ).read_bytes() == b"\x89PNG\r\n\x1a\nexample"
    preview = runner.invoke(
        app, ["tool", "3mf-preview", str(project), "--output", str(extracted)]
    )
    missing = runner.invoke(
        app,
        [
            "tool",
            "3mf-preview",
            str(project),
            "--output",
            str(extracted),
            "--index",
            "9",
        ],
    )
    estimates = runner.invoke(app, ["tool", "3mf-estimate", str(project)])
    gcode_preview = runner.invoke(
        app,
        [
            "tool",
            "gcode-preview",
            str(gcode),
            "--no-legend",
            "--output",
            str(rendered),
            "--width",
            "96",
            "--height",
            "64",
        ],
    )

    # then
    assert preview.exit_code == 0, preview.output
    assert extracted.read_bytes() == b"\x89PNG\r\n\x1a\nexample"
    assert missing.exit_code != 0
    assert estimates.exit_code == 0 and json.loads(estimates.stdout) is None
    assert gcode_preview.exit_code == 0, gcode_preview.output
    assert struct.unpack_from(">II", rendered.read_bytes(), 16) == (96, 64)


def test_cli_sets_project_preview(model: Path, tmp_path: Path) -> None:
    # given
    config = tmp_path / "project.json"
    config.write_text(
        json.dumps(
            {
                "plates": [
                    {
                        "plate_id": 1,
                        "objects": [{"parts": [{"file_path": str(model)}]}],
                    }
                ]
            }
        )
    )
    project = tmp_path / "project.3mf"
    image = tmp_path / "image.png"
    updated = tmp_path / "updated.3mf"
    extracted = tmp_path / "extracted.png"
    runner = CliRunner()
    assert (
        runner.invoke(
            app,
            [
                "slicer",
                "orca",
                "create-project",
                str(config),
                "--output",
                str(project),
            ],
        ).exit_code
        == 0
    )
    assert (
        runner.invoke(
            app, ["tool", "thumbnail", str(model), "--output", str(image)]
        ).exit_code
        == 0
    )

    # when
    result = runner.invoke(
        app,
        [
            "tool",
            "3mf-set-preview",
            str(project),
            str(image),
            "--output",
            str(updated),
        ],
    )
    preview = runner.invoke(
        app, ["tool", "3mf-preview", str(updated), "--output", str(extracted)]
    )
    duplicate = runner.invoke(
        app,
        [
            "tool",
            "3mf-set-preview",
            str(project),
            str(image),
            "--output",
            str(updated),
        ],
    )

    # then
    assert result.exit_code == 0, result.output
    assert preview.exit_code == 0, preview.output
    assert extracted.read_bytes() == image.read_bytes()
    assert duplicate.exit_code != 0


def test_cli_reads_saved_3mf_estimate(tmp_path: Path) -> None:
    # given
    project = tmp_path / "sliced.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr(
            "3D/3dmodel.model",
            '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>',
        )
        archive.writestr(
            "Metadata/slice_info.config",
            '<config><plate><metadata key="index" value="1"/>'
            '<metadata key="prediction" value="3700"/>'
            '<warning msg="bed_temperature_too_high_than_filament" level="3" error_code="1000C001"/>'
            '<metadata key="weight" value="32.5"/></plate></config>',
        )

    # when
    result = CliRunner().invoke(app, ["tool", "3mf-estimate", str(project)])

    # then
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)[0]["estimated_print_time"] == 3700
    assert json.loads(result.stdout)[0]["material_g"] == 32.5
    assert json.loads(result.stdout)[0]["warnings"] == [
        {
            "plate_id": 1,
            "message": "bed_temperature_too_high_than_filament",
            "level": 3,
            "code": "1000C001",
            "source": "slice_info",
            "sources": ["slice_info"],
        }
    ]

    settings = tmp_path / "estimates.json"
    settings.write_text('[{"plate_id":1,"estimated_print_time":42}]')
    output = tmp_path / "updated.3mf"
    saved = CliRunner().invoke(
        app,
        [
            "tool",
            "3mf-set-estimate",
            str(project),
            str(settings),
            "--output",
            str(output),
        ],
    )
    assert saved.exit_code == 0, saved.output
    reread = CliRunner().invoke(app, ["tool", "3mf-estimate", str(output)])
    assert json.loads(reread.stdout)[0]["estimated_print_time"] == 42
    assert json.loads(reread.stdout)[0]["material_g"] == 32.5
    settings.write_text('[{"plate_id":1,"material":3}]')
    unknown = CliRunner().invoke(
        app,
        [
            "tool",
            "3mf-set-estimate",
            str(project),
            str(settings),
            "--output",
            str(tmp_path / "unknown.3mf"),
        ],
    )
    assert unknown.exit_code == 1
    assert "material" in unknown.stderr
    settings.write_text("invalid JSON")
    invalid = CliRunner().invoke(
        app,
        [
            "tool",
            "3mf-set-estimate",
            str(project),
            str(settings),
            "--output",
            str(tmp_path / "invalid.3mf"),
        ],
    )
    assert invalid.exit_code == 1


@pytest.mark.parametrize("backend", ["orca", "prusa-fdm"])
def test_cli_create_project_and_normalize(
    backend: str, model: Path, tmp_path: Path
) -> None:
    # given
    config = tmp_path / "project.json"
    config.write_text(
        json.dumps(
            {
                "plates": [
                    {
                        "plate_id": 1,
                        "objects": [{"parts": [{"file_path": str(model)}]}],
                    }
                ]
            }
        )
    )
    project = tmp_path / "project.3mf"
    normalized = tmp_path / "normalized.3mf"
    runner = CliRunner()

    # when
    created = runner.invoke(
        app,
        [
            "slicer",
            backend,
            "create-project",
            str(config),
            "--output",
            str(project),
        ],
    )
    converted = runner.invoke(
        app,
        ["tool", "normalize-3mf", str(project), "--output", str(normalized)],
    )

    # then
    assert created.exit_code == 0, created.output
    assert project.is_file()
    if backend == "orca":
        assert converted.exit_code == 0, converted.output
        assert normalized.is_file()
    else:
        assert converted.exit_code != 0
        assert "unsupported number of plates" in converted.output


@pytest.mark.parametrize("backend", ["auto", "orca", "prusa-fdm"])
def test_cli_create_project_rejects_unknown_printer_settings(
    backend: str, model: Path, tmp_path: Path
) -> None:
    # given
    config = tmp_path / "project.json"
    config.write_text(
        json.dumps(
            {
                "printer": {"profile": "Bambu Lab P1P", "technolgy": "SLA"},
                "plates": [
                    {
                        "plate_id": 1,
                        "objects": [{"parts": [{"file_path": str(model)}]}],
                    }
                ],
            }
        )
    )
    output = tmp_path / "project.3mf"

    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            backend,
            "create-project",
            str(config),
            "--output",
            str(output),
        ],
    )

    # then
    assert result.exit_code == 1
    assert "technolgy" in result.stderr
    assert not output.exists()


@pytest.mark.parametrize(
    "printer", ["Bambu Lab P1P", "Bambu Lab A1 0.4 nozzle"]
)
def test_auto_create_project(printer: str, model: Path, tmp_path: Path) -> None:
    # given
    config = tmp_path / "project.json"
    config.write_text(
        json.dumps(
            {
                "printer": {"profile": printer},
                "plates": [
                    {
                        "plate_id": 1,
                        "objects": [{"parts": [{"file_path": str(model)}]}],
                    }
                ],
            }
        )
    )
    output = tmp_path / "project.3mf"
    args = [
        "slicer",
        "auto",
        "create-project",
        str(config),
        "--output",
        str(output),
    ]

    # when
    created = CliRunner().invoke(app, args)
    repeated = CliRunner().invoke(app, args)
    conflicting = CliRunner().invoke(
        app, [*args, "--printer", "Anycubic M7 Max"]
    )

    # then
    assert created.exit_code == 0, created.output
    assert output.is_file()
    inspected = CliRunner().invoke(app, ["slicer", "auto", "info", str(output)])
    assert inspected.exit_code == 0, inspected.output
    assert repeated.exit_code != 0
    assert conflicting.exit_code != 0
    assert "conflicts" in conflicting.output


@pytest.mark.parametrize(
    "printer", ["Bambu Lab P1P", "Bambu Lab A1 0.4 nozzle"]
)
@pytest.mark.parametrize("technology", [None, "FFF"])
def test_auto_create_project_saves_explicit_printer(
    printer: str, technology: Literal["FFF"] | None, model: Path, tmp_path: Path
) -> None:
    # given
    config = tmp_path / "project.json"
    config.write_text(
        json.dumps(
            {
                "printer": {"technology": technology} if technology else None,
                "plates": [
                    {
                        "plate_id": 1,
                        "objects": [{"parts": [{"file_path": str(model)}]}],
                    }
                ],
            }
        )
    )
    output = tmp_path / "project.3mf"
    runner = CliRunner()

    # when
    created = runner.invoke(
        app,
        [
            "slicer",
            "auto",
            "create-project",
            str(config),
            "--printer",
            printer,
            "--output",
            str(output),
        ],
    )

    # then
    assert created.exit_code == 0, created.output
    project = inspect_3mf_structure(output)
    assert any(item.profile == printer for item in project.printers)
    inspected = runner.invoke(app, ["slicer", "auto", "info", str(output)])
    assert inspected.exit_code == 0, inspected.output
    arguments = ["slicer", "auto", "estimate", str(output)]
    if printer == "Bambu Lab P1P":
        arguments.extend(["--material-profile", "Bambu PLA"])
    estimate = runner.invoke(app, arguments)
    assert estimate.exit_code == 0, estimate.output
    assert json.loads(estimate.stdout)["estimated_print_time"] > 0
    original = Project3MFCreate.model_validate_json(config.read_bytes())
    original_printer = original.printer
    python_output = tmp_path / "python-project.3mf"
    Slicer(
        printer=TypeAdapter(PrinterProfile).validate_python(printer)
    ).create_project(original, output_file_path=python_output)
    assert original.printer is original_printer
    assert any(
        item.profile == printer
        for item in inspect_3mf_structure(python_output).printers
    )


def test_auto_create_project_rejects_conflicting_technology(
    model: Path, tmp_path: Path
) -> None:
    # given
    config = tmp_path / "project.json"
    config.write_text(
        json.dumps(
            {
                "printer": {"technology": "SLA"},
                "plates": [
                    {
                        "plate_id": 1,
                        "objects": [{"parts": [{"file_path": str(model)}]}],
                    }
                ],
            }
        )
    )
    output = tmp_path / "project.3mf"

    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "create-project",
            str(config),
            "--printer",
            "Bambu Lab A1 0.4 nozzle",
            "--output",
            str(output),
        ],
    )

    # then
    assert result.exit_code != 0
    assert "technology conflicts" in result.output
    assert not output.exists()


@pytest.mark.parametrize(
    ("profile", "message"),
    [
        (None, "Provide a supported printer"),
        ("unknown printer", "Unsupported project printer profile"),
        ("Anycubic M7 Max", "Project creation is not supported"),
    ],
)
def test_auto_create_project_requires_supported_printer(
    profile: str | None, message: str, model: Path, tmp_path: Path
) -> None:
    # given
    config = tmp_path / "project.json"
    config.write_text(
        json.dumps(
            {
                "printer": {"profile": profile} if profile else None,
                "plates": [
                    {
                        "plate_id": 1,
                        "objects": [{"parts": [{"file_path": str(model)}]}],
                    }
                ],
            }
        )
    )

    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "create-project",
            str(config),
            "--output",
            str(tmp_path / "project.3mf"),
        ],
    )

    # then
    assert result.exit_code != 0
    assert message in result.output


def test_auto_create_project_respects_source(
    model: Path, tmp_path: Path
) -> None:
    # given
    config = tmp_path / "project.json"
    config.write_text(
        json.dumps(
            {
                "printer": {
                    "source": "prusa",
                    "profile": "Prusa CORE One 0.4 nozzle",
                },
                "plates": [
                    {
                        "plate_id": 1,
                        "objects": [{"parts": [{"file_path": str(model)}]}],
                    }
                ],
            }
        )
    )
    output = tmp_path / "project.3mf"
    runner = CliRunner()

    # when
    created = runner.invoke(
        app,
        [
            "slicer",
            "auto",
            "create-project",
            str(config),
            "--output",
            str(output),
        ],
    )
    inspected = runner.invoke(app, ["tool", "inspect-3mf", str(output)])

    # then
    assert created.exit_code == 0, created.output
    assert inspected.exit_code == 0, inspected.output
    assert json.loads(inspected.stdout)["application"].startswith("PrusaSlicer")

    # when
    config.write_text(
        config.read_text()
        .replace("prusa", "bambu-compatible")
        .replace("Prusa CORE One 0.4 nozzle", "Bambu Lab P1P")
    )
    incompatible = runner.invoke(
        app,
        [
            "slicer",
            "auto",
            "create-project",
            str(config),
            "--output",
            str(tmp_path / "incompatible.3mf"),
        ],
    )

    # then
    assert incompatible.exit_code != 0
    assert (
        "Unsupported project printer profile: Bambu Lab P1P"
        in incompatible.output
    )


def test_cli_paint_project(model: Path, tmp_path: Path) -> None:
    # given
    config = tmp_path / "project.json"
    config.write_text(
        json.dumps(
            {
                "material_slots": [
                    {"slot": 1, "color": "#FF0000"},
                    {"slot": 2, "color": "#00FF00"},
                ],
                "plates": [
                    {
                        "plate_id": 1,
                        "objects": [{"parts": [{"file_path": str(model)}]}],
                    }
                ],
            }
        )
    )
    source = tmp_path / "project.3mf"
    output = tmp_path / "painted.3mf"
    runner = CliRunner()
    created = runner.invoke(
        app,
        [
            "slicer",
            "orca",
            "create-project",
            str(config),
            "--output",
            str(source),
        ],
    )
    assert created.exit_code == 0, created.output
    inspection = runner.invoke(app, ["tool", "inspect-3mf", str(source)])
    mesh = json.loads(inspection.stdout)["instances"][0]["placed_objects"][0]

    # when
    painted = runner.invoke(
        app,
        [
            "tool",
            "paint-3mf",
            str(source),
            "--output",
            str(output),
            "--model-path",
            mesh["model_path"],
            "--object-id",
            str(mesh["object_id"]),
            "--triangle",
            "0",
            "--material-slot",
            "2",
        ],
    )

    # then
    assert painted.exit_code == 0, painted.output
    with ZipFile(output) as archive:
        assert b'paint_color="8"' in archive.read(mesh["model_path"])


@pytest.mark.parametrize("technology", ["fdm", "sla"])
def test_cli_auto_estimate_matches_python(
    technology: Literal["fdm", "sla"], model: Path
) -> None:
    # given
    profile_args: list[str] = []
    if technology == "fdm":
        settings = AutoSliceSettings(
            layer_height_mm=0.1,
            material_profile="Prusament PLA @CORE One",
            process_profile="0.20mm SPEED @CORE One 0.4",
        )
        engine = Slicer(printer="Prusa CORE One 0.4 nozzle")
        profile_args = [
            "--printer",
            "Prusa CORE One 0.4 nozzle",
            "--material-profile",
            "Prusament PLA @CORE One",
            "--process-profile",
            "0.20mm SPEED @CORE One 0.4",
        ]
    else:
        settings = AutoSliceSettings(layer_height_mm=0.1)
        engine = Slicer(printer="photon_mono_m7_max")
        profile_args = ["--printer", "photon_mono_m7_max"]
    expected = engine.estimate(model, settings=settings)

    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "estimate",
            str(model),
            "--technology",
            technology,
            "--layer-height",
            "0.1",
            *profile_args,
        ],
    )
    missing = CliRunner().invoke(
        app, ["slicer", "auto", "estimate", str(model)]
    )

    # then
    assert result.exit_code == 0, result.output
    estimate = json.loads(result.stdout)
    assert estimate["material_g"] == pytest.approx(expected.material_g)
    assert estimate["estimated_print_time"] == pytest.approx(
        expected.estimated_print_time
    )
    assert missing.exit_code != 0


def test_cli_auto_slice_and_validation(model: Path, tmp_path: Path) -> None:
    # given
    runner = CliRunner()

    # when
    result = runner.invoke(
        app,
        [
            "slicer",
            "auto",
            "slice",
            str(model),
            "--technology",
            "fdm",
            "--printer",
            "Prusa CORE One 0.4 nozzle",
            "--material-profile",
            "Prusament PLA @CORE One",
            "--process-profile",
            "0.20mm SPEED @CORE One 0.4",
            "--output-directory",
            str(tmp_path),
        ],
    )
    invalid = runner.invoke(
        app,
        [
            "slicer",
            "auto",
            "estimate",
            str(model),
            "--technology",
            "fdm",
            "--layer-height",
            "0",
        ],
    )

    # then
    assert result.exit_code == 0, result.output
    assert Path(json.loads(result.stdout)["output_path"]).is_file()
    assert invalid.exit_code != 0


def test_cli_rejects_malformed_3mf(tmp_path: Path) -> None:
    # given
    project = tmp_path / "broken.3mf"
    with ZipFile(project, "w") as archive:
        archive.writestr("3D/3dmodel.model", "<broken")

    # when
    result = CliRunner().invoke(app, ["tool", "inspect-3mf", str(project)])

    # then
    assert result.exit_code == 1
    assert "unclosed token" in result.stderr

    auto = CliRunner().invoke(app, ["slicer", "auto", "info", str(project)])
    assert auto.exit_code == 1
    assert "Provide a supported printer" in auto.stderr


def test_auto_selects_printer_and_rejects_missing_or_conflicting_input(
    model: Path,
) -> None:
    # given
    fdm = Slicer(printer="Prusa CORE One 0.4 nozzle")
    sla = Slicer(printer="photon_mono_m7_max")
    backend = fdm.select((model,), AutoSliceSettings(layer_height_mm=0.2))

    # when
    info = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "info",
            str(model),
            "--printer",
            "Prusa CORE One 0.4 nozzle",
        ],
    )
    estimate = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "estimate",
            str(model),
            "--printer",
            "Prusa CORE One 0.4 nozzle",
            "--material-profile",
            "Prusament PLA @CORE One",
            "--process-profile",
            "0.20mm SPEED @CORE One 0.4",
        ],
    )
    incompatible = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "estimate",
            str(model),
            "--printer",
            "Prusa CORE One 0.4 nozzle",
            "--process-profile",
            "0.20mm Standard @MK4",
        ],
    )
    default_estimate = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "estimate",
            str(model),
            "--printer",
            "Prusa CORE One 0.4 nozzle",
            "--layer-height",
            "0.2",
        ],
    )
    validation = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "validate-configuration",
            str(model),
            "--printer",
            "Prusa CORE One 0.4 nozzle",
        ],
    )
    conflict = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "info",
            str(model),
            "--printer",
            "photon_mono_m7_max",
            "--technology",
            "fdm",
        ],
    )

    # then
    assert fdm.technology == "fdm"
    assert isinstance(backend, OrcaSlicer)
    assert backend.slicer_settings.printer == "Prusa CORE One 0.4 nozzle"
    assert sla.technology == "sla"
    assert info.exit_code == 0, info.output
    assert estimate.exit_code == 0, estimate.output
    assert json.loads(estimate.stdout)["material_g"] == pytest.approx(
        fdm.estimate(
            model,
            settings=AutoSliceSettings(
                material_profile="Prusament PLA @CORE One",
                process_profile="0.20mm SPEED @CORE One 0.4",
            ),
        ).material_g
    )
    assert incompatible.exit_code == 1
    assert default_estimate.exit_code == 0, default_estimate.output
    assert json.loads(default_estimate.stdout)["material_g"] == pytest.approx(
        fdm.estimate(
            model, settings=AutoSliceSettings(layer_height_mm=0.2)
        ).material_g
    )
    assert validation.exit_code == 0
    assert not json.loads(validation.stdout)["errors"]
    assert "incompatible" in incompatible.stderr
    assert conflict.exit_code == 1
    assert "requires SLA" in conflict.stderr
    with pytest.raises(ValueError, match="Provide a supported printer"):
        Slicer().info(model)
    unknown = CliRunner().invoke(
        app,
        ["slicer", "auto", "info", str(model), "--printer", "unknown printer"],
    )
    assert unknown.exit_code != 0

    with pytest.raises(ValueError, match="incompatible"):
        fdm.estimate(
            model,
            settings=AutoSliceSettings(process_profile="0.20mm Standard @MK4"),
        )


def test_auto_reads_printer_from_projects() -> None:
    # given
    fixtures = Path(__file__).parents[2] / "test_data" / "models" / "three_mf"
    bambu = fixtures / "kuwait-multiplate.3mf"
    prusa = fixtures / "prusa-fdm-roundtrip.3mf"
    dual = fixtures / "bambu-auto-pa-line-dual.3mf"

    # when
    slicer = Slicer()
    bambu_engine = slicer.select((bambu,))
    selected = Slicer(printer="Bambu Lab A1 0.4 nozzle").select((bambu,))
    prusa_engine = slicer.select((prusa,))
    validation = slicer.validate_configuration(prusa)
    bambu_validation = slicer.validate_configuration(
        bambu, settings=AutoSliceSettings(plate_id=1)
    )
    result = CliRunner().invoke(
        app, ["slicer", "auto", "validate-configuration", str(prusa)]
    )
    bambu_result = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "validate-configuration",
            str(bambu),
            "--plate-id",
            "1",
        ],
    )

    # then
    assert isinstance(bambu_engine, OrcaSlicer)
    assert isinstance(selected, OrcaSlicer)
    assert selected.slicer_settings == bambu_engine.slicer_settings
    assert isinstance(prusa_engine, PrusaSlicer)
    assert validation.fits and not validation.errors
    assert any(
        "raft_first_layer_expansion" in error
        for error in bambu_validation.errors
    )
    assert result.exit_code == 0, result.output
    assert bambu_result.exit_code == 1
    assert "raft_first_layer_expansion" in bambu_result.stdout
    with pytest.raises(ValueError, match="conflicts"):
        Slicer(printer="Prusa CORE One 0.4 nozzle").select((bambu,))
    with pytest.raises(ValueError, match="conflicting slicer settings"):
        slicer.select((bambu, prusa))
    with pytest.raises(ValueError, match="technology conflicts"):
        Slicer(technology="sla").select((bambu,))
    dual_engine = slicer.select((dual,))
    assert isinstance(dual_engine, OrcaSlicer)
    assert dual_engine.slicer_settings.printer == "Bambu Lab H2D 0.4 nozzle"


def test_auto_checks_project_settings_source_without_printer(
    tmp_path: Path,
) -> None:
    # given
    model_xml = '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>'
    prusa = tmp_path / "prusa.3mf"
    bambu = tmp_path / "bambu.3mf"
    for path, settings_path, settings in (
        (prusa, "Metadata/Slic3r_PE.config", "; layer_height = 0.15\n"),
        (bambu, "Metadata/project_settings.config", '{"layer_height":"0.2"}'),
    ):
        with ZipFile(path, "w") as archive:
            archive.writestr("3D/3dmodel.model", model_xml)
            archive.writestr(settings_path, settings)

    # when / then
    inspected = CliRunner().invoke(app, ["tool", "inspect-3mf", str(prusa)])
    assert inspected.exit_code == 0
    assert json.loads(inspected.stdout)["settings_sources"] == ["prusa"]
    prusa_engine = Slicer(printer="Bambu Lab P1P").select((prusa,))
    assert isinstance(prusa_engine, PrusaSlicer)
    assert prusa_engine.slicer_settings.printer_profile == "Bambu Lab P1P"
    bambu_slicer = Slicer(printer="Bambu Lab A1 0.4 nozzle").select((bambu,))
    assert isinstance(bambu_slicer, OrcaSlicer)
    assert bambu_slicer.slicer_settings.printer == "Bambu Lab A1 0.4 nozzle"
    with pytest.raises(ValueError, match="Unsupported project printer profile"):
        Slicer(printer="Bambu Lab P1P").select((bambu,))
    with pytest.raises(ValueError):
        Slicer(printer="Bambu Lab A1 0.4 nozzle").select((prusa,))
    with pytest.raises(ValueError, match="conflicting slicer settings"):
        Slicer(printer="Bambu Lab P1P").select((prusa, bambu))


@pytest.mark.parametrize(
    ("printer", "fdm"),
    [
        ("Bambu Lab P1P", True),
        ("Prusa CORE One 0.4 nozzle", True),
        ("Anycubic M7 Max", False),
        ("photon_mono_m7_max", False),
    ],
)
def test_auto_cli_common_print_settings(
    printer: str, fdm: bool, model: Path
) -> None:
    # given
    options = ["--infill-density", "15", "--perimeters", "2"] if fdm else []
    supports = printer == "Anycubic M7 Max"
    settings = AutoSliceSettings(
        infill_density_percent=15 if fdm else None,
        perimeters=2 if fdm else None,
        supports=supports,
    )

    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "estimate",
            str(model),
            "--printer",
            printer,
            "--supports" if supports else "--no-supports",
            *options,
        ],
    )
    expected = Slicer(
        printer=TypeAdapter(PrinterProfile).validate_python(printer)
    ).estimate(model, settings=settings)

    # then
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["material_g"] == pytest.approx(
        expected.material_g
    )


@pytest.mark.parametrize("printer", ["Anycubic M7 Max", "photon_mono_m7_max"])
@pytest.mark.parametrize("option", ["--infill-density", "--perimeters"])
def test_auto_rejects_fdm_settings_for_sla(
    printer: str, option: str, model: Path
) -> None:
    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "estimate",
            str(model),
            "--printer",
            printer,
            option,
            "2",
        ],
    )

    # then
    assert result.exit_code == 1
    assert "only supported for FDM" in result.stderr


@pytest.mark.parametrize(
    ("option", "value"), [("--infill-density", "101"), ("--perimeters", "0")]
)
def test_auto_rejects_invalid_common_settings(
    option: str, value: str, model: Path
) -> None:
    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "estimate",
            str(model),
            "--printer",
            "Bambu Lab P1P",
            option,
            value,
        ],
    )

    # then
    assert result.exit_code == 1


@pytest.mark.parametrize(
    "option",
    ["--printer", "--technology", "--material-profile", "--process-profile"],
)
def test_auto_rejects_unknown_profiles(option: str, model: Path) -> None:
    # when
    result = CliRunner().invoke(
        app, ["slicer", "auto", "estimate", str(model), option, "unknown"]
    )

    # then
    assert result.exit_code == 2
    assert "Invalid value" in result.output
    assert len(result.output) < 800


def test_orca_rejects_unknown_printer(model: Path) -> None:
    # when
    result = CliRunner().invoke(
        app, ["slicer", "orca", "estimate", str(model), "--printer", "unknown"]
    )

    # then
    assert result.exit_code == 2
    assert "Invalid value" in result.output


@pytest.mark.parametrize(
    ("backend", "option"),
    [
        ("prusa-fdm", "--printer-profile"),
        ("prusa-sla", "--material-profile"),
        ("prusa-fdm", "--print-profile"),
        ("orca", "--filament"),
        ("orca", "--process"),
    ],
)
def test_backend_rejects_unknown_profile(
    backend: str, option: str, model: Path
) -> None:
    result = CliRunner().invoke(
        app, ["slicer", backend, "estimate", str(model), option, "unknown"]
    )
    assert result.exit_code == 2
    assert "Invalid value" in result.output
    assert len(result.output) < 800


def test_auto_rejects_unknown_python_settings() -> None:
    # when / then
    with pytest.raises(ValidationError, match="supports_typo"):
        AutoSliceSettings.model_validate_json('{"supports_typo":true}')


def test_auto_uses_prusa_profiles(model: Path, tmp_path: Path) -> None:
    # given
    fdm = Slicer(printer="Bambu Lab P1P")
    sla = Slicer(printer="Anycubic M7 Max")

    # when / then
    assert fdm.estimate(model).material_g > 0
    assert sla.estimate(model).material_g > 0
    settings = AutoSliceSettings(layer_height_mm=0.1, output_directory=tmp_path)
    assert fdm.validate_configuration(model, settings=settings).fits
    assert fdm.slice(model, settings=settings).output_path.is_file()
    with pytest.raises(ValueError, match="incompatible"):
        sla.slice(model, settings=settings)
    resin = AutoSliceSettings(layer_height_mm=0.05, output_directory=tmp_path)
    assert sla.validate_configuration(model, settings=resin).fits
    assert sla.slice(model, settings=resin).output_path.is_file()
    with pytest.raises(ValueError, match="requires FDM"):
        Slicer(printer="Bambu Lab P1P", technology="sla")
    with pytest.raises(ValueError, match="requires SLA"):
        Slicer(printer="Anycubic M7 Max", technology="fdm")


@pytest.mark.parametrize(
    "arguments",
    [
        ["tool", "gcode-preview", "missing.gcode", "--output", "out.png"],
        ["tool", "3mf-estimate", "missing.3mf"],
        [
            "tool",
            "paint-3mf",
            "missing.3mf",
            "--output",
            "out.3mf",
            "--model-path",
            "3D/3dmodel.model",
            "--object-id",
            "1",
            "--triangle",
            "0",
            "--material-slot",
            "1",
        ],
        ["tool", "validate-geometry", "missing.stl"],
        ["tool", "info", "missing.stl"],
        ["tool", "auto-orient", "missing.stl", "--output", "out.stl"],
        ["slicer", "orca", "info", "missing.stl"],
        [
            "slicer",
            "auto",
            "export-project",
            "missing.stl",
            "--output",
            "out.3mf",
        ],
        [
            "slicer",
            "orca",
            "export-project",
            "missing.stl",
            "--output",
            "out.stl",
        ],
        [
            "slicer",
            "dragonfruit",
            "preview-layers",
            "missing.ctb",
            "--output-directory",
            "missing-dir",
            "--start",
            "1",
            "--stop",
            "2",
        ],
        [
            "slicer",
            "orca",
            "create-project",
            "missing.json",
            "--output",
            "out.3mf",
        ],
    ],
)
def test_cli_reports_missing_input(arguments: list[str]) -> None:
    # when
    result = CliRunner().invoke(app, arguments)

    # then
    assert result.exit_code == 1
    assert result.stderr


def test_cli_tool_info(model: Path) -> None:
    # when
    result = CliRunner().invoke(app, ["tool", "info", str(model)])

    # then
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["volume"] > 0


def test_auto_rejects_profiles_without_matching_printer(model: Path) -> None:
    # given
    fdm = Slicer(technology="fdm")
    sla = Slicer(printer="photon_mono_m7_max")
    settings = AutoSliceSettings(material_profile="Prusament PLA @CORE One")

    # when / then
    with pytest.raises(ValueError, match="Provide a supported printer"):
        fdm.estimate(model, settings=settings)
    with pytest.raises(ValueError, match="not supported for SLA"):
        sla.estimate(model, settings=settings)


def test_auto_sla_printer_and_common_settings(
    model: Path, tmp_path: Path
) -> None:
    # given
    sla = Slicer(printer="sonic_mega_8k_v2")
    settings = AutoSliceSettings(layer_height_mm=0.1, output_directory=tmp_path)

    # when
    validation = sla.validate_configuration(model, settings=settings)
    estimate = sla.estimate(model)
    result = sla.slice(model, settings=settings)

    # then
    assert validation.fits
    assert estimate.material_g > 0
    assert result.output_path.is_file()
    with pytest.raises(ValueError, match="Plate selection is not supported"):
        sla.estimate(model, settings=AutoSliceSettings(plate_id=1))
    with pytest.raises(ValueError, match="requires FDM"):
        Slicer(technology="sla", printer="Prusa CORE One 0.4 nozzle")


def test_auto_fdm_checks_configuration_before_slice(model: Path) -> None:
    # given
    fdm = Slicer(printer="Prusa CORE One 0.4 nozzle")

    # when / then
    assert isinstance(fdm.select((model,)), OrcaSlicer)
    with pytest.raises(ValueError, match="Provide a supported printer"):
        Slicer(technology="fdm").select((model,))
    with pytest.raises(ValueError, match="incompatible"):
        fdm.slice(
            model,
            settings=AutoSliceSettings(process_profile="0.20mm Standard @MK4"),
        )


def test_auto_requires_missing_printer_profile(model: Path) -> None:
    # given
    slicer = Slicer(printer="Prusa MINI 0.4 nozzle")

    # when / then
    with pytest.raises(
        ValueError, match="Provide supported material and process"
    ):
        slicer.estimate(model)
    with pytest.raises(
        ValueError, match="Provide supported material and process"
    ):
        slicer.validate_configuration(model)
    with pytest.raises(
        ValueError, match="Provide supported material and process"
    ):
        slicer.slice(model)
    assert (
        slicer.estimate(
            model,
            settings=AutoSliceSettings(material_profile="Prusa Generic PLA"),
        ).material_g
        > 0
    )


def test_auto_rejects_invalid_python_technology() -> None:
    # when
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            'from pysl1c3r import Slicer; Slicer(technology="invalid")',
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    # then
    assert result.returncode != 0
    assert "literal_error" in result.stderr


@pytest.mark.parametrize(
    "backend", ["orca", "prusa-fdm", "prusa-sla", "dragonfruit"]
)
def test_cli_backend_options_override_settings_file(
    backend: str, model: Path, tmp_path: Path
) -> None:
    # given
    if backend == "orca":
        data = {
            "process_options": {
                "layers_and_perimeters": {"layer_height": 0.3, "wall_loops": 3}
            },
            "options": {
                "layer_height": 0.25,
                "wall_loops": 2,
                "sparse_infill_density": 20,
                "enable_support": True,
            },
        }
        options = [
            "--options",
            '{"layer_height":0.2,"top_shell_layers":3}',
            "--layer-height",
            "0.1",
            "--sparse-infill-density",
            "15%",
            "--wall-loops",
            "4",
            "--no-supports",
        ]
    elif backend == "prusa-fdm":
        data = {
            "output": str(tmp_path),
            "layers_and_perimeters_options": {
                "layer_height": 0.3,
                "perimeters": 3,
            },
            "options": {
                "layer_height": 0.25,
                "perimeters": 2,
                "fill_density": 20,
                "support_material": True,
            },
        }
        options = [
            "--options",
            '{"layer_height":0.2,"top_solid_layers":3}',
            "--layer-height",
            "0.1",
            "--fill-density",
            "15",
            "--perimeters",
            "4",
            "--no-supports",
        ]
    elif backend == "prusa-sla":
        data = {
            "output": str(tmp_path),
            "layers_perimeters_options": {"layer_height": 0.3},
            "options": {
                "display_pixels_x": 128,
                "display_pixels_y": 128,
                "sla_archive_format": "SL1",
                "layer_height": 0.25,
                "supports_enable": False,
            },
        }
        options = [
            "--options",
            '{"layer_height":0.2,"display_pixels_x":120}',
            "--layer-height",
            "0.1",
            "--supports",
        ]
    else:
        data = {
            "estimate": {"exposure_time_s": 3},
            "job": {
                "layer_height_mm": 0.3,
                "width_px": 128,
                "height_px": 128,
                "source_width_px": 128,
                "source_height_px": 128,
            },
        }
        options = [
            "--job",
            '{"mirror_x":true,"width_px":104}',
            "--layer-height-mm",
            "0.1",
            "--exposure-time-s",
            "4",
            "--output-format",
            ".ctb",
            "--width-px",
            "96",
            "--height-px",
            "96",
            "--source-width-px",
            "96",
            "--source-height-px",
            "96",
        ]
    settings = tmp_path / "settings.json"
    settings.write_text(json.dumps(data))

    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            backend,
            "slice",
            str(model),
            "--settings",
            str(settings),
            "--output-directory",
            str(tmp_path),
            *options,
        ],
    )

    # then
    assert result.exit_code == 0, result.output
    output = json.loads(result.stdout)
    layer_key = (
        "layer_height_mm" if backend == "dragonfruit" else "layer_height"
    )
    assert output["settings"][layer_key] == pytest.approx(0.1)
    assert Path(output["output_path"]).is_file()
    if backend == "orca":
        assert output["settings"]["wall_loops"] == 4
        assert output["settings"]["sparse_infill_density"] == pytest.approx(15)
        assert not output["settings"]["enable_support"]
        assert output["settings"]["top_shell_layers"] == 3
    elif backend == "prusa-fdm":
        assert output["settings"]["perimeters"] == 4
        assert output["settings"]["fill_density"] == pytest.approx(15)
        assert not output["settings"]["support_material"]
        assert output["settings"]["top_solid_layers"] == 3
    elif backend == "prusa-sla":
        assert output["settings"]["supports_enable"]
        assert output["settings"]["display_pixels_x"] == 120
    elif backend == "dragonfruit":
        assert output["settings"]["width_px"] == 96
        assert output["settings"]["height_px"] == 96
        assert output["settings"]["source_width_px"] == 96
        assert output["settings"]["source_height_px"] == 96
        assert output["settings"]["mirror_x"] is True
        assert (
            json.loads(output["settings"]["metadata_json"])["material"][
                "normalExposureSec"
            ]
            == 4
        )
        job_only = CliRunner().invoke(
            app,
            [
                "slicer",
                "dragonfruit",
                "slice",
                str(model),
                "--settings",
                str(settings),
                "--output-directory",
                str(tmp_path),
                "--width-px",
                "96",
                "--height-px",
                "96",
                "--source-width-px",
                "96",
                "--source-height-px",
                "96",
            ],
        )
        assert job_only.exit_code == 0, job_only.output
        job_settings = json.loads(job_only.stdout)["settings"]
        assert (
            json.loads(job_settings["metadata_json"])["material"][
                "normalExposureSec"
            ]
            == 3
        )


@pytest.mark.parametrize("backend", ["orca", "prusa-fdm", "prusa-sla"])
def test_cli_rejects_invalid_inline_print_options(
    backend: str, model: Path
) -> None:
    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            backend,
            "estimate",
            str(model),
            "--options",
            '{"layer_height":-1}',
        ],
    )

    # then
    assert result.exit_code == 1
    assert "layer_height" in result.stderr


def test_cli_dragonfruit_support_override_uses_complete_settings(
    model: Path, tmp_path: Path
) -> None:
    # given
    settings = tmp_path / "settings.json"
    settings.write_text(
        json.dumps(
            {
                "estimate": {
                    "support_spacing_mm": 5,
                    "support_pillar_diameter_mm": 3,
                    "support_base_diameter_mm": 4,
                }
            }
        )
    )

    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "dragonfruit",
            "estimate",
            str(model),
            "--settings",
            str(settings),
            "--support-tip-diameter-mm",
            "2",
        ],
    )

    # then
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["material_g"] > 0

    invalid_support = CliRunner().invoke(
        app,
        [
            "slicer",
            "dragonfruit",
            "estimate",
            str(model),
            "--settings",
            str(settings),
            "--support-tip-diameter-mm",
            "10",
        ],
    )
    assert invalid_support.exit_code == 1
    assert "tip diameter" in invalid_support.stderr

    invalid = CliRunner().invoke(
        app,
        [
            "slicer",
            "dragonfruit",
            "estimate",
            str(model),
            "--job",
            '{"width_px":-1}',
        ],
    )
    assert invalid.exit_code == 1
    assert "width_px" in invalid.stderr


def test_cli_orca_printer_option_selects_profile_family(
    model: Path, tmp_path: Path
) -> None:
    # given
    settings = tmp_path / "settings.json"
    settings.write_text('{"profile":"BBL"}')
    runner = CliRunner()
    options = [
        "--printer",
        "Prusa CORE One 0.4 nozzle",
        "--filament",
        "Prusament PLA @CORE One",
        "--process",
        "0.20mm SPEED @CORE One 0.4",
    ]

    # when
    result = runner.invoke(
        app,
        [
            "slicer",
            "orca",
            "estimate",
            str(model),
            "--settings",
            str(settings),
            *options,
        ],
    )
    conflicting = runner.invoke(
        app,
        [
            "slicer",
            "orca",
            "estimate",
            str(model),
            "--profile",
            "BBL",
            *options,
        ],
    )

    # then
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["material_g"] > 0
    assert conflicting.exit_code == 1
    assert "conflicts with the profile family" in conflicting.stderr


@pytest.mark.parametrize(
    ("backend", "option"),
    [
        ("orca", "--layer-height"),
        ("orca", "--wall-loops"),
        ("prusa-fdm", "--layer-height"),
        ("prusa-fdm", "--fill-density"),
        ("prusa-fdm", "--perimeters"),
        ("dragonfruit", "--exposure-time-s"),
        ("dragonfruit", "--width-px"),
        ("dragonfruit", "--height-px"),
    ],
)
def test_cli_backend_options_validate_the_existing_model(
    backend: str, option: str, model: Path
) -> None:
    # when
    result = CliRunner().invoke(
        app, ["slicer", backend, "estimate", str(model), option, "-1"]
    )

    # then
    assert result.exit_code == 1
    assert "greater than" in result.stderr


def test_cli_sla_rejects_fdm_options(model: Path) -> None:
    result = CliRunner().invoke(
        app,
        ["slicer", "prusa-sla", "estimate", str(model), "--fill-density", "15"],
    )
    assert result.exit_code != 0
    assert "No such option" in result.stderr
    help_result = CliRunner().invoke(
        app, ["slicer", "prusa-sla", "slice", "--help"], color=False
    )
    assert "--fill-density" not in help_result.stdout
    assert "--perimeters" not in help_result.stdout


def test_cli_prusa_options_reject_empty_settings(
    model: Path, tmp_path: Path
) -> None:
    # given
    settings = tmp_path / "empty.json"
    settings.write_bytes(b"")

    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "prusa-fdm",
            "estimate",
            str(model),
            "--settings",
            str(settings),
            "--layer-height",
            "0.2",
        ],
    )

    # then
    assert result.exit_code == 1
    assert "json_invalid" in result.stderr


@pytest.mark.parametrize(
    ("backend", "printer", "material", "process"),
    [
        ("prusa-fdm", "Bambu Lab P1P", "Bambu PLA", "P1P Standard - 0.20mm"),
        (
            "prusa-sla",
            "Anycubic M7 Max",
            "Generic Resin @M7 MAX 0.05",
            "0.05 Normal @ANYCUBIC M7 MAX",
        ),
    ],
)
def test_cli_prusa_named_profiles(
    backend: str, printer: str, material: str, process: str, model: Path
) -> None:
    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            backend,
            "estimate",
            str(model),
            "--printer-profile",
            printer,
            "--material-profile",
            material,
            "--print-profile",
            process,
        ],
    )

    # then
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["material_g"] > 0


def test_cli_dragonfruit_named_options_match_python(model: Path) -> None:
    # given
    from_config = {
        "layer_height_mm": 0.1,
        "exposure_time_s": 3.0,
        "bottom_exposure_time_s": 25.0,
        "bottom_layer_count": 4,
        "material_density_g_ml": 1.13,
        "build_width_mm": 250.0,
        "build_depth_mm": 150.0,
        "build_height_mm": 200.0,
        "lift_distance_mm": 7.0,
        "lift_speed_mm_min": 60.0,
        "retract_speed_mm_min": 150.0,
        "wait_before_exposure_s": 0.2,
        "wait_after_exposure_s": 0.1,
        "auto_supports": False,
        "object_elevation_mm": 4.0,
        "scan_pixel_size_mm": 0.3,
        "support_spacing_mm": 4.0,
        "support_pillar_diameter_mm": 0.8,
        "support_tip_diameter_mm": 0.3,
        "support_head_height_mm": 1.0,
        "support_base_diameter_mm": 2.4,
        "support_base_height_mm": 0.6,
        "threads": 1,
    }
    options = [
        item
        for name, value in from_config.items()
        if name != "auto_supports"
        for item in (f"--{name.replace('_', '-')}", str(value))
    ]
    options.append("--no-auto-supports")
    settings = DragonfruitSliceSettings.model_validate(
        {
            "estimate": from_config,
            "job": {
                name: from_config[name]
                for name in (
                    "layer_height_mm",
                    "build_width_mm",
                    "build_depth_mm",
                )
            },
        }
    )

    # when
    result = CliRunner().invoke(
        app, ["slicer", "dragonfruit", "estimate", str(model), *options]
    )
    expected = DragonfruitSlicer().estimate(model, settings=settings)

    # then
    assert result.exit_code == 0, result.output
    actual = json.loads(result.stdout)
    assert actual["material_g"] == pytest.approx(expected.material_g)
    assert actual["estimated_print_time"] == pytest.approx(
        expected.estimated_print_time
    )
    assert actual["support_count"] == expected.support_count


def test_backend_requires_operation_context() -> None:
    # given
    context = typer.Context(typer.main.get_command(app))

    # when / then
    with pytest.raises(typer.BadParameter, match="operation must be selected"):
        selected_operation(context)


@pytest.mark.parametrize(
    "options",
    [["--profile", "Prusa"], ["--printer", "Prusa CORE One 0.4 nozzle"]],
)
def test_orca_named_options_select_profile_without_settings(
    model: Path, options: list[str]
) -> None:
    # when
    result = CliRunner().invoke(
        app, ["slicer", "orca", "estimate", str(model), *options]
    )

    # then
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["material_g"] > 0


@pytest.mark.parametrize(
    ("backend", "printer", "options"),
    [
        ("auto", "Bambu Lab H2C 0.4 nozzle", []),
        ("orca", "Bambu Lab H2C 0.4 nozzle", []),
        ("auto", "Creality Ender-3 V3 SE 0.4 nozzle", []),
        ("auto", "Original Prusa MINI & MINI+", []),
        ("prusa-fdm", "Original Prusa MINI & MINI+", []),
        (
            "auto",
            "Original Prusa SL1S SPEED",
            [
                "--material-profile",
                "Prusament Resin Tough Prusa Orange @0.05 SL1S",
            ],
        ),
    ],
)
def test_catalog_estimate(
    backend: str, printer: str, options: list[str], model: Path
) -> None:
    # given
    option = "--printer-profile" if backend == "prusa-fdm" else "--printer"
    # when
    result = CliRunner().invoke(
        app,
        ["slicer", backend, "estimate", str(model), option, printer, *options],
    )
    # then
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["material_g"] > 0


def test_printer_catalog() -> None:
    # given
    profiles = TypeAdapter(PrinterProfile)
    result = CliRunner().invoke(app, ["tool", "printers", "h2c"])
    assert "Bambu Lab H2C 0.4 nozzle" in json.loads(result.stdout)
    assert "Original Prusa MINI" not in result.stdout
    # when / then
    catalogs: tuple[
        tuple[Literal["orca", "prusa"], str, dict[str, str]], ...
    ] = (
        ("orca", "machine", ORCA["machine"]),
        ("prusa", "printer", PRUSA["printer"]),
        ("prusa", "printer", PRUSA["sla_printer"]),
    )
    for engine, kind, entries in catalogs:
        assert entries
        for name, vendor in entries.items():
            assert profiles.validate_python(name) == name
            assert preset(engine, vendor, kind, name)
    assert preset("orca", "BBL", "filament", "FusRock ABS-GF @System")


def test_profile_schemas_include_complete_catalogs() -> None:
    # given
    cases = (
        (
            TypeAdapter(PrinterProfile),
            set(ORCA["machine"])
            | set(PRUSA["printer"])
            | set(PRUSA["sla_printer"]),
        ),
        (
            TypeAdapter(MaterialProfile),
            set(ORCA["filament"])
            | set(PRUSA["filament"])
            | set(PRUSA["sla_material"]),
        ),
        (
            TypeAdapter(ProcessProfile),
            set(ORCA["process"])
            | set(PRUSA["print"])
            | set(PRUSA["sla_print"]),
        ),
    )
    # when / then
    for adapter, names in cases:
        schema = adapter.json_schema()
        assert names <= set(schema["enum"])
        assert schema["type"] == "string"
        with pytest.raises(ValidationError):
            adapter.validate_python("Unknown profile")


@pytest.mark.parametrize(
    ("printer", "message"),
    [
        ("Afinia H+1(HS) 0.4 nozzle", "Provide supported material"),
        ("Trimaker Nebula Cloud 0.4 nozzle", "Provide a filament"),
        ("Original Prusa SL1S SPEED", "Unknown PrusaResearchSLA"),
    ],
)
def test_missing_catalog_defaults(
    printer: str, message: str, model: Path
) -> None:
    # when
    result = CliRunner().invoke(
        app, ["slicer", "auto", "estimate", str(model), "--printer", printer]
    )
    # then
    assert result.exit_code == 1
    assert message in result.stderr


def test_orca_requires_material_when_missing(model: Path) -> None:
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "orca",
            "estimate",
            str(model),
            "--printer",
            "Afinia H+1(HS) 0.4 nozzle",
        ],
    )
    assert result.exit_code == 1
    assert "Provide material" in result.stderr


def test_invalid_catalog_inheritance(monkeypatch: pytest.MonkeyPatch) -> None:
    # given
    monkeypatch.setitem(
        bundle("orca", "BBL"), "machine:invalid", {"inherits": ["invalid"]}
    )
    # when / then
    with pytest.raises(ValueError, match="Invalid inheritance"):
        preset("orca", "BBL", "machine", "invalid")


def test_isometric_preview_keeps_the_base_below_the_top(tmp_path: Path) -> None:
    # given
    model = tmp_path / "tower.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((0, 0, 0), (20, 20, 3))
        + box_triangles((9, 9, 3), (11, 11, 45))
    )
    # when
    result = CliRunner().invoke(
        app,
        [
            "tool",
            "thumbnail",
            str(model),
            "--output",
            str(tmp_path),
            "--width",
            "100",
            "--height",
            "100",
            "--background",
            "0",
            "0",
            "0",
            "0",
        ],
    )
    # then
    assert result.exit_code == 0, result.output
    pixels = png_pixels((tmp_path / "tower.png").read_bytes())
    stride = 1 + 100 * 4
    top = pixels[20 * stride + 4 : 21 * stride : 4]
    bottom = pixels[79 * stride + 4 : 80 * stride : 4]
    assert sum(bottom) > sum(top) > 0


@pytest.mark.parametrize(
    ("action", "printer", "query", "expected"),
    [
        (
            "processes",
            "Bambu Lab H2C 0.4 nozzle",
            "0.20mm standard",
            "0.20mm Standard @BBL H2C",
        ),
        (
            "materials",
            "Bambu Lab H2C 0.4 nozzle",
            "PLA Basic",
            "Bambu PLA Basic @BBL H2C",
        ),
        (
            "processes",
            "Bambu Lab P1S 0.4 nozzle",
            "0.16mm Optimal",
            "0.16mm Optimal @BBL X1C",
        ),
        (
            "processes",
            "Prusa MK4 0.4 nozzle",
            "0.20mm Standard",
            "0.20mm Standard @MK4",
        ),
        (
            "materials",
            "Original Prusa MINI & MINI+",
            "Prusament PLA",
            "Prusament PLA",
        ),
        (
            "processes",
            "Proton X Rail",
            "0.2mm Standard",
            "0.2mm Standard @PROTON_X",
        ),
        (
            "materials",
            "Original Prusa SL1S SPEED",
            "Tough Prusa Orange @0.05",
            "Prusament Resin Tough Prusa Orange @0.05 SL1S",
        ),
        (
            "processes",
            "Bambu Lab P1P",
            "Standard - 0.20",
            "P1P Standard - 0.20mm",
        ),
        ("materials", "Bambu Lab P1S 0.4 nozzle", "Generic PA", None),
        ("materials", "photon_mono_m7_max", "PLA", None),
    ],
)
def test_filter_presets(
    action: str, printer: str, query: str, expected: str | None
) -> None:
    # given
    args = ["tool", action, "--printer", printer, query]
    # when
    result = CliRunner().invoke(app, args)
    # then
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == ([expected] if expected else [])


@pytest.mark.parametrize(
    ("option", "prefix", "expected"),
    [
        ("--process-profile", "0.20", "0.20mm Standard @BBL H2C"),
        ("--material-profile", "Bambu", "Bambu PLA Basic @BBL H2C"),
    ],
)
def test_filter_presets_completion(
    option: str, prefix: str, expected: str
) -> None:
    # given
    command = "pysl1c3r slicer auto estimate model.stl"
    runner = CliRunner()
    for printer in ("", '--printer "Bambu Lab H2C 0.4 nozzle"'):
        # when
        result = runner.invoke(
            app,
            [],
            prog_name="pysl1c3r",
            env={
                "_PYSL1C3R_COMPLETE": "complete_zsh",
                "_TYPER_COMPLETE_ARGS": f"{command} {printer} {option} {prefix}",
            },
        )
        # then
        assert result.exit_code == 0, result.output
        assert (expected in result.output) == bool(printer)
        assert "@BBL A1" not in result.output


def test_project_profile_filter_and_completion() -> None:
    # given
    project = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    runner = CliRunner()
    command = (
        f'pysl1c3r slicer auto estimate "{project}" --process-profile 0.20'
    )
    # when
    names = runner.invoke(app, ["tool", "processes", str(project), "0.20"])
    completion = runner.invoke(
        app,
        [],
        prog_name="pysl1c3r",
        env={
            "_PYSL1C3R_COMPLETE": "complete_zsh",
            "_TYPER_COMPLETE_ARGS": command,
        },
    )
    conflict = runner.invoke(
        app,
        [
            "tool",
            "materials",
            str(project),
            "--printer",
            "Bambu Lab H2C 0.4 nozzle",
        ],
    )
    # then
    assert "0.20mm Standard @BBL A1" in json.loads(names.stdout)
    assert "0.20mm Standard @BBL A1" in completion.output
    assert "conflicts" in conflict.output


def test_cli_default_outputs(
    model: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    args = ["--json", "slicer", "orca", "slice", str(model)]
    # when
    first = runner.invoke(app, args)
    second = runner.invoke(app, [*args, "--output", "."])
    thumbnail = runner.invoke(app, ["--json", "tool", "thumbnail", str(model)])
    # then
    for result, stem in [(first, model.stem), (second, f"{model.stem}-1")]:
        assert result.exit_code == 0, result.output
        output = Path(json.loads(result.stdout)["output_path"])
        assert output == tmp_path / f"{stem}.gcode"
        assert output.stat().st_size
    assert json.loads(thumbnail.stdout) == {"files": [f"{model.stem}.png"]}


def test_terminal_output(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # given
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    # when
    display(
        '{"estimate":{"estimated_print_time":120,"material_g":20.5},"output_path":"a.gcode","settings":{"foo":1}}'
    )
    # then
    display("null")
    display('["Bambu Lab A1"]')
    display('[{"missing":null}]')
    report = capsys.readouterr().out
    assert "Estimated print time" in report and "120 s" in report
    assert "a.gcode" in report and "foo" not in report
    assert "No results" in report and "Bambu Lab A1" in report


@pytest.mark.parametrize("backend", ["orca", "dragonfruit"])
def test_slice_settings_without_directory(
    backend: str, model: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    monkeypatch.chdir(tmp_path)
    settings = tmp_path / "settings.json"
    job = {
        "width_px": 128,
        "height_px": 128,
        "source_width_px": 128,
        "source_height_px": 128,
    }
    settings.write_text(
        json.dumps({"job": job} if backend == "dragonfruit" else {})
    )
    # when
    result = CliRunner().invoke(
        app,
        ["slicer", backend, "slice", str(model), "--settings", str(settings)],
    )
    # then
    assert result.exit_code == 0, result.output
    assert Path(json.loads(result.stdout)["output_path"]).parent == tmp_path


@pytest.mark.parametrize("backend", ["orca", "auto"])
def test_x1c_gcode_3mf(backend: str, model: Path, tmp_path: Path) -> None:
    # given
    target = tmp_path / "print.gcode.3mf"
    # when
    result = CliRunner().invoke(
        app,
        [
            "--json",
            "slicer",
            backend,
            "slice",
            str(model),
            "--printer",
            "Bambu Lab X1 Carbon 0.4 nozzle",
            "--output",
            str(target),
        ],
    )
    # then
    assert result.exit_code == 0, result.output
    assert Path(json.loads(result.stdout)["output_path"]) == target
    with ZipFile(target) as archive:
        assert archive.testzip() is None
        assert b"G1 " in archive.read("Metadata/plate_1.gcode")
        assert archive.read("Metadata/plate_1.png").startswith(b"\x89PNG")
        plate = ElementTree.fromstring(
            archive.read("Metadata/slice_info.config")
        ).find("plate")
        assert plate is not None
        metadata = {
            item.attrib["key"]: item.attrib["value"]
            for item in plate.findall("metadata")
        }
        assert metadata["printer_model_id"] == "BL-P001"
        assert float(metadata["prediction"]) > 0
        assert float(metadata["weight"]) > 0
        filament = plate.find("filament[@type='PLA']")
        assert filament is not None and filament.attrib["tray_info_idx"]

    preview = tmp_path / "plate.png"
    rendered = CliRunner().invoke(
        app,
        [
            "tool",
            "gcode-preview",
            str(target),
            "--plate",
            "1",
            "--output",
            str(preview),
        ],
    )
    assert rendered.exit_code == 0, rendered.output
    assert struct.unpack_from(">II", preview.read_bytes(), 16)[1] > 512


def test_old_binding_cannot_write_raw_gcode_as_3mf(
    model: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    monkeypatch.delattr(orca, "GCODE_3MF")
    target = tmp_path / "print.gcode.3mf"
    # when
    result = CliRunner().invoke(
        app, ["slicer", "orca", "slice", str(model), "--output", str(target)]
    )
    # then
    assert result.exit_code and "Rebuild" in result.output
    assert not target.exists()


def test_auto_rejects_gcode_archive_for_prusa(
    model: Path, tmp_path: Path
) -> None:
    # given
    target = tmp_path / "print.gcode.3mf"
    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "auto",
            "slice",
            str(model),
            "--printer",
            "Bambu Lab P1P",
            "--output",
            str(target),
        ],
    )
    # then
    assert result.exit_code and "requires OrcaSlicer" in result.output
    assert not target.exists()


def test_output_errors(model: Path, tmp_path: Path) -> None:
    # given
    runner = CliRunner()
    target = tmp_path / "file.gcode"
    target.write_text("original")
    existing = set(tmp_path.glob("*.gcode"))
    args = ["slicer", "orca", "slice", str(model), "--output"]
    # when
    collision = runner.invoke(app, [*args, str(target)])
    retained = set(tmp_path.glob("*.gcode")) - existing
    wrong = runner.invoke(app, [*args, str(tmp_path / "bad.png")])
    conflict = runner.invoke(app, [*args, ".", "--output-directory", "."])
    invalid = runner.invoke(app, ["tool", "processes", "model.stl", "PLA"])
    # then
    assert collision.exit_code and target.read_text() == "original"
    assert not retained
    assert "Expected a .gcode" in wrong.output
    assert Path(
        wrong.output.split("sliced file saved at ", 1)[1].strip()
    ).is_file()
    assert "without --output-directory" in conflict.output
    assert "Expected a 3MF" in invalid.output


def test_misplaced_support_settings(model: Path, tmp_path: Path) -> None:
    # given
    settings = tmp_path / "settings.json"
    settings.write_text(
        '{"process_options":{"enable_support":true,"support_type":"tree(auto)"}}'
    )
    # when
    result = CliRunner().invoke(
        app,
        [
            "slicer",
            "orca",
            "slice",
            str(model),
            "--settings",
            str(settings),
            "--output",
            str(tmp_path / "model.gcode"),
        ],
    )
    # then
    assert result.exit_code == 1
    assert "process_options.support.enable_support" in result.stderr
    assert not (tmp_path / "model.gcode").exists()


def test_installed_preview_json(tmp_path: Path) -> None:
    # given
    executable = shutil.which("pysl1c3r", path=sysconfig.get_path("scripts"))
    assert executable is not None
    gcode = tmp_path / "bambu.gcode"
    gcode.write_text(
        "G90\nM83\n;LAYER_CHANGE\nG1 Z0.2 F1200\nG1 X1 Y2\n"
        "G1 X11 Y2 E1\nT1000\nT1100\nT255\nG1 X11 Y12 E1\n"
    )
    target = tmp_path / "preview.png"
    command = [executable, "--json", "tool", "gcode-preview", str(gcode)]
    # when
    result = subprocess.run(
        [*command, "--output", str(target)],
        capture_output=True,
        text=True,
        timeout=60,
    )
    invalid = subprocess.run(
        [*command, "--bad"], capture_output=True, text=True, timeout=60
    )
    # then
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {"files": [str(target)]}
    assert target.read_bytes().startswith(b"\x89PNG")
    assert invalid.returncode != 0
    assert json.loads(invalid.stdout)["error"]["code"] == "INVALID_SETTING"
    assert "--bad" in invalid.stderr
    assert "T1000" not in result.stdout


@pytest.mark.parametrize(
    "backend", ["prusa-fdm", "prusa-sla", "orca", "dragonfruit", "auto"]
)
def test_required_checks(backend: str, model: Path) -> None:
    # given
    command = [
        "--json",
        "slicer",
        backend,
        "validate-configuration",
        str(model),
    ]
    if backend == "orca":
        command += ["--printer", "Bambu Lab X1 Carbon 0.4 nozzle"]
    if backend == "auto":
        command += ["--printer", "Original Prusa MINI & MINI+"]
    runner = CliRunner()
    invalid = runner.invoke(
        app, ["slicer", backend, "estimate", str(model), "--strict"]
    )
    assert invalid.exit_code == 2
    # when
    required = runner.invoke(
        app,
        [
            *command,
            "--require-check",
            "supports",
            "--require-check",
            "geometry",
        ],
    )
    strict = runner.invoke(app, [*command, "--strict"])
    # then
    for result in (required, strict):
        assert result.exit_code == 1, result.output
        report = json.loads(result.stdout)
        assert report["code"] == "VALIDATION_INCOMPLETE", report
        assert {"geometry", "supports"} <= set(report["missing"])


def test_cli_entrypoint(
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    model: Path,
) -> None:
    # given
    command = ["pysl1c3r", "tool", "info", str(model)]
    monkeypatch.setattr(sys, "argv", command)
    with pytest.raises(SystemExit) as normal:
        execute()
    assert normal.value.code == 0
    capfd.readouterr()
    # when
    for args, code in ((command[1:], 0), (["tool", "info", "--bad"], 2)):
        monkeypatch.setattr(sys, "argv", ["pysl1c3r", "--json", *args])
        stdout = os.dup(1)
        try:
            with pytest.raises(SystemExit) as exit_status:
                execute()
        finally:
            os.dup2(stdout, 1)
            os.close(stdout)
        # then
        assert (exit_status.value.code or 0) == code
        assert json.loads(capfd.readouterr().out)


def test_native_exception_details() -> None:
    # given / when / then
    assert str(BaseSlicerError(None, "bad model", [], {})) == "bad model"
    assert str(BaseSlicerError(1, "failed", ["read"], {"a": "b"})) == (
        "failed (status_code=1) steps=['read'] warnings={'a': 'b'}"
    )


@pytest.mark.parametrize(
    ("option", "value", "code"),
    [
        ("--transform", '{"typo":1}', "UNKNOWN_SETTING"),
        ("--transform", '{"assemble":true}', "UNSUPPORTED_SETTING"),
        ("--transform", '{"scale":-2}', "INVALID_SETTING"),
    ],
)
def test_json_settings_errors(
    model: Path, option: str, value: str, code: str
) -> None:
    # given
    command = [
        "--json",
        "slicer",
        "orca",
        "estimate",
        str(model),
        option,
        value,
    ]
    # when
    result = CliRunner().invoke(app, command)
    # then
    assert result.exit_code == 1
    assert json.loads(result.stdout)["error"]["code"] == code


def test_default_orca_profiles(model: Path, tmp_path: Path) -> None:
    # given
    engine = OrcaSlicer()
    target = tmp_path / "default.gcode.3mf"
    # when
    validation = engine.validate_configuration(model)
    result = CliRunner().invoke(
        app,
        [
            "--json",
            "slicer",
            "orca",
            "slice",
            str(model),
            "--output",
            str(target),
        ],
    )
    # then
    assert not validation.errors
    assert result.exit_code == 0, result.output
    assert (
        json.loads(result.stdout)["settings"]["print_settings_id"]
        == engine.slicer_settings.process
    )


def test_unknown_profile_json(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # given
    monkeypatch.setattr(
        sys, "argv", ["pysl1c3r", "--json", "slicer", "auto", "estimate"]
    )
    # when
    failure(
        BaseSlicerError(
            None, "Plate 1: Cool Plate does not support filament 2", [], {}
        )
    )
    assert (
        json.loads(capsys.readouterr().out)["error"]["code"]
        == "BED_INCOMPATIBLE"
    )
    failure(ValueError("Unknown profile"))
    # then
    assert (
        json.loads(capsys.readouterr().out)["error"]["code"]
        == "PROFILE_NOT_FOUND"
    )


def test_publish_without_links(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    source = tmp_path / "source"
    source.write_bytes(b"gcode")
    target = tmp_path / "target"

    def unsupported(*paths: Path) -> None:
        raise OSError(errno.ENOTSUP, "no links")

    def full(*streams: BinaryIO) -> None:
        raise OSError(errno.ENOSPC, "disk full")

    # when / then
    target.touch()
    with pytest.raises(FileExistsError):
        publish_slice(source, target)
    target.unlink()
    monkeypatch.setattr("pysl1c3r.cli.output.link", unsupported)
    publish_slice(source, target)
    assert target.read_bytes() == b"gcode"
    with pytest.raises(FileExistsError):
        publish_slice(source, target)
    target.unlink()
    monkeypatch.setattr("pysl1c3r.cli.output.copyfileobj", full)
    with pytest.raises(OSError, match="disk full"):
        publish_slice(source, target)
    assert not target.exists()


def test_explicit_overwrite(
    model: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    target = tmp_path / "existing.gcode"
    target.write_bytes(b"existing")
    command = ["--json", "slicer", "orca", "slice", str(model), "--overwrite"]
    runner = CliRunner()
    # when / then
    assert runner.invoke(app, command).exit_code == 2
    command.extend(["--output", str(target)])
    result = runner.invoke(app, command)
    assert result.exit_code == 0, result.output
    assert b"G1 " in target.read_bytes()
    original = target.read_bytes()

    def full() -> None:
        raise OSError(errno.ENOSPC, "no temporary space")

    monkeypatch.setattr("pysl1c3r.cli.output.TemporaryFile", full)
    failed = runner.invoke(app, command)
    assert failed.exit_code == 1
    assert json.loads(failed.stdout)["error"]["code"] == "IO_ERROR"
    assert target.read_bytes() == original


def test_compact_slice_with_progress(model: Path, tmp_path: Path) -> None:
    # given
    target = tmp_path / "short.gcode.3mf"
    # when
    result = CliRunner().invoke(
        app,
        [
            "--compact",
            "--json",
            "--progress-events",
            "slicer",
            "orca",
            "slice",
            str(model),
            "--no-supports",
            "--output",
            str(target),
        ],
    )
    # then
    assert result.exit_code == 0, result.output
    assert len(result.stdout.encode()) < 2048
    summary = json.loads(result.stdout)
    assert summary["settings"]["print_settings_id"]
    assert summary["settings"]["layer_height"] > 0
    assert summary["settings"]["nozzle_diameter"]
    assert summary["settings"]["curr_bed_type"]
    assert summary["settings"]["textured_plate_temp"]
    assert summary["settings"]["nozzle_temperature"]
    assert summary["settings"]["wall_loops"] >= 0
    assert summary["settings"]["sparse_infill_density"] >= 0
    assert summary["settings"]["support_top_z_distance"] >= 0
    assert summary["settings"]["enable_support"] is False
    assert summary["settings"]["initial_layer_print_height"] > 0
    assert "supports_enable" not in summary["settings"]
    assert "initial_layer_height" not in summary["settings"]
    assert "exposure_time" not in summary["settings"]
    with ZipFile(target) as archive:
        gcode_name = next(
            name for name in archive.namelist() if name.endswith(".gcode")
        )
        gcode = archive.read(gcode_name).decode()
    first_height = next(
        float(line.removeprefix("; Z_HEIGHT: "))
        for line in gcode.splitlines()
        if line.startswith("; Z_HEIGHT: ")
    )
    assert first_height == pytest.approx(
        summary["settings"]["initial_layer_print_height"]
    )
    assert "; enable_support = 0" in gcode
    assert summary["estimate"]["material_g"] > 0
    assert "warnings" in summary
    assert "warnings" not in summary["estimate"]
    assert [
        json.loads(line)["event"] for line in result.stderr.splitlines()
    ] == ["started", "completed"]


@pytest.mark.parametrize("backend", ["prusa-fdm", "prusa-sla", "dragonfruit"])
def test_compact_slice_backends(
    backend: str, model: Path, tmp_path: Path
) -> None:
    # given
    if backend == "prusa-fdm":
        target = tmp_path / "prusa.gcode"
        options: list[str] = []
    elif backend == "prusa-sla":
        target = tmp_path / "prusa.sl1"
        options = [
            "--options",
            '{"display_pixels_x":128,"display_pixels_y":128,"sla_archive_format":"SL1"}',
        ]
    else:
        target = tmp_path / "resin.ctb"
        options = [
            "--width-px",
            "128",
            "--height-px",
            "128",
            "--source-width-px",
            "128",
            "--source-height-px",
            "128",
        ]
    # when
    result = CliRunner().invoke(
        app,
        [
            "--compact",
            "--json",
            "slicer",
            backend,
            "slice",
            str(model),
            "--output",
            str(target),
            *options,
        ],
    )
    # then
    assert result.exit_code == 0, result.output
    settings = json.loads(result.stdout)["settings"]
    if backend == "prusa-fdm":
        assert settings["layer_height"] > 0
        assert settings["nozzle_diameter"]
        assert settings["bed_temperature"] and settings["temperature"]
        assert settings["perimeters"] > 0
        assert settings["fill_density"] >= 0
        assert settings["support_material_contact_distance"] >= 0
        assert "supports_enable" not in settings
        assert "exposure_time" not in settings
    elif backend == "prusa-sla":
        assert settings["layer_height"] > 0
        assert settings["exposure_time"] > 0
        assert settings["initial_exposure_time"] > 0
        assert isinstance(settings["supports_enable"], bool)
        assert "nozzle_diameter" not in settings
        assert "support_material" not in settings
    else:
        assert settings["layer_height_mm"] > 0
        assert settings["build_width_mm"] > 0
        assert settings["build_depth_mm"] > 0


def test_orca_shortcuts(model: Path, tmp_path: Path) -> None:
    # given
    command = [
        "slicer",
        "orca",
        "slice",
        str(model),
        "--output-directory",
        str(tmp_path),
    ]
    runner = CliRunner()
    # when
    result = runner.invoke(
        app,
        [
            *command,
            "--printer",
            "Bambu Lab X1 0.4 nozzle",
            "--nozzle",
            "0.4",
            "--material",
            "Bambu PLA Basic @BBL X1",
            "--quality",
            "0.20mm Standard @BBL X1C",
            "--color",
            "#FF99CC",
            "--bed-type",
            "Textured PEI Plate",
            "--support-type",
            "tree(auto)",
        ],
    )
    # then
    assert result.exit_code == 0, result.output
    settings = json.loads(result.stdout)["settings"]
    assert settings["enable_support"]
    assert settings["support_type"] == "tree(auto)"
    assert settings["curr_bed_type"] == "Textured PEI Plate"
    assert settings["filament_colour"] == ["#FF99CC"]
    for invalid in (
        ["--color", "oops"],
        ["--nozzle", "0.4"],
        ["--printer", "Bambu Lab X1 0.4 nozzle", "--nozzle", "0.6"],
        [
            "--printer",
            "Bambu Lab X1 0.4 nozzle",
            "--nozzle",
            "0.4",
            "--options",
            '{"nozzle_diameter":[0.6]}',
        ],
        ["--support-type", "tree(auto)", "--no-supports"],
        [
            "--filament",
            "Generic PLA @BBL P1P",
            "--color",
            "#FF99CC",
            "--color",
            "#FFFFFF",
        ],
    ):
        assert runner.invoke(app, [*command, *invalid]).exit_code == 1
    filtered = runner.invoke(
        app,
        [
            "slicer",
            "orca",
            "settings-schema",
            "--search",
            "enable_support",
            "--group",
            "SupportOptions",
        ],
    )
    assert "enable_support" in json.loads(filtered.stdout)["SupportOptions"]


def test_compare_settings(model: Path, tmp_path: Path) -> None:
    # given
    variant = tmp_path / "variant.json"
    variant.write_text('{"options":{"layer_height":0.16}}')
    command = ["--json", "slicer", "orca", "resolve-configuration", str(model)]
    # when
    result = CliRunner().invoke(app, [*command, "--compare", str(variant)])
    # then
    assert result.exit_code == 0, result.output
    report = json.loads(result.stdout)
    assert "layer_height" in report["changed"]
    assert report["variant"]["effective"]["layer_height"] == 0.16
    assert report["baseline"]["effective"]["print_settings_id"]
    assert report["time_delta_s"] != 0
    assert not list(tmp_path.glob("*.gcode"))


def test_configuration_mismatch(model: Path, tmp_path: Path) -> None:
    # given
    options = tmp_path / "options.json"
    options.write_text('{"options":{"enable_support":true}}')
    command = [
        "--json",
        "slicer",
        "orca",
        "resolve-configuration",
        str(model),
        "--settings",
        str(options),
    ]
    baseline = OrcaSlicer().resolve_configuration(model)
    assert not baseline.effective.enable_support
    # when
    with patch.object(
        OrcaSlicerSlicer,
        "run_estimate",
        return_value=(
            baseline.estimate,
            '{"enable_support":true}',
            baseline.effective.model_dump_json(),
        ),
    ):
        result = CliRunner().invoke(app, command)
    # then
    assert result.exit_code == 1
    assert json.loads(result.stdout)["conflicts"] == ["enable_support"]
    success = CliRunner().invoke(app, command)
    assert success.exit_code == 0
    assert json.loads(success.stdout)["conflicts"] == []
    options.write_text('{"typo":1}')
    invalid = CliRunner().invoke(app, command)
    assert invalid.exit_code == 1
    assert json.loads(invalid.stdout)["error"]["code"] == "UNKNOWN_SETTING"
