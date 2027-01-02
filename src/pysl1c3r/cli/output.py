import errno
import json
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from itertools import count, dropwhile
from os import link
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryFile
from typing import Annotated

import typer
from pydantic import ValidationError
from rich.console import Console
from rich.pretty import Pretty
from rich.progress import BarColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Table
from rich.text import Text

from pysl1c3r.core.consts.common import GCODE_3MF_SUFFIX
from pysl1c3r.core.exceptions.common import (
    BaseSlicerError,
    BuildPlateExceededError,
    InvalidModelGeometryError,
    InvalidSlicerSettingsError,
    LayerPreviewError,
    ModelReadError,
)
from pysl1c3r.core.exceptions.prusa_slicer import AllObjectsAreOutsideError
from pysl1c3r.engines.auto import Estimate, Result
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationCheck,
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.dragonfruit import SliceResult as ResinSlice
from pysl1c3r.schemas.engines.orca_slicer.estimate import OrcaSliceResult
from pysl1c3r.schemas.engines.slice_result import SliceResult

__all__ = [
    "Output",
    "Overwrite",
    "RequiredChecks",
    "Strict",
    "compact_mode",
    "display",
    "failure",
    "json_mode",
    "output_path",
    "progress",
    "progress_events",
    "publish_slice",
    "report",
    "save_slice",
    "saved",
    "slice_directory",
]

Overwrite = Annotated[
    bool,
    typer.Option(
        "--overwrite",
        help="Replace an explicit slice output after slicing succeeds.",
    ),
]
Output = Annotated[
    Path, typer.Option(help="Output file or existing directory.")
]
json_mode: ContextVar[bool] = ContextVar("json_mode", default=False)


compact_mode: ContextVar[bool] = ContextVar("compact_mode", default=False)
progress_events: ContextVar[bool] = ContextVar("progress_events", default=False)


@contextmanager
def progress(operation: str) -> Iterator[None]:
    labels = {
        "estimate": "Estimating print time and material",
        "slice": "Slicing model",
        "validate-configuration": "Validating configuration",
        "info": "Reading model",
    }
    bar = Progress(
        TextColumn("{task.description}"),
        BarColumn(),
        TimeElapsedColumn(),
        console=Console(stderr=True),
        transient=True,
        disable=json_mode.get()
        or progress_events.get()
        or not sys.stderr.isatty(),
    )
    # shortcut: bindings do not report progress; use native steps when exposed.
    bar.add_task(labels[operation], total=None)
    if progress_events.get():
        typer.echo(
            json.dumps({"operation": operation, "event": "started"}), err=True
        )
    with bar:
        yield
    if progress_events.get():
        typer.echo(
            json.dumps({"operation": operation, "event": "completed"}), err=True
        )


def output_path(output: Path, source: Path, suffix: str) -> Path:
    return output / f"{source.stem}{suffix}" if output.is_dir() else output


def slice_directory(
    operation: str | None,
    output: Path | None,
    directory: Path | None,
    settings: Path | None,
    overwrite: bool,
) -> Path | None:
    if overwrite and (output is None or output.is_dir()):
        raise typer.BadParameter(
            "--overwrite requires an explicit --output file"
        )
    if operation == "slice":
        if (
            output
            and not output.is_dir()
            and not overwrite
            and (output.exists() or output.is_symlink())
        ):
            error = FileExistsError(f"Output already exists: {output}")
            failure(error)
            raise typer.Exit(1) from error
        try:
            with TemporaryFile() as probe:
                probe.write(b"1")
                probe.flush()
        except OSError as error:
            failure(error)
            raise typer.Exit(1) from error
    if output is not None:
        if operation != "slice" or directory is not None:
            raise typer.BadParameter(
                "Use --output only for slice and without --output-directory"
            )
        return output if output.is_dir() else output.parent
    if operation == "slice" and directory is None and settings is None:
        return Path(".")
    return directory


