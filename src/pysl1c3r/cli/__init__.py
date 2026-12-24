import typer

from .slicers import slicers
from .tools import tools

__all__ = ["app"]

app: typer.Typer = typer.Typer(
    help="Inspect and slice models using supported slicers."
)
app.add_typer(slicers, name="slicer")
app.add_typer(tools, name="tool")


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        typer.echo(ctx.get_help())
