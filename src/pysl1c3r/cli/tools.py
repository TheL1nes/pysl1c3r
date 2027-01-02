import json
from pathlib import Path
from typing import Annotated, Literal, get_args
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

import typer
from pydantic import TypeAdapter, ValidationError

from pysl1c3r import OrcaSlicer
from pysl1c3r.core import BaseSlicerError
from pysl1c3r.core.consts.common import STL_SUFFIX, THREE_MF_EXTENSION
from pysl1c3r.schemas.engines.auto import PrinterProfile
from pysl1c3r.schemas.engines.geometry_validation import GeometryBackend
from pysl1c3r.schemas.engines.model_preview import ModelPreviewSettings
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFPaintMaterial,
    Project3MFPaintRegion,
    Project3MFSavedEstimate,
)
from pysl1c3r.utils.gcode import (
    GCodeColorBy,
    GCodeRole,
    GCodeView,
    analyze_gcode,
    render_gcode_layer,
)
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

from .auto import PrinterOption, matching_profiles
from .output import (
    Output,
    display,
    failure,
    json_mode,
    output_path,
    progress,
    saved,
)

__all__ = ["tools"]

tools: typer.Typer = typer.Typer(
    no_args_is_help=True, help="Prepare and inspect models."
)


@tools.command("printers")
def printers(
    search: Annotated[str, typer.Argument(help="Filter by name.")] = "",
) -> None:
    """List exact printer preset names accepted by slicer auto."""
    names = get_args(PrinterProfile.__value__)
    query = search.casefold()
    display(
        json.dumps(
            sorted(name for name in names if query in name.casefold()), indent=2
        )
    )


@tools.command("processes")
@tools.command("materials")
def profiles(
    ctx: typer.Context,
    project_or_search: Annotated[
        str, typer.Argument(help="3MF project or search text.")
    ] = "",
    search: Annotated[str, typer.Argument(help="Filter by name.")] = "",
    printer: PrinterOption = None,
) -> None:
    """List presets for the project's printer or --printer."""
    project = Path(project_or_search)
    files = (project,) if project.suffix.lower() == THREE_MF_EXTENSION else ()
    if search and not files:
        raise typer.BadParameter(
            "Expected a 3MF project before the search text"
        )
    try:
        names = matching_profiles(
            printer,
            files,
            materials=ctx.info_name == "materials",
            search=search if files else project_or_search,
        )
        display(json.dumps(names, indent=2))
    except (
        BadZipFile,
        BaseSlicerError,
        KeyError,
        OSError,
        ParseError,
        ValueError,
    ) as error:
        failure(error)
        raise typer.Exit(1) from error


