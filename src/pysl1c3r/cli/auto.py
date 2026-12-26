import json
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Annotated
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

import typer
from pydantic import TypeAdapter, ValidationError

from pysl1c3r import DragonfruitSlicer, Slicer
from pysl1c3r.core import BaseSlicerError
from pysl1c3r.schemas.engines.auto import (
    AutoSliceSettings,
    MaterialProfile,
    PrinterProfile,
    ProcessProfile,
    Technology,
)
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationValidation,
)
from pysl1c3r.schemas.engines.project_3mf import Project3MFCreate

from .project import export_project

__all__ = ["auto_commands", "matching_profiles", "profile_parser"]


def profile_parser[T](adapter: TypeAdapter[T], value: str) -> T:
    try:
        return adapter.validate_python(value)
    except ValidationError as error:
        raise ValueError(
            f"Unknown profile {value!r}. Check the exact profile name."
        ) from error


def matching_profiles(
    printer: PrinterProfile, *, materials: bool, search: str
) -> list[str]:
    engine = Slicer(printer=printer).select(())
    if isinstance(engine, DragonfruitSlicer):
        return []
    names = engine.slicer.compatible_profiles(printer, materials=materials)
    query = search.casefold()
    return sorted(name for name in names if query in name.casefold())


def complete_profiles(
    *, materials: bool
) -> Callable[[typer.Context, str], list[str]]:
    def complete(ctx: typer.Context, incomplete: str) -> list[str]:
        printer = ctx.params.get("printer")
        if not isinstance(printer, str):
            return []
        return matching_profiles(
            printer, materials=materials, search=incomplete
        )

    return complete


PrinterOption = Annotated[
    PrinterProfile | None,
    typer.Option(
        help="Printer profile.",
        parser=partial(profile_parser, TypeAdapter(PrinterProfile)),
    ),
]

auto_commands: typer.Typer = typer.Typer(
    help="Select a slicer using the printer or project."
)


@auto_commands.command("create-project")
def auto_create_project(
    project: Annotated[Path, typer.Argument(help="Project settings as JSON.")],
    output: Annotated[Path, typer.Option(help="Output 3MF project.")],
    technology: Annotated[
        Technology | None, typer.Option(help="Print technology.")
    ] = None,
    printer: PrinterOption = None,
) -> None:
    """Create a 3MF project using the selected printer or project."""
    try:
        engine = Slicer(
            technology=technology,
            printer=printer,
        )
        settings = Project3MFCreate.model_validate_json(
            project.read_bytes(), extra="forbid"
        )
        typer.echo(
            str(engine.create_project(settings, output_file_path=output))
        )
    except (
        BadZipFile,
        BaseSlicerError,
        KeyError,
        OSError,
        ParseError,
        ValueError,
    ) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@auto_commands.command("export-project")
def auto_export_project(
    files: Annotated[list[Path], typer.Argument(help="Model files.")],
    output: Annotated[Path, typer.Option(help="Output 3MF project.")],
    technology: Annotated[
        Technology | None, typer.Option(help="Print technology.")
    ] = None,
    printer: PrinterOption = None,
) -> None:
    """Export model files with an automatically selected slicer."""
    try:
        engine = Slicer(
            technology=technology,
            printer=printer,
        )
        typer.echo(str(export_project(engine, files, output)))
    except (
        BadZipFile,
        BaseSlicerError,
        KeyError,
        OSError,
        ParseError,
        ValueError,
    ) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@auto_commands.command("info")
def auto_info(
    files: Annotated[list[Path], typer.Argument(help="Model files.")],
    technology: Annotated[
        Technology | None, typer.Option(help="Print technology.")
    ] = None,
    printer: PrinterOption = None,
) -> None:
    """Inspect model files using the selected printer or project."""
    try:
        models = Slicer(
            technology=technology,
            printer=printer,
        ).info(*files)
        typer.echo(
            json.dumps(
                [model.model_dump(mode="json") for model in models], indent=2
            )
        )
    except (
        BadZipFile,
        BaseSlicerError,
        KeyError,
        OSError,
        ParseError,
        ValueError,
    ) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@auto_commands.command("estimate")
@auto_commands.command("slice")
@auto_commands.command("validate-configuration")
def auto_operation(
    ctx: typer.Context,
    files: Annotated[list[Path], typer.Argument(help="Model files.")],
    technology: Annotated[
        Technology | None, typer.Option(help="Print technology.")
    ] = None,
    printer: PrinterOption = None,
    material_profile: Annotated[
        MaterialProfile | None,
        typer.Option(
            help="Material profile.",
            autocompletion=complete_profiles(materials=True),
            parser=partial(profile_parser, TypeAdapter(MaterialProfile)),
        ),
    ] = None,
    process_profile: Annotated[
        ProcessProfile | None,
        typer.Option(
            help="Print process profile.",
            autocompletion=complete_profiles(materials=False),
            parser=partial(profile_parser, TypeAdapter(ProcessProfile)),
        ),
    ] = None,
    layer_height: Annotated[
        float | None, typer.Option(help="Layer height in mm.")
    ] = None,
    infill_density: Annotated[
        int | None, typer.Option(help="FDM infill density in percent.")
    ] = None,
    perimeters: Annotated[
        int | None, typer.Option(help="Number of FDM perimeters.")
    ] = None,
    supports: Annotated[
        bool | None,
        typer.Option("--supports/--no-supports", help="Generate supports."),
    ] = None,
    plate_id: Annotated[
        int | None, typer.Option(help="Plate number in a 3MF project.")
    ] = None,
    output_directory: Annotated[
        Path | None, typer.Option(help="Output directory.")
    ] = None,
) -> None:
    """Use a slicer selected for the supplied printer or project."""
    try:
        settings = AutoSliceSettings(
            layer_height_mm=layer_height,
            infill_density_percent=infill_density,
            perimeters=perimeters,
            supports=supports,
            plate_id=plate_id,
            output_directory=output_directory,
            material_profile=material_profile,
            process_profile=process_profile,
        )
        engine = Slicer(
            technology=technology,
            printer=printer,
        )
        if ctx.info_name == "estimate":
            result = engine.estimate(*files, settings=settings)
        elif ctx.info_name == "slice":
            result = engine.slice(*files, settings=settings)
        else:
            result = engine.validate_configuration(*files, settings=settings)
        typer.echo(result.model_dump_json(indent=2))
        if isinstance(result, ConfigurationValidation) and (
            not result.fits or result.errors
        ):
            raise typer.Exit(1)
    except (
        BadZipFile,
        BaseSlicerError,
        KeyError,
        OSError,
        ParseError,
        ValueError,
    ) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error