def save_slice(
    result: Result | Estimate | ConfigurationValidation,
    source: Path,
    output: Path | None,
    overwrite: bool,
) -> None:
    if not isinstance(result, SliceResult | ResinSlice):
        return
    temporary = result.output_path
    suffix = (
        GCODE_3MF_SUFFIX
        if temporary.name.endswith(GCODE_3MF_SUFFIX)
        else temporary.suffix
    )
    target = output_path(output or temporary.parent, source, suffix)
    if output is None or output.is_dir():
        for index in count(1):
            if not target.exists():
                break
            target = temporary.parent / f"{source.stem}-{index}{suffix}"
    if not target.name.lower().endswith(suffix):
        raise ValueError(
            f"Expected a {suffix} output file; sliced file saved at {temporary}"
        )
    try:
        if overwrite:
            temporary.replace(target)
        else:
            publish_slice(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    result.output_path = target.absolute()


def saved(*paths: Path) -> None:
    if json_mode.get():
        typer.echo(json.dumps({"files": [str(path) for path in paths]}))
    else:
        for path in paths:
            typer.echo(str(path))


def display(payload: str) -> None:
    if json_mode.get() or not sys.stdout.isatty():
        typer.echo(payload)
        return
    console = Console()
    data = json.loads(payload)
    if not data:
        console.print("No results")
        return
    if isinstance(data, list) and isinstance(data[0], str):
        console.print(Text("\n".join(data)))
        return
    table = Table("Field", "Value", header_style="bold cyan")
    for record in data if isinstance(data, list) else [data]:
        record.pop("settings", None)
        if isinstance(record.get("estimate"), dict):
            record.update(record.pop("estimate"))
        for key, value in record.items():
            if value is None:
                continue
            label = key.replace("_", " ").capitalize()
            if isinstance(value, float):
                value = f"{value:,.5g}"
            if key in ("estimated_print_time", "calculation_time"):
                value = f"{value} s"
            table.add_row(
                label, Text(value) if isinstance(value, str) else Pretty(value)
            )
        table.add_section()
    console.print(table)


ERROR_CODES: dict[type[Exception], str] = {
    FileExistsError: "OUTPUT_EXISTS",
    BuildPlateExceededError: "MODEL_OUT_OF_BOUNDS",
    AllObjectsAreOutsideError: "MODEL_OUT_OF_BOUNDS",
    InvalidModelGeometryError: "INVALID_GEOMETRY",
    ModelReadError: "INVALID_GEOMETRY",
    LayerPreviewError: "PREVIEW_UNSUPPORTED",
    InvalidSlicerSettingsError: "UNSUPPORTED_SETTING",
    BaseSlicerError: "NATIVE_ENGINE_ERROR",
    OSError: "IO_ERROR",
}


def failure(error: Exception) -> None:
    message = str(error)
    typer.echo(message, err=True)
    if not json_mode.get() and "--json" not in sys.argv[1:]:
        return
    field = None
    code = "INVALID_SETTING"
    if (
        isinstance(error, BaseSlicerError)
        and "does not support filament" in message
    ):
        code = "BED_INCOMPATIBLE"
    elif isinstance(error, ValidationError):
        issue = error.errors()[0]
        field = ".".join(map(str, issue["loc"]))
        if issue["type"] == "extra_forbidden":
            code = "UNKNOWN_SETTING"
        elif "not supported" in issue["msg"]:
            code = "UNSUPPORTED_SETTING"
    elif (
        isinstance(error, ValueError | typer.exceptions.TyperException)
        and "profile" in message.lower()
    ):
        code = (
            "PROFILE_INCOMPATIBLE"
            if "compatible" in message.lower()
            else "PROFILE_NOT_FOUND"
        )
    else:
        code = next(
            (
                name
                for kind, name in ERROR_CODES.items()
                if isinstance(error, kind)
            ),
            code,
        )
    args = list(dropwhile(lambda arg: arg.startswith("-"), sys.argv[1:]))
    slicer = args[:1] == ["slicer"]
    detail = {
        "code": code,
        "message": message,
        "backend": args[1] if slicer and len(args) > 1 else None,
        "stage": next(iter(args[2:] if slicer else args[1:]), "arguments"),
        "field": field,
        "retryable": False,
    }
    typer.echo(json.dumps({"success": False, "error": detail}))


Strict = Annotated[
    bool, typer.Option("--strict", help="Require every configuration check.")
]
RequiredChecks = Annotated[
    list[ConfigurationCheck] | None,
    typer.Option(
        "--require-check",
        help="Fail if this check was skipped. Repeat for more checks.",
    ),
]


def report(
    result: Result | Estimate | ConfigurationValidation,
    strict: bool,
    required: list[ConfigurationCheck] | None,
) -> None:
    if not isinstance(result, ConfigurationValidation):
        if compact_mode.get() and isinstance(result, SliceResult | ResinSlice):
            data = result.model_dump(
                mode="json",
                exclude={"settings": True, "estimate": {"warnings": True}},
                exclude_none=True,
            )
            if isinstance(result, OrcaSliceResult):
                fields = {
                    "printer_settings_id",
                    "filament_settings_id",
                    "filament_colour",
                    "print_settings_id",
                    "enable_support",
                    "support_type",
                    "output_format",
                    "layer_height",
                    "initial_layer_print_height",
                    "nozzle_diameter",
                    "curr_bed_type",
                    "cool_plate_temp",
                    "eng_plate_temp",
                    "hot_plate_temp",
                    "textured_plate_temp",
                    "textured_cool_plate_temp",
                    "supertack_plate_temp",
                    "nozzle_temperature",
                    "wall_loops",
                    "sparse_infill_density",
                    "support_top_z_distance",
                }
            elif isinstance(result, ResinSlice):
                fields = {"layer_height_mm", "build_width_mm", "build_depth_mm"}
            elif result.settings.printer_technology == "SLA":
                fields = {
                    "layer_height",
                    "initial_layer_height",
                    "printer_settings_id",
                    "print_settings_id",
                    "exposure_time",
                    "initial_exposure_time",
                    "faded_layers",
                    "supports_enable",
                }
            else:
                fields = {
                    "layer_height",
                    "first_layer_height",
                    "printer_settings_id",
                    "filament_settings_id",
                    "print_settings_id",
                    "nozzle_diameter",
                    "support_material",
                    "support_material_style",
                    "output_format",
                    "bed_temperature",
                    "first_layer_bed_temperature",
                    "temperature",
                    "first_layer_temperature",
                    "perimeters",
                    "fill_density",
                    "support_material_contact_distance",
                }
            data["settings"] = result.settings.model_dump(
                mode="json", include=fields
            )
            display(json.dumps(data, separators=(",", ":")))
        else:
            display(result.model_dump_json(indent=2))
        return
    missing = [
        check for check in result.skipped if strict or check in (required or ())
    ]
    data = result.model_dump(mode="json")
    if missing:
        data.update(code="VALIDATION_INCOMPLETE", missing=missing)
    if result.errors or not result.fits:
        data["status"] = "failed"
    elif missing:
        data["status"] = "unsupported"
    else:
        data["status"] = "partial" if result.skipped else "passed"
    display(json.dumps(data, indent=2))
    if data["status"] in ("failed", "unsupported"):
        raise typer.Exit(1)


def publish_slice(temporary: Path, target: Path) -> None:
    try:
        link(temporary, target)
    except OSError as error:
        if error.errno not in {
            errno.EPERM,
            errno.ENOTSUP,
            errno.EXDEV,
            errno.ENOSYS,
        }:
            raise
        with temporary.open("rb") as source, target.open("xb") as destination:
            try:
                copyfileobj(source, destination)
                destination.flush()
            except OSError:
                destination.close()
                target.unlink(missing_ok=True)
                raise
