import json
from functools import partial
from pathlib import Path
from typing import Annotated, Literal, TypeAliasType, get_args
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

import typer
from pydantic import TypeAdapter, ValidationError

from pysl1c3r import OrcaSlicer
from pysl1c3r.core import BaseSlicerError
from pysl1c3r.core.catalog import ORCA, PRUSA
from pysl1c3r.schemas.engines.auto import PrinterProfile
from pysl1c3r.schemas.engines.geometry_validation import GeometryBackend
from pysl1c3r.schemas.engines.model_preview import ModelPreviewSettings
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFPaintMaterial,
    Project3MFPaintRegion,
    Project3MFSavedEstimate,
)
from pysl1c3r.utils.gcode import render_gcode_layer
from pysl1c3r.utils.geometry_validation import (
    repair_stl_geometry,
    validate_geometry,
)
from pysl1c3r.utils.project_3mf import (
    inspect_3mf_structure,
    normalize_3mf_for_prusa,
    paint_3mf,
    read_3mf_preview,
    write_3mf_preview,
    write_saved_estimates,
)

from .auto import matching_profiles, profile_parser

__all__ = ["tools"]

tools: typer.Typer = typer.Typer(
    no_args_is_help=True, help="Prepare and inspect models."
)


@tools.command("printers")
def printers(
    search: Annotated[str, typer.Argument(help="Filter by name.")] = "",
) -> None:
    """List exact printer preset names accepted by slicer auto."""
    names = (
        set(ORCA["machine"]) | set(PRUSA["printer"]) | set(PRUSA["sla_printer"])
    )
    for profile in get_args(PrinterProfile.__value__):
        if isinstance(profile, TypeAliasType):
            names.update(get_args(profile.__value__))
    query = search.casefold()
    typer.echo(
        json.dumps(
            sorted(name for name in names if query in name.casefold()), indent=2
        )
    )


@tools.command("processes")
@tools.command("materials")
def profiles(
    ctx: typer.Context,
    printer: Annotated[
        PrinterProfile,
        typer.Option(
            help="Printer profile.",
            parser=partial(profile_parser, TypeAdapter(PrinterProfile)),
        ),
    ],
    search: Annotated[str, typer.Argument(help="Filter by name.")] = "",
) -> None:
    """List presets compatible with the selected printer and nozzle."""
    names = matching_profiles(
        printer, materials=ctx.info_name == "materials", search=search
    )
    typer.echo(json.dumps(names, indent=2))


