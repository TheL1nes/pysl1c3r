import json
import sys
from contextvars import ContextVar
from itertools import count
from os import link
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.pretty import Pretty
from rich.progress import BarColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Table
from rich.text import Text

from pysl1c3r.core.consts.common import GCODE_3MF_SUFFIX
from pysl1c3r.engines.auto import Estimate, Result
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.dragonfruit import SliceResult as ResinSlice
from pysl1c3r.schemas.engines.slice_result import SliceResult

__all__ = [
    "Output",
    "display",
    "json_mode",
    "output_path",
    "progress",
    "save_slice",
    "saved",
    "slice_directory",
]

Output = Annotated[
    Path, typer.Option(help="Output file or existing directory.")
]
json_mode: ContextVar[bool] = ContextVar("json_mode", default=False)


def progress(operation: str) -> Progress:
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
        disable=json_mode.get() or not sys.stderr.isatty(),
    )
    # shortcut: bindings do not report progress; use native steps when exposed.
    bar.add_task(labels[operation], total=None)
    return bar


def output_path(output: Path, source: Path, suffix: str) -> Path:
    return output / f"{source.stem}{suffix}" if output.is_dir() else output


def slice_directory(
    operation: str | None,
    output: Path | None,
    directory: Path | None,
    settings: Path | None,
) -> Path | None:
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
    link(temporary, target)
    temporary.unlink()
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