@tools.command("info")
def model_info(
    file: Annotated[Path, typer.Argument(help="Model file.")],
) -> None:
    """Inspect model geometry."""
    try:
        with progress("info"):
            info = OrcaSlicer().info(file)[0]
        display(info.model_dump_json(indent=2))
    except (BaseSlicerError, OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@tools.command("support-analysis")
@tools.command("gcode-analyze")
def gcode_analysis(
    ctx: typer.Context,
    file: Path,
    plate: Annotated[int | None, typer.Option(min=1)] = None,
) -> None:
    """Report extrusion lengths, layers to inspect and unavailable checks."""
    try:
        result = analyze_gcode(
            file, plate=plate, supports_only=ctx.info_name == "support-analysis"
        )
        display(result.model_dump_json(indent=2))
    except (BaseSlicerError, OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@tools.command("gcode-preview")
def gcode_preview(
    file: Annotated[
        Path, typer.Argument(help="G-code file or sliced .gcode.3mf archive.")
    ],
    output: Output = Path("."),
    layer: Annotated[
        list[int] | None,
        typer.Option(help="Zero-based layer. Repeat for a grid."),
    ] = None,
    inspection_layers: Annotated[
        bool,
        typer.Option(
            help="Preview layers with bridges, interfaces or overhangs."
        ),
    ] = False,
    inspection_role: Annotated[
        list[str] | None,
        typer.Option(help="Filter inspection layers by feature. Repeatable."),
    ] = None,
    page_size: Annotated[
        int, typer.Option(min=1, max=32, help="Maximum layers per image.")
    ] = 32,
    view: GCodeView = "top",
    show: Annotated[
        list[str] | None,
        typer.Option(
            help="Include roles (repeatable): " + ", ".join(get_args(GCodeRole))
        ),
    ] = None,
    travel: bool = True,
    overlay: bool = False,
    plate: Annotated[
        int | None, typer.Option(min=1, help="Plate ID in a sliced 3MF.")
    ] = None,
    color_by: Annotated[
        GCodeColorBy,
        typer.Option(help="Color by feature, tool, requested speed or flow."),
    ] = "feature",
    legend: Annotated[
        bool,
        typer.Option(
            "--legend/--no-legend", help="Label the colors used on this layer."
        ),
    ] = True,
    width: Annotated[int, typer.Option(help="Width in pixels.")] = 512,
    height: Annotated[int, typer.Option(help="Height in pixels.")] = 512,
) -> None:
    """Render a G-code layer as PNG. The legend adds space below the plot."""
    try:
        if inspection_layers and layer:
            raise ValueError("Choose --layer or --inspection-layers, not both")
        if inspection_role and not inspection_layers:
            raise ValueError("--inspection-role requires --inspection-layers")
        analysis = (
            analyze_gcode(file, plate=plate) if inspection_layers else None
        )
        layers = (
            analysis.inspection_layers if analysis is not None else layer or [0]
        )
        if inspection_role and analysis is not None:
            roles = {
                "support-interface": "Support material interface",
                "bridge": "Bridge infill",
                "overhang": "Overhang perimeter",
            }
            validated_roles = TypeAdapter(
                list[Literal["support-interface", "bridge", "overhang"]]
            ).validate_python(inspection_role)
            selected = {roles[role] for role in validated_roles}
            layers = [
                number
                for number in layers
                if analysis.toolpath_length_mm[number].keys() & selected
            ]
        if not layers:
            raise ValueError("No layers marked for inspection")
        if len(layers) > 32 and not inspection_layers:
            raise ValueError(
                "More than 32 layers need inspection; select layers with --layer"
            )
        suffix = (
            ".inspection.png"
            if inspection_layers
            else f".layer-{layers[0]}.png"
        )
        output = output_path(output, file, suffix)
        pages = (
            [
                layers[i : i + page_size]
                for i in range(0, len(layers), page_size)
            ]
            if inspection_layers
            else [layers]
        )
        outputs = (
            [
                output.with_name(f"{output.stem}-{index:03d}{output.suffix}")
                for index in range(1, len(pages) + 1)
            ]
            if len(pages) > 1
            else [output]
        )
        if any(path.exists() or path.is_symlink() for path in outputs):
            raise FileExistsError("A preview output already exists")
        for path, page in zip(outputs, pages, strict=True):
            data = render_gcode_layer(
                file,
                layer=page,
                view=view,
                roles=TypeAdapter(list[GCodeRole] | None).validate_python(show),
                travel=travel,
                overlay=overlay,
                width=width,
                height=height,
                plate=plate,
                color_by=color_by,
                legend=legend,
            )
            with path.open("xb") as stream:
                stream.write(data)
        if inspection_layers and json_mode.get():
            display(
                json.dumps(
                    {
                        "total_layers": len(layers),
                        "pages": len(pages),
                        "files": [str(path) for path in outputs],
                    }
                )
            )
        else:
            saved(*outputs)
    except (BaseSlicerError, OSError, ValueError) as error:
        failure(error)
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
        saved(output)
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@tools.command("3mf-set-preview")
def set_3mf_preview(
    file: Annotated[Path, typer.Argument(help="Source 3MF project.")],
    image: Annotated[Path, typer.Argument(help="PNG image.")],
    output: Output = Path("."),
) -> None:
    """Set the project thumbnail in a new 3MF file."""
    try:
        output = output_path(output, file, ".preview" + THREE_MF_EXTENSION)
        saved(write_3mf_preview(file, image, output_file_path=output))
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@tools.command("3mf-estimate")
def saved_3mf_estimate(
    file: Annotated[Path, typer.Argument(help="3MF project.")],
) -> None:
    """Print saved estimates without slicing."""
    try:
        estimates = inspect_3mf_structure(file).saved_estimates
        display(
            json.dumps(
                [item.model_dump(mode="json") for item in estimates]
                if estimates is not None
                else None,
                indent=2,
            )
        )
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@tools.command("3mf-set-estimate")
def set_3mf_estimate(
    file: Annotated[Path, typer.Argument(help="Source 3MF project.")],
    estimates: Annotated[
        Path, typer.Argument(help="JSON array of plate estimates.")
    ],
    output: Output = Path("."),
) -> None:
    """Update estimates in existing Orca or Bambu slice metadata."""
    try:
        output = output_path(output, file, ".estimate" + THREE_MF_EXTENSION)
        values = TypeAdapter(list[Project3MFSavedEstimate]).validate_json(
            estimates.read_bytes()
        )
        saved(write_saved_estimates(file, values, output_file_path=output))
    except (
        BadZipFile,
        KeyError,
        OSError,
        ParseError,
        ValidationError,
        ValueError,
    ) as error:
        failure(error)
        raise typer.Exit(1) from error


@tools.command("normalize-3mf")
def normalize_3mf(
    file: Annotated[Path, typer.Argument(help="Source 3MF project.")],
    output: Output = Path("."),
) -> None:
    """Normalize a project for PrusaSlicer and report metadata losses."""
    try:
        output = output_path(output, file, ".prusa" + THREE_MF_EXTENSION)
        display(
            normalize_3mf_for_prusa(
                file, output_file_path=output
            ).model_dump_json(indent=2)
        )
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@tools.command("paint-3mf")
def paint_project(
    file: Annotated[Path, typer.Argument(help="Source 3MF project.")],
    model_path: Annotated[
        str, typer.Option(help="Mesh path inside the project.")
    ],
    object_id: Annotated[int, typer.Option(help="Object ID.")],
    triangle: Annotated[
        list[int],
        typer.Option(help="Triangle indices; repeat for each triangle."),
    ],
    output: Output = Path("."),
    material_slot: Annotated[
        int | None, typer.Option(help="Material slot; omit to remove paint.")
    ] = None,
) -> None:
    """Assign a material slot to triangles in a 3MF project."""
    try:
        output = output_path(output, file, ".painted" + THREE_MF_EXTENSION)
        edit = Project3MFPaintMaterial(
            region=Project3MFPaintRegion(
                model_path=model_path,
                object_id=object_id,
                triangle_indices=tuple(triangle),
            ),
            material_slot=material_slot,
        )
        display(
            paint_3mf(file, edit, output_file_path=output).model_dump_json(
                indent=2
            )
        )
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        failure(error)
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
        saved(output)
    except (
        BadZipFile,
        BaseSlicerError,
        KeyError,
        OSError,
        ParseError,
        ValueError,
    ) as error:
        failure(error)
        raise typer.Exit(1) from error


@tools.command("repair")
def repair(
    file: Annotated[Path, typer.Argument(help="STL model.")],
    output: Output = Path("."),
    backend: Annotated[
        GeometryBackend, typer.Option(help="Repair backend.")
    ] = "orca",
) -> None:
    """Repair an STL model and report remaining geometry findings."""
    try:
        output = output_path(output, file, ".repaired" + STL_SUFFIX)
        report = repair_stl_geometry(file, output_path=output, backend=backend)
        display(report.model_dump_json(indent=2))
    except (BaseSlicerError, OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@tools.command("inspect-3mf")
def inspect_3mf(
    file: Annotated[Path, typer.Argument(help="3MF project.")],
) -> None:
    """Inspect a 3MF project's models, plates, materials and metadata."""
    try:
        display(inspect_3mf_structure(file).model_dump_json(indent=2))
    except (BadZipFile, KeyError, OSError, ParseError, ValueError) as error:
        failure(error)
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
        display(report.model_dump_json(indent=2))
    except (BaseSlicerError, OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@tools.command("auto-orient")
def auto_orient(
    file: Annotated[Path, typer.Argument(help="STL or STEP model.")],
    output: Output = Path("."),
    rotate_z: Annotated[
        float | None, typer.Option(help="Rotation in degrees.")
    ] = None,
    center: Annotated[bool, typer.Option(help="Center the model.")] = False,
) -> None:
    """Automatically orient a model using OrcaSlicer."""
    try:
        output = output_path(output, file, ".oriented" + STL_SUFFIX)
        builder = OrcaSlicer().prepare_mesh(file).auto_orient()
        if rotate_z is not None:
            builder.rotate_z(rotate_z)
        if center:
            builder.center()
        display(builder.save(output).model_dump_json(indent=2))
    except (BaseSlicerError, OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error