@tools.command("info")
def model_info(
    file: Annotated[Path, typer.Argument(help="Model file.")],
) -> None:
    """Inspect model geometry."""
    try:
        typer.echo(OrcaSlicer().info(file)[0].model_dump_json(indent=2))
    except (BaseSlicerError, OSError, ValueError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@tools.command("gcode-preview")
def gcode_preview(
    file: Annotated[Path, typer.Argument(help="G-code file.")],
    output: Annotated[Path, typer.Option(help="Output PNG file.")],
    layer: Annotated[int, typer.Option(help="Zero-based layer number.")] = 0,
    width: Annotated[int, typer.Option(help="Width in pixels.")] = 512,
    height: Annotated[int, typer.Option(help="Height in pixels.")] = 512,
) -> None:
    """Render a G-code layer as PNG."""
    try:
        data = render_gcode_layer(file, layer=layer, width=width, height=height)
        with output.open("xb") as stream:
            stream.write(data)
        typer.echo(str(output))
    except (BaseSlicerError, OSError, ValueError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@tools.command("3mf-preview")
def extract_3mf_preview(
    file: Annotated[Path, typer.Argument(help="3MF project.")],
    output: Annotated[
        Path, typer.Option(help="Image file or directory.")
    ] = Path("."),
    index: Annotated[int, typer.Option(help="Zero-based preview index.")] = 0,
) -> None:
    """Extract a preview listed by inspect-3mf."""
    try:
        project = inspect_3mf_structure(file)
        if index < 0 or index >= len(project.previews):
            raise ValueError("Preview index is out of range")
        preview = project.previews[index]
        data = read_3mf_preview(project, preview)
        if output.is_dir():
            extension = preview.format.value.split("/")[1]
            output /= f"{file.stem}.preview-{index}.{extension}"
        with output.open("xb") as stream:
            stream.write(data)
        typer.echo(str(output))
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@tools.command("3mf-set-preview")
def set_3mf_preview(
    file: Annotated[Path, typer.Argument(help="Source 3MF project.")],
    image: Annotated[Path, typer.Argument(help="PNG image.")],
    output: Annotated[Path, typer.Option(help="Output 3MF project.")],
) -> None:
    """Set the project thumbnail in a new 3MF file."""
    try:
        typer.echo(str(write_3mf_preview(file, image, output_file_path=output)))
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@tools.command("3mf-estimate")
def saved_3mf_estimate(
    file: Annotated[Path, typer.Argument(help="3MF project.")],
) -> None:
    """Print saved estimates as JSON without slicing."""
    try:
        estimates = inspect_3mf_structure(file).saved_estimates
        typer.echo(
            json.dumps(
                [item.model_dump(mode="json") for item in estimates]
                if estimates is not None
                else None,
                indent=2,
            )
        )
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@tools.command("3mf-set-estimate")
def set_3mf_estimate(
    file: Annotated[Path, typer.Argument(help="Source 3MF project.")],
    estimates: Annotated[
        Path, typer.Argument(help="JSON array of plate estimates.")
    ],
    output: Annotated[Path, typer.Option(help="Output 3MF project.")],
) -> None:
    """Update estimates in existing Orca or Bambu slice metadata."""
    try:
        values = TypeAdapter(list[Project3MFSavedEstimate]).validate_json(
            estimates.read_bytes()
        )
        typer.echo(
            str(write_saved_estimates(file, values, output_file_path=output))
        )
    except (
        BadZipFile,
        KeyError,
        OSError,
        ParseError,
        ValidationError,
        ValueError,
    ) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@tools.command("normalize-3mf")
def normalize_3mf(
    file: Annotated[Path, typer.Argument(help="Source 3MF project.")],
    output: Annotated[Path, typer.Option(help="Output 3MF project.")],
) -> None:
    """Normalize a project for PrusaSlicer and report metadata losses."""
    try:
        typer.echo(
            normalize_3mf_for_prusa(
                file, output_file_path=output
            ).model_dump_json(indent=2)
        )
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@tools.command("paint-3mf")
def paint_project(
    file: Annotated[Path, typer.Argument(help="Source 3MF project.")],
    output: Annotated[Path, typer.Option(help="Output 3MF project.")],
    model_path: Annotated[
        str, typer.Option(help="Mesh path inside the project.")
    ],
    object_id: Annotated[int, typer.Option(help="Object ID.")],
    triangle: Annotated[
        list[int],
        typer.Option(help="Triangle indices; repeat for each triangle."),
    ],
    material_slot: Annotated[
        int | None, typer.Option(help="Material slot; omit to remove paint.")
    ] = None,
) -> None:
    """Assign a material slot to triangles in a 3MF project."""
    try:
        edit = Project3MFPaintMaterial(
            region=Project3MFPaintRegion(
                model_path=model_path,
                object_id=object_id,
                triangle_indices=tuple(triangle),
            ),
            material_slot=material_slot,
        )
        typer.echo(
            paint_3mf(file, edit, output_file_path=output).model_dump_json(
                indent=2
            )
        )
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@tools.command("thumbnail")
def thumbnail(
    file: Annotated[Path, typer.Argument(help="Model file.")],
    output: Annotated[Path, typer.Option(help="PNG file or directory.")] = Path(
        "."
    ),
    width: Annotated[int, typer.Option(help="Width in pixels.")] = 512,
    height: Annotated[int, typer.Option(help="Height in pixels.")] = 512,
    view: Annotated[
        Literal["isometric", "top"], typer.Option(help="Camera view.")
    ] = "isometric",
    model_color: Annotated[
        tuple[int, int, int], typer.Option(help="Model RGB color.")
    ] = (255, 255, 255),
    material_colors: Annotated[
        bool, typer.Option(help="Use material colors saved in the 3MF project.")
    ] = False,
    background: Annotated[
        tuple[int, int, int, int], typer.Option(help="Background RGBA color.")
    ] = (255, 255, 255, 255),
) -> None:
    """Render a model thumbnail as PNG."""
    try:
        settings = ModelPreviewSettings(
            width=width,
            height=height,
            view=view,
            model_color=model_color,
            material_colors=material_colors,
            background=background,
        )
        preview = OrcaSlicer().preview_model(file, settings=settings)
        if output.is_dir():
            output /= f"{file.stem}.png"
        with output.open("xb") as stream:
            stream.write(preview.data)
        typer.echo(str(output))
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


@tools.command("repair")
def repair(
    file: Annotated[Path, typer.Argument(help="STL model.")],
    output: Annotated[Path, typer.Option(help="Output STL file.")],
    backend: Annotated[
        GeometryBackend, typer.Option(help="Repair backend.")
    ] = "orca",
) -> None:
    """Repair an STL model and report remaining geometry findings."""
    try:
        report = repair_stl_geometry(file, output_path=output, backend=backend)
        typer.echo(report.model_dump_json(indent=2))
    except (BaseSlicerError, OSError, ValueError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@tools.command("inspect-3mf")
def inspect_3mf(
    file: Annotated[Path, typer.Argument(help="3MF project.")],
) -> None:
    """Inspect a 3MF project's models, plates, materials and metadata."""
    try:
        typer.echo(inspect_3mf_structure(file).model_dump_json(indent=2))
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@tools.command("validate-geometry")
def validate_model_geometry(
    file: Annotated[Path, typer.Argument(help="Model file.")],
    backend: Annotated[
        GeometryBackend, typer.Option(help="Validation backend.")
    ] = "orca",
) -> None:
    """Report model geometry findings and skipped checks."""
    try:
        report = validate_geometry(file, backend=backend)
        typer.echo(report.model_dump_json(indent=2))
    except (BaseSlicerError, OSError, ValueError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@tools.command("auto-orient")
def auto_orient(
    file: Annotated[Path, typer.Argument(help="STL or STEP model.")],
    output: Annotated[Path, typer.Option(help="Output STL file.")],
    rotate_z: Annotated[
        float | None, typer.Option(help="Rotation in degrees.")
    ] = None,
    center: Annotated[bool, typer.Option(help="Center the model.")] = False,
) -> None:
    """Automatically orient a model using OrcaSlicer."""
    try:
        builder = OrcaSlicer().prepare_mesh(file).auto_orient()
        if rotate_z is not None:
            builder.rotate_z(rotate_z)
        if center:
            builder.center()
        typer.echo(builder.save(output).model_dump_json(indent=2))
    except (BaseSlicerError, OSError, ValueError) as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error
