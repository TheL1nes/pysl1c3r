from typing import Annotated

import typer

from .output import json_mode
from .slicers import slicers
from .tools import tools

__all__ = ["app"]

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
) -> None:
    token = json_mode.set(as_json)
    ctx.call_on_close(lambda: json_mode.reset(token))
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())
