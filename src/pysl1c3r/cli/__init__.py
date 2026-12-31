import os
import sys
from contextlib import redirect_stdout
from typing import Annotated

import typer

from .output import compact_mode, failure, json_mode, progress_events
from .slicers import slicers
from .tools import tools

__all__ = ["app", "execute"]

app: typer.Typer = typer.Typer(
    help="Inspect and slice models using supported slicers."
)
app.add_typer(slicers, name="slicer")
app.add_typer(tools, name="tool")


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    as_json: Annotated[
        bool,
        typer.Option("--json", help="Write machine-readable JSON to stdout."),
    ] = False,
    compact: Annotated[
        bool,
        typer.Option(
            "--compact", help="Summarize slice settings, preserving warnings."
        ),
    ] = False,
    events: Annotated[
        bool,
        typer.Option(
            "--progress-events",
            help="Emit operation start and completion events on stderr.",
        ),
    ] = False,
) -> None:
    json_token = json_mode.set(as_json)
    compact_token = compact_mode.set(compact)
    progress_token = progress_events.set(events)
    ctx.call_on_close(lambda: json_mode.reset(json_token))
    ctx.call_on_close(lambda: compact_mode.reset(compact_token))
    ctx.call_on_close(lambda: progress_events.reset(progress_token))
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())


def execute() -> None:
    """Keep the original stdout exclusively for the CLI response."""
    if "--json" not in sys.argv[1:]:
        raise SystemExit(app())
    with os.fdopen(os.dup(1), "w", encoding="utf-8") as response:
        # Keep fd 1 on stderr through process exit for buffered native logs.
        os.dup2(2, 1)
        with redirect_stdout(response):
            try:
                status = app(standalone_mode=False)
            except typer.exceptions.TyperException as error:
                failure(error)
                raise SystemExit(error.exit_code) from error
            raise SystemExit(status)
