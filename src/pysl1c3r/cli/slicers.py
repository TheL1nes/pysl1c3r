import json
from functools import partial
from pathlib import Path
from re import fullmatch
from tempfile import gettempdir
from typing import Annotated, Literal

import typer
from pydantic import TypeAdapter

from pysl1c3r import (
    DragonfruitSlicer,
    OrcaSlicer,
    PrusaSlicer,
    PrusaSlicerSLA,
)
from pysl1c3r.core import BaseSlicerError, OrcaSlicerProfileEnum
from pysl1c3r.core.catalog import CatalogPrinter
from pysl1c3r.core.consts.common import GCODE_3MF_SUFFIX, THREE_MF_EXTENSION
from pysl1c3r.core.types import (
    OrcaSlicerBBLPrinterProfileType,
    OrcaSlicerElegooPrinterProfileType,
    OrcaSlicerPrusaPrinterProfileType,
)
from pysl1c3r.core.types.catalog_profiles import (
    PrusaMaterialProfile,
    PrusaPrinterProfile,
    PrusaProcessProfile,
)
from pysl1c3r.core.utils.orca_slicer import orca_profile
from pysl1c3r.engines.configuration import merge_settings
from pysl1c3r.schemas.engines.auto import (
    MaterialProfile,
    ProcessProfile,
)
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationCheck,
)
from pysl1c3r.schemas.engines.dragonfruit import DragonfruitSliceSettings
from pysl1c3r.schemas.engines.dragonfruit.models import (
    EstimateSettings,
    SliceJob,
)
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaCatalogSlicerSettings,
    OrcaCatalogSliceSettings,
    OrcaMaterialAssignment,
    OrcaSlicerSlicerSettingsType,
    OrcaSlicerSliceSettingsType,
)
from pysl1c3r.schemas.engines.orca_slicer.input import (
    PrintOptions as OrcaPrintOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.filament_options import (
    OrcaSlicerFilamentOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    InfillOptions as OrcaInfillOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    LayersAndPerimetersOptions as OrcaLayersOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    SupportOptions as OrcaSupportOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options.support_options import (
    SupportType,
)
from pysl1c3r.schemas.engines.orca_slicer.options.transform_options import (
    TransformOptions as OrcaTransformOptions,
)
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFCreate,
)
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.input import (
    PrintOptions as PrusaPrintOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options.fff_options import (
    GcodeMiscOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options.fff_options import (
    InfillOptions as PrusaInfillOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options.fff_options import (
    LayersAndPerimetersOptions as PrusaLayersOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options.fff_options import (
    SupportMaterialOptions as PrusaSupportOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options.sla_options import (
    LayersPerimetersOptions as PrusaSLALayersOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options.sla_options import (
    SupportsOptions as PrusaSLASupportOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options.transform_options import (
    TransformOptions as PrusaTransformOptions,
)

from .auto import auto_commands, profile_parser
from .output import (
    Output,
    Overwrite,
    RequiredChecks,
    Strict,
    display,
    failure,
    output_path,
    progress,
    report,
    save_slice,
    saved,
    slice_directory,
)
from .project import export_project as export_project_file

__all__ = ["slicers"]

type OrcaPrinterProfile = (
    OrcaSlicerBBLPrinterProfileType
    | OrcaSlicerElegooPrinterProfileType
    | OrcaSlicerPrusaPrinterProfileType
    | CatalogPrinter
)


slicers: typer.Typer = typer.Typer(
    no_args_is_help=True, help="Slice and estimate with a slicer."
)
prusa_commands: typer.Typer = typer.Typer(help="PrusaSlicer operations.")
prusa_sla_commands: typer.Typer = typer.Typer(
    help="PrusaSlicer SLA operations."
)
orca_commands: typer.Typer = typer.Typer(help="OrcaSlicer operations.")
dragonfruit_commands: typer.Typer = typer.Typer(help="Dragonfruit operations.")
slicers.add_typer(auto_commands, name="auto", no_args_is_help=True)
slicers.add_typer(prusa_commands, name="prusa-fdm")
slicers.add_typer(prusa_sla_commands, name="prusa-sla")
slicers.add_typer(orca_commands, name="orca")
slicers.add_typer(dragonfruit_commands, name="dragonfruit")


def selected_backend(ctx: typer.Context) -> str:
    if ctx.parent is None:
        raise typer.BadParameter("A slicer must be selected")
    match ctx.parent.info_name:
        case "prusa-fdm":
            return PrusaSlicer.__name__
        case "prusa-sla":
            return PrusaSlicerSLA.__name__
        case "orca":
            return OrcaSlicer.__name__
        case "dragonfruit":
            return DragonfruitSlicer.__name__
        case _:
            raise typer.BadParameter("A slicer must be selected")


def get_engine(
    backend: str,
) -> PrusaSlicer | PrusaSlicerSLA | OrcaSlicer | DragonfruitSlicer:
    if backend == PrusaSlicer.__name__:
        return PrusaSlicer()
    if backend == PrusaSlicerSLA.__name__:
        return PrusaSlicerSLA()
    if backend == OrcaSlicer.__name__:
        return OrcaSlicer()
    if backend == DragonfruitSlicer.__name__:
        return DragonfruitSlicer()
    raise typer.BadParameter("A slicer must be selected")


@prusa_commands.command("export-project")
@prusa_sla_commands.command("export-project")
@orca_commands.command("export-project")
@dragonfruit_commands.command("export-project")
def export_project(
    ctx: typer.Context,
    files: Annotated[list[Path], typer.Argument(help="Model files.")],
    output: Output = Path("."),
) -> None:
    """Export model files as a 3MF project."""
    try:
        saved(
            export_project_file(
                get_engine(selected_backend(ctx)), files, output
            )
        )
    except (BaseSlicerError, OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@dragonfruit_commands.command("preview-layers")
def preview_layers(
    archive: Annotated[Path, typer.Argument(help="SLA print archive.")],
    start: Annotated[int, typer.Option(help="First layer, starting at one.")],
    stop: Annotated[
        int, typer.Option(help="Exclusive end of the layer range.")
    ],
    output_directory: Annotated[
        Path,
        typer.Option(
            "--output-directory", "--output", help="Existing output directory."
        ),
    ] = Path("."),
    step: Annotated[int, typer.Option(help="Layer increment.")] = 1,
) -> None:
    """Export a range of Dragonfruit SLA layers as PNG files."""
    try:
        if step == 0:
            raise ValueError("Layer increment must not be zero")
        selected = range(start, stop, step)
        if not selected or min(selected[0], selected[-1]) < 1:
            raise ValueError("Provide a nonempty layer range starting at one")
        if not output_directory.is_dir():
            raise ValueError("Output directory does not exist")
        if any(
            (output_directory / f"layer-{layer}.png").exists()
            for layer in selected
        ):
            raise FileExistsError("A layer preview already exists")
        images = DragonfruitSlicer().preview_layers(archive, selected)
        for layer, image in images.items():
            output = output_directory / f"layer-{layer}.png"
            with output.open("xb") as stream:
                stream.write(image)
        saved(*(output_directory / f"layer-{layer}.png" for layer in images))
    except (BaseSlicerError, OSError, OverflowError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@prusa_commands.command("create-project")
@orca_commands.command("create-project")
def create_project(
    ctx: typer.Context,
    project: Annotated[Path, typer.Argument(help="Project settings as JSON.")],
    output: Output = Path("."),
) -> None:
    """Create a 3MF project from the existing project model."""
    try:
        output = output_path(output, project, THREE_MF_EXTENSION)
        settings = Project3MFCreate.model_validate_json(
            project.read_bytes(), extra="forbid"
        )
        if selected_backend(ctx) == OrcaSlicer.__name__:
            result = OrcaSlicer().create_project(
                settings, output_file_path=output
            )
        else:
            result = PrusaSlicer().create_project(
                settings, output_file_path=output
            )
        saved(result)
    except (BaseSlicerError, OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@prusa_commands.command("settings-schema")
@prusa_sla_commands.command("settings-schema")
@orca_commands.command("settings-schema")
@dragonfruit_commands.command("settings-schema")
def settings_schema(
    ctx: typer.Context,
    search: Annotated[
        str | None, typer.Option(help="Find fields by name.")
    ] = None,
    group: Annotated[
        str | None,
        typer.Option(help="Restrict results to a schema definition."),
    ] = None,
) -> None:
    """Print the JSON schema of the existing slice settings model."""
    slicer = selected_backend(ctx)
    match slicer:
        case _ if slicer == PrusaSlicer.__name__:
            schema = PSFDMSliceSettings.model_json_schema()
        case _ if slicer == PrusaSlicerSLA.__name__:
            schema = PSSLASliceSettings.model_json_schema()
        case _ if slicer == OrcaSlicer.__name__:
            schema = TypeAdapter(OrcaSlicerSliceSettingsType).json_schema()
        case _ if slicer == DragonfruitSlicer.__name__:
            schema = DragonfruitSliceSettings.model_json_schema()
        case _:
            raise typer.BadParameter("A slicer must be selected")
    if search or group:
        query = (search or "").casefold()
        schema = {
            name: matches
            for name, definition in {
                "root": schema,
                **schema.get("$defs", {}),
            }.items()
            if group is None or group == name
            if (
                matches := {
                    key: field
                    for key, field in definition.get("properties", {}).items()
                    if query in key.casefold()
                }
            )
        }
    typer.echo(json.dumps(schema, indent=2))


@prusa_commands.command()
@prusa_sla_commands.command()
@orca_commands.command()
@dragonfruit_commands.command()
def info(
    ctx: typer.Context,
    files: Annotated[list[Path], typer.Argument(help="Model files.")],
) -> None:
    """Inspect model files."""
    slicer = selected_backend(ctx)
    try:
        models = get_engine(slicer).info(*files)
        display(
            json.dumps(
                [model.model_dump(mode="json") for model in models], indent=2
            )
        )
    except (BaseSlicerError, OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


def selected_operation(
    ctx: typer.Context,
) -> Literal["estimate", "slice", "validate-configuration"]:
    match ctx.info_name:
        case "estimate":
            return "estimate"
        case "slice":
            return "slice"
        case "validate-configuration":
            return "validate-configuration"
        case _:
            raise typer.BadParameter("An operation must be selected")


def remove_overridden_options[T: (OrcaPrintOptions, PrusaPrintOptions)](
    options: T | None, fields: set[str]
) -> T | None:
    if options is None or not fields:
        return options
    return type(options).model_validate(
        options.model_dump(exclude=fields, exclude_unset=True)
    )


def orca_group_options(
    process: str | None,
    filament: str | None,
    overrides: OrcaSlicerProcessOptions | None,
) -> tuple[OrcaSlicerProcessOptions | None, OrcaSlicerFilamentOptions | None]:
    if process is not None:
        overrides = merge_settings(
            OrcaSlicerProcessOptions.model_validate_json(
                process, extra="forbid"
            ),
            overrides,
        )
    filament_overrides = (
        OrcaSlicerFilamentOptions.model_validate_json(filament, extra="forbid")
        if filament is not None
        else None
    )
    return overrides, filament_overrides


@prusa_commands.command("estimate")
@prusa_commands.command("slice")
@prusa_commands.command("validate-configuration")
def prusa_operation(
    ctx: typer.Context,
    files: Annotated[list[Path], typer.Argument(help="Model files.")],
    overwrite: Overwrite = False,
    strict: Strict = False,
    require_check: RequiredChecks = None,
    settings: Annotated[
        Path | None, typer.Option(help="JSON slice settings file.")
    ] = None,
    print_options: Annotated[
        str | None,
        typer.Option("--options", help="Native print options as JSON."),
    ] = None,
    transform: Annotated[
        str | None, typer.Option(help="Model transformations as JSON.")
    ] = None,
    gcode_options: Annotated[
        str | None, typer.Option(help="G-code settings as JSON.")
    ] = None,
    printer_profile: Annotated[
        PrusaPrinterProfile | None,
        typer.Option(
            help="Printer profile.",
            parser=partial(profile_parser, TypeAdapter(PrusaPrinterProfile)),
        ),
    ] = None,
    material_profile: Annotated[
        PrusaMaterialProfile | None,
        typer.Option(
            help="Material profile.",
            parser=partial(profile_parser, TypeAdapter(PrusaMaterialProfile)),
        ),
    ] = None,
    print_profile: Annotated[
        PrusaProcessProfile | None,
        typer.Option(
            help="Print profile.",
            parser=partial(profile_parser, TypeAdapter(PrusaProcessProfile)),
        ),
    ] = None,
    layer_height: Annotated[
        float | None, typer.Option(help="Layer height in mm.")
    ] = None,
    fill_density: Annotated[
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
        int | None, typer.Option(help="3MF plate number.")
    ] = None,
    output: Annotated[
        Path | None, typer.Option(help="Slice file or directory.")
    ] = None,
    output_directory: Annotated[
        Path | None, typer.Option(help="Output directory.")
    ] = None,
) -> None:
    """Slice, estimate, or validate using PrusaSlicer."""
    backend = selected_backend(ctx)
    operation = selected_operation(ctx)
    if (strict or require_check) and operation != "validate-configuration":
        raise typer.BadParameter(
            "Validation flags require validate-configuration"
        )
    output_directory = slice_directory(
        operation, output, output_directory, settings, overwrite
    )
    if all(
        value is None
        for value in (
            printer_profile,
            print_options,
            transform,
            gcode_options,
            material_profile,
            print_profile,
            layer_height,
            fill_density,
            perimeters,
            supports,
            plate_id,
            output_directory,
        )
    ):
        run(
            backend,
            files,
            settings,
            operation,
            overwrite=overwrite,
            strict=strict,
            require_check=require_check,
        )
        return
    try:
        data = settings.read_bytes() if settings is not None else None
        gcode_overrides = (
            GcodeMiscOptions.model_validate_json(gcode_options, extra="forbid")
            if gcode_options is not None
            else None
        )
        if backend == PrusaSlicer.__name__:
            base = (
                PSFDMSliceSettings.model_validate_json(data, extra="forbid")
                if data is not None
                else PSFDMSliceSettings(output=Path(gettempdir()))
            )
            overrides = PSFDMSliceSettings(
                output=output_directory or base.output,
                options=PrusaPrintOptions.model_validate_json(print_options)
                if print_options is not None
                else None,
                transform_options=PrusaTransformOptions.model_validate_json(
                    transform, extra="forbid"
                )
                if transform is not None
                else None,
                gcode_misc_options=gcode_overrides,
                printer_profile=printer_profile,
                material_profile=material_profile,
                print_profile=print_profile,
                plate_id=plate_id,
                layers_and_perimeters_options=PrusaLayersOptions(
                    layer_height=layer_height, perimeters=perimeters
                )
                if layer_height is not None or perimeters is not None
                else None,
                infill_options=PrusaInfillOptions(fill_density=fill_density)
                if fill_density is not None
                else None,
                support_material=PrusaSupportOptions(support_material=supports)
                if supports is not None
                else None,
            )
            merged = merge_settings(base, overrides)
        else:
            sla_base = (
                PSSLASliceSettings.model_validate_json(data, extra="forbid")
                if data is not None
                else PSSLASliceSettings(output=Path(gettempdir()))
            )
            sla_overrides = PSSLASliceSettings(
                output=output_directory or sla_base.output,
                options=PrusaPrintOptions.model_validate_json(print_options)
                if print_options is not None
                else None,
                transform_options=PrusaTransformOptions.model_validate_json(
                    transform, extra="forbid"
                )
                if transform is not None
                else None,
                printer_profile=printer_profile,
                material_profile=material_profile,
                print_profile=print_profile,
                plate_id=plate_id,
                layers_perimeters_options=PrusaSLALayersOptions(
                    layer_height=layer_height
                )
                if layer_height is not None
                else None,
                supports_options=PrusaSLASupportOptions(
                    supports_enable=supports
                )
                if supports is not None
                else None,
            )
            merged = merge_settings(sla_base, sla_overrides)
        overridden = {
            name
            for name, value in (
                ("layer_height", layer_height),
                ("fill_density", fill_density),
                ("perimeters", perimeters),
                (
                    "support_material"
                    if backend == PrusaSlicer.__name__
                    else "supports_enable",
                    supports,
                ),
            )
            if value is not None
        }
        if gcode_overrides is not None:
            overridden.update(gcode_overrides.model_fields_set)
        merged.options = remove_overridden_options(merged.options, overridden)
        run(
            backend,
            files,
            merged,
            operation,
            output=output,
            overwrite=overwrite,
            strict=strict,
            require_check=require_check,
        )
    except (OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@prusa_sla_commands.command("estimate")
@prusa_sla_commands.command("slice")
@prusa_sla_commands.command("validate-configuration")
def prusa_sla_operation(
    ctx: typer.Context,
    files: Annotated[list[Path], typer.Argument(help="Model files.")],
    overwrite: Overwrite = False,
    strict: Strict = False,
    require_check: RequiredChecks = None,
    settings: Annotated[
        Path | None, typer.Option(help="JSON slice settings file.")
    ] = None,
    print_options: Annotated[
        str | None,
        typer.Option("--options", help="Native print options as JSON."),
    ] = None,
    transform: Annotated[
        str | None, typer.Option(help="Model transformations as JSON.")
    ] = None,
    printer_profile: Annotated[
        PrusaPrinterProfile | None,
        typer.Option(
            help="Printer profile.",
            parser=partial(profile_parser, TypeAdapter(PrusaPrinterProfile)),
        ),
    ] = None,
    material_profile: Annotated[
        PrusaMaterialProfile | None,
        typer.Option(
            help="Material profile.",
            parser=partial(profile_parser, TypeAdapter(PrusaMaterialProfile)),
        ),
    ] = None,
    print_profile: Annotated[
        PrusaProcessProfile | None,
        typer.Option(
            help="Print profile.",
            parser=partial(profile_parser, TypeAdapter(PrusaProcessProfile)),
        ),
    ] = None,
    layer_height: Annotated[
        float | None, typer.Option(help="Layer height in mm.")
    ] = None,
    supports: Annotated[
        bool | None,
        typer.Option("--supports/--no-supports", help="Generate supports."),
    ] = None,
    plate_id: Annotated[
        int | None, typer.Option(help="3MF plate number.")
    ] = None,
    output: Annotated[
        Path | None, typer.Option(help="Slice file or directory.")
    ] = None,
    output_directory: Annotated[
        Path | None, typer.Option(help="Output directory.")
    ] = None,
) -> None:
    """Slice, estimate, or validate using PrusaSlicer SLA."""
    prusa_operation(
        ctx,
        files,
        settings=settings,
        print_options=print_options,
        transform=transform,
        printer_profile=printer_profile,
        material_profile=material_profile,
        print_profile=print_profile,
        layer_height=layer_height,
        supports=supports,
        plate_id=plate_id,
        output=output,
        overwrite=overwrite,
        strict=strict,
        require_check=require_check,
        output_directory=output_directory,
    )


OrcaBed = Literal[
    "Cool Plate",
    "Default Plate",
    "Engineering Plate",
    "High Temp Plate",
    "Supertack Plate",
    "Textured Cool Plate",
    "Textured PEI Plate",
]


def validate_orca_nozzle(
    merged: OrcaSlicerSliceSettingsType, nozzle: float | None
) -> None:
    if nozzle is None:
        return
    if not merged.printer:
        raise ValueError("--nozzle requires a printer profile")
    machine = orca_profile(
        merged.profile, merged.printer, "machine", merged.printer
    )
    diameters = TypeAdapter(list[float]).validate_python(
        machine.get("nozzle_diameter")
    )
    if (
        merged.options
        and "nozzle_diameter" in merged.options.model_fields_set
        and merged.options.nozzle_diameter != diameters
    ):
        raise ValueError("Nozzle override conflicts with the printer profile")
    if set(diameters) != {nozzle}:
        raise ValueError("--nozzle conflicts with the printer profile")


def apply_orca_options(
    merged: OrcaSlicerSliceSettingsType,
    bed_type: OrcaBed | None,
    color: list[str] | None,
    support_type: SupportType | None,
    supports: bool | None,
) -> None:
    if support_type and supports is False:
        raise ValueError("--support-type conflicts with --no-supports")
    if bed_type or color:
        native = merged.options or OrcaPrintOptions()
        if bed_type:
            native.curr_bed_type = bed_type
        if color:
            if any(not fullmatch(r"#[0-9a-fA-F]{6}", item) for item in color):
                raise ValueError("Expected #RRGGBB for --color")
            if merged.filaments and len(color) != len(merged.filaments):
                raise ValueError("Provide one --color per filament")
            native.filament_colour = color
        merged.options = native


def orca_for_settings(orca: OrcaSlicerSliceSettingsType | None) -> OrcaSlicer:
    return (
        OrcaSlicer(
            slicer_settings=OrcaCatalogSlicerSettings(printer=orca.printer)
            if isinstance(orca, OrcaCatalogSliceSettings)
            else TypeAdapter(OrcaSlicerSlicerSettingsType).validate_python(
                {"profile": orca.profile}
            )
        )
        if orca is not None
        else OrcaSlicer()
    )


@orca_commands.command("resolve-configuration")
def resolve_configuration(
    files: Annotated[list[Path], typer.Argument(help="Model files.")],
    settings: Annotated[
        Path | None, typer.Option(help="JSON slice settings.")
    ] = None,
    compare: Annotated[
        Path | None,
        typer.Option(help="Second JSON settings file for the same models."),
    ] = None,
) -> None:
    """Compare requested options with Orca's snapshot without exporting files."""
    try:
        adapter = TypeAdapter(OrcaSlicerSliceSettingsType)
        base = (
            adapter.validate_json(settings.read_bytes(), extra="forbid")
            if settings
            else None
        )
        report_data = orca_for_settings(base).resolve_configuration(
            *files, settings=base
        )
        conflicts = set(report_data.conflicts)
        if compare:
            variant = adapter.validate_json(
                compare.read_bytes(), extra="forbid"
            )
            other = orca_for_settings(variant).resolve_configuration(
                *files, settings=variant
            )
            conflicts.update(other.conflicts)
            payload = report_data.compare(other).model_dump_json(
                exclude_unset=True
            )
        else:
            payload = report_data.model_dump_json(exclude_unset=True)
        if conflicts:
            display(
                json.dumps(
                    {
                        "code": "CONFIGURATION_MISMATCH",
                        "conflicts": sorted(conflicts),
                        "report": json.loads(payload),
                    }
                )
            )
            raise typer.Exit(1)
        display(payload)
    except (BaseSlicerError, OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@orca_commands.command("estimate")
@orca_commands.command("slice")
@orca_commands.command("validate-configuration")
def orca_operation(
    ctx: typer.Context,
    files: Annotated[list[Path], typer.Argument(help="Model files.")],
    overwrite: Overwrite = False,
    strict: Strict = False,
    require_check: RequiredChecks = None,
    settings: Annotated[
        Path | None, typer.Option(help="JSON slice settings file.")
    ] = None,
    print_options: Annotated[
        str | None,
        typer.Option("--options", help="Native print options as JSON."),
    ] = None,
    transform: Annotated[
        str | None, typer.Option(help="Model transformations as JSON.")
    ] = None,
    process_options: Annotated[
        str | None, typer.Option(help="Process settings as JSON.")
    ] = None,
    filament_options: Annotated[
        str | None, typer.Option(help="Filament settings as JSON.")
    ] = None,
    profile: Annotated[
        OrcaSlicerProfileEnum | None,
        typer.Option(help="Printer profile family."),
    ] = None,
    printer: Annotated[
        OrcaPrinterProfile | None,
        typer.Option(
            help="Printer profile.",
            parser=partial(profile_parser, TypeAdapter(OrcaPrinterProfile)),
        ),
    ] = None,
    nozzle: Annotated[
        float | None,
        typer.Option(
            min=0.01,
            help="Require this nozzle diameter in the selected printer profile (mm).",
        ),
    ] = None,
    filament: Annotated[
        list[MaterialProfile] | None,
        typer.Option(
            "--filament",
            "--material",
            help="Filament profiles; repeat for each slot.",
            parser=partial(profile_parser, TypeAdapter(MaterialProfile)),
        ),
    ] = None,
    color: Annotated[
        list[str] | None,
        typer.Option(help="Filament #RRGGBB in slot order. Repeat for AMS."),
    ] = None,
    bed_type: Annotated[
        OrcaBed | None,
        typer.Option(help="Orca build plate."),
    ] = None,
    support_type: Annotated[
        SupportType | None,
        typer.Option(help="Enable the selected support type."),
    ] = None,
    material_assignment: Annotated[
        list[str] | None,
        typer.Option(
            help="Material assignment as JSON; repeat for each object or part."
        ),
    ] = None,
    process: Annotated[
        ProcessProfile | None,
        typer.Option(
            "--process",
            "--quality",
            help="Print process profile.",
            parser=partial(profile_parser, TypeAdapter(ProcessProfile)),
        ),
    ] = None,
    layer_height: Annotated[
        float | None, typer.Option(help="Layer height in mm.")
    ] = None,
    sparse_infill_density: Annotated[
        str | None, typer.Option(help="Sparse infill density, for example 15%.")
    ] = None,
    wall_loops: Annotated[
        int | None, typer.Option(help="Number of wall loops.")
    ] = None,
    supports: Annotated[
        bool | None,
        typer.Option("--supports/--no-supports", help="Generate supports."),
    ] = None,
    plate_id: Annotated[
        int | None, typer.Option(help="3MF plate number.")
    ] = None,
    output: Annotated[
        Path | None, typer.Option(help="Slice file or directory.")
    ] = None,
    output_directory: Annotated[
        Path | None, typer.Option(help="Output directory.")
    ] = None,
) -> None:
    """Slice, estimate, or validate using OrcaSlicer."""
    operation = selected_operation(ctx)
    if (strict or require_check) and operation != "validate-configuration":
        raise typer.BadParameter(
            "Validation flags require validate-configuration"
        )
    output_directory = slice_directory(
        operation, output, output_directory, settings, overwrite
    )
    if all(
        value is None
        for value in (
            profile,
            print_options,
            transform,
            process_options,
            filament_options,
            printer,
            nozzle,
            filament,
            material_assignment,
            color,
            bed_type,
            support_type,
            process,
            layer_height,
            sparse_infill_density,
            wall_loops,
            supports,
            plate_id,
            output_directory,
        )
    ):
        run(
            OrcaSlicer.__name__,
            files,
            settings,
            operation,
            overwrite=overwrite,
            strict=strict,
            require_check=require_check,
        )
        return
    try:
        adapter = TypeAdapter(OrcaSlicerSliceSettingsType)
        if settings is not None:
            base = adapter.validate_json(settings.read_bytes(), extra="forbid")
        elif profile is not None:
            base = adapter.validate_python({"profile": profile})
        elif printer is not None:
            base = adapter.validate_python({"printer": printer})
        else:
            base = adapter.validate_python({})
        family = profile
        if printer is not None:
            printer_family = adapter.validate_python(
                {"printer": printer}
            ).profile
            if family is not None and family != printer_family:
                raise ValueError("Printer conflicts with the profile family")
            family = printer_family
        if family is not None and family != base.profile:
            base = adapter.validate_json(
                base.model_copy(
                    update={
                        "profile": family,
                        "printer": printer
                        if printer is not None
                        else base.printer,
                    }
                ).model_dump_json(exclude_unset=True)
            )
        process_overrides = (
            OrcaSlicerProcessOptions(
                layers_and_perimeters=OrcaLayersOptions(
                    layer_height=layer_height, wall_loops=wall_loops
                )
                if layer_height is not None or wall_loops is not None
                else None,
                infill=OrcaInfillOptions(
                    sparse_infill_density=sparse_infill_density
                )
                if sparse_infill_density is not None
                else None,
                support=OrcaSupportOptions(
                    enable_support=True if support_type else supports,
                    support_type=support_type,
                )
                if supports is not None or support_type
                else None,
            )
            if any(
                value is not None
                for value in (
                    layer_height,
                    wall_loops,
                    sparse_infill_density,
                    supports,
                    support_type,
                )
            )
            else None
        )
        process_overrides, filament_overrides = orca_group_options(
            process_options, filament_options, process_overrides
        )
        overrides = type(base).model_validate(
            {
                "profile": base.profile,
                "options": OrcaPrintOptions.model_validate_json(print_options)
                if print_options is not None
                else None,
                "transform_options": OrcaTransformOptions.model_validate_json(
                    transform, extra="forbid"
                )
                if transform is not None
                else base.transform_options,
                "printer": printer if printer is not None else base.printer,
                "filaments": filament,
                "material_assignments": [
                    OrcaMaterialAssignment.model_validate_json(item)
                    for item in material_assignment
                ]
                if material_assignment is not None
                else None,
                "process": process,
                "plate_id": plate_id,
                "outputdir": output_directory,
                "gcode_3mf": output.name.lower().endswith(GCODE_3MF_SUFFIX)
                if output and not output.is_dir()
                else base.gcode_3mf,
                "process_options": process_overrides,
                "filament_options": filament_overrides,
            }
        )
        merged = merge_settings(base, overrides)
        overridden = {
            name
            for name, value in (
                ("layer_height", layer_height),
                ("sparse_infill_density", sparse_infill_density),
                ("wall_loops", wall_loops),
                ("enable_support", supports),
            )
            if value is not None
        }
        overridden.update(
            (process_overrides or OrcaSlicerProcessOptions()).to_dict()
        )
        overridden.update(
            (filament_overrides or OrcaSlicerFilamentOptions()).to_dict()
        )
        merged.options = remove_overridden_options(merged.options, overridden)
        apply_orca_options(merged, bed_type, color, support_type, supports)
        validate_orca_nozzle(merged, nozzle)
        run(
            OrcaSlicer.__name__,
            files,
            merged,
            operation,
            output=output,
            overwrite=overwrite,
            strict=strict,
            require_check=require_check,
        )
    except (OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


@dragonfruit_commands.command("estimate")
@dragonfruit_commands.command("slice")
@dragonfruit_commands.command("validate-configuration")
def dragonfruit_operation(
    ctx: typer.Context,
    files: Annotated[list[Path], typer.Argument(help="Model files.")],
    overwrite: Overwrite = False,
    strict: Strict = False,
    require_check: RequiredChecks = None,
    settings: Annotated[
        Path | None, typer.Option(help="JSON slice settings file.")
    ] = None,
    job_options: Annotated[
        str | None, typer.Option("--job", help="Slice job settings as JSON.")
    ] = None,
    output_format: Annotated[
        str | None, typer.Option(help="SLA archive format, for example .ctb.")
    ] = None,
    format_version: Annotated[
        str | None, typer.Option(help="SLA archive format version.")
    ] = None,
    width_px: Annotated[
        int | None, typer.Option(help="Output width in pixels.")
    ] = None,
    height_px: Annotated[
        int | None, typer.Option(help="Output height in pixels.")
    ] = None,
    source_width_px: Annotated[
        int | None, typer.Option(help="Source width in pixels.")
    ] = None,
    source_height_px: Annotated[
        int | None, typer.Option(help="Source height in pixels.")
    ] = None,
    layer_height_mm: Annotated[
        float | None, typer.Option(help="Layer height in mm.")
    ] = None,
    exposure_time_s: Annotated[
        float | None, typer.Option(help="Normal exposure time in seconds.")
    ] = None,
    bottom_exposure_time_s: Annotated[
        float | None, typer.Option(help="Bottom exposure time in seconds.")
    ] = None,
    bottom_layer_count: Annotated[
        int | None, typer.Option(help="Number of bottom layers.")
    ] = None,
    material_density_g_ml: Annotated[
        float | None, typer.Option(help="Resin density in g/ml.")
    ] = None,
    build_width_mm: Annotated[
        float | None, typer.Option(help="Build width in mm.")
    ] = None,
    build_depth_mm: Annotated[
        float | None, typer.Option(help="Build depth in mm.")
    ] = None,
    build_height_mm: Annotated[
        float | None, typer.Option(help="Build height in mm.")
    ] = None,
    lift_distance_mm: Annotated[
        float | None, typer.Option(help="Lift distance in mm.")
    ] = None,
    lift_speed_mm_min: Annotated[
        float | None, typer.Option(help="Lift speed in mm/min.")
    ] = None,
    retract_speed_mm_min: Annotated[
        float | None, typer.Option(help="Retract speed in mm/min.")
    ] = None,
    auto_supports: Annotated[
        bool | None, typer.Option(help="Generate supports.")
    ] = None,
    wait_before_exposure_s: Annotated[
        float | None, typer.Option(help="Wait before exposure in seconds.")
    ] = None,
    wait_after_exposure_s: Annotated[
        float | None, typer.Option(help="Wait after exposure in seconds.")
    ] = None,
    object_elevation_mm: Annotated[
        float | None, typer.Option(help="Object elevation in mm.")
    ] = None,
    scan_pixel_size_mm: Annotated[
        float | None, typer.Option(help="Support scan resolution in mm.")
    ] = None,
    support_spacing_mm: Annotated[
        float | None, typer.Option(help="Support spacing in mm.")
    ] = None,
    support_pillar_diameter_mm: Annotated[
        float | None, typer.Option(help="Support pillar diameter in mm.")
    ] = None,
    support_tip_diameter_mm: Annotated[
        float | None, typer.Option(help="Support tip diameter in mm.")
    ] = None,
    support_head_height_mm: Annotated[
        float | None, typer.Option(help="Support head height in mm.")
    ] = None,
    support_base_diameter_mm: Annotated[
        float | None, typer.Option(help="Support base diameter in mm.")
    ] = None,
    support_base_height_mm: Annotated[
        float | None, typer.Option(help="Support base height in mm.")
    ] = None,
    threads: Annotated[
        int | None, typer.Option(help="Number of worker threads.")
    ] = None,
    output: Annotated[
        Path | None, typer.Option(help="Slice file or directory.")
    ] = None,
    output_directory: Annotated[
        Path | None, typer.Option(help="Output directory.")
    ] = None,
) -> None:
    """Slice, estimate, or validate using Dragonfruit."""
    operation = selected_operation(ctx)
    if (strict or require_check) and operation != "validate-configuration":
        raise typer.BadParameter(
            "Validation flags require validate-configuration"
        )
    output_directory = slice_directory(
        operation, output, output_directory, settings, overwrite
    )
    values = {
        "layer_height_mm": layer_height_mm,
        "exposure_time_s": exposure_time_s,
        "bottom_exposure_time_s": bottom_exposure_time_s,
        "bottom_layer_count": bottom_layer_count,
        "material_density_g_ml": material_density_g_ml,
        "build_width_mm": build_width_mm,
        "build_depth_mm": build_depth_mm,
        "build_height_mm": build_height_mm,
        "lift_distance_mm": lift_distance_mm,
        "lift_speed_mm_min": lift_speed_mm_min,
        "retract_speed_mm_min": retract_speed_mm_min,
        "auto_supports": auto_supports,
        "wait_before_exposure_s": wait_before_exposure_s,
        "wait_after_exposure_s": wait_after_exposure_s,
        "object_elevation_mm": object_elevation_mm,
        "scan_pixel_size_mm": scan_pixel_size_mm,
        "support_spacing_mm": support_spacing_mm,
        "support_pillar_diameter_mm": support_pillar_diameter_mm,
        "support_tip_diameter_mm": support_tip_diameter_mm,
        "support_head_height_mm": support_head_height_mm,
        "support_base_diameter_mm": support_base_diameter_mm,
        "support_base_height_mm": support_base_height_mm,
        "threads": threads,
    }
    provided = {
        name: value for name, value in values.items() if value is not None
    }
    job_values = {
        name: value
        for name, value in {
            "output_format": output_format,
            "format_version": format_version,
            "width_px": width_px,
            "height_px": height_px,
            "source_width_px": source_width_px,
            "source_height_px": source_height_px,
        }.items()
        if value is not None
    }
    if (
        not provided
        and not job_values
        and output_directory is None
        and job_options is None
    ):
        run(
            DragonfruitSlicer.__name__,
            files,
            settings,
            operation,
            overwrite=overwrite,
            strict=strict,
            require_check=require_check,
        )
        return
    try:
        base = (
            DragonfruitSliceSettings.model_validate_json(
                settings.read_bytes(), extra="forbid"
            )
            if settings is not None
            else DragonfruitSliceSettings()
        )
        if job_options is not None:
            base.job = merge_settings(
                base.job, SliceJob.model_validate_json(job_options)
            )
        estimate_values = (
            base.estimate.model_dump(exclude_unset=True)
            if base.estimate is not None
            else {}
        )
        estimate_values.update(provided)
        estimate = EstimateSettings.model_validate(estimate_values)
        job = SliceJob.model_validate(
            job_values
            | {
                name: value
                for name, value in provided.items()
                if name
                in {"layer_height_mm", "build_width_mm", "build_depth_mm"}
            }
        )
        overrides = DragonfruitSliceSettings(
            output=output_directory
            or (
                base.output if "output" in base.model_fields_set else Path(".")
            ),
            estimate=estimate,
            job=job,
        )
        merged = merge_settings(base, overrides)
        run(
            DragonfruitSlicer.__name__,
            files,
            merged,
            operation,
            output=output,
            overwrite=overwrite,
            strict=strict,
            require_check=require_check,
        )
    except (OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error


type BackendSettings = (
    PSFDMSliceSettings
    | PSSLASliceSettings
    | OrcaSlicerSliceSettingsType
    | DragonfruitSliceSettings
)


def read_settings[T: BackendSettings](
    adapter: TypeAdapter[T], settings: Path | BackendSettings | None
) -> T | None:
    if isinstance(settings, Path):
        return adapter.validate_json(settings.read_bytes(), extra="forbid")
    return adapter.validate_python(settings) if settings is not None else None


def run(
    slicer: str,
    files: list[Path],
    settings: Path | BackendSettings | None,
    operation: Literal["estimate", "slice", "validate-configuration"],
    *,
    output: Path | None = None,
    overwrite: bool = False,
    strict: bool = False,
    require_check: list[ConfigurationCheck] | None = None,
) -> None:
    try:
        match slicer:
            case _ if slicer == PrusaSlicer.__name__:
                prusa_fdm = read_settings(
                    TypeAdapter[PSFDMSliceSettings](PSFDMSliceSettings),
                    settings,
                )
                engine = PrusaSlicer()
                action = (
                    engine.estimate
                    if operation == "estimate"
                    else engine.slice
                    if operation == "slice"
                    else engine.validate_configuration
                )
                with progress(operation):
                    result = action(*files, settings=prusa_fdm)
            case _ if slicer == PrusaSlicerSLA.__name__:
                prusa_sla = read_settings(
                    TypeAdapter[PSSLASliceSettings](PSSLASliceSettings),
                    settings,
                )
                sla_engine = PrusaSlicerSLA()
                sla_action = (
                    sla_engine.estimate
                    if operation == "estimate"
                    else sla_engine.slice
                    if operation == "slice"
                    else sla_engine.validate_configuration
                )
                with progress(operation):
                    result = sla_action(*files, settings=prusa_sla)
            case _ if slicer == OrcaSlicer.__name__:
                orca = read_settings(
                    TypeAdapter[OrcaSlicerSliceSettingsType](
                        OrcaSlicerSliceSettingsType
                    ),
                    settings,
                )
                if operation == "slice" and orca and orca.outputdir is None:
                    orca.outputdir = Path(".")
                orca_engine = orca_for_settings(orca)
                orca_action = (
                    orca_engine.estimate
                    if operation == "estimate"
                    else orca_engine.slice
                    if operation == "slice"
                    else orca_engine.validate_configuration
                )
                with progress(operation):
                    result = orca_action(*files, settings=orca)
            case _ if slicer == DragonfruitSlicer.__name__:
                dragonfruit = read_settings(
                    TypeAdapter[DragonfruitSliceSettings](
                        DragonfruitSliceSettings
                    ),
                    settings,
                )
                if (
                    operation == "slice"
                    and dragonfruit
                    and "output" not in dragonfruit.model_fields_set
                ):
                    dragonfruit.output = Path(".")
                dragonfruit_engine = DragonfruitSlicer()
                dragonfruit_action = (
                    dragonfruit_engine.estimate
                    if operation == "estimate"
                    else dragonfruit_engine.slice
                    if operation == "slice"
                    else dragonfruit_engine.validate_configuration
                )
                with progress(operation):
                    result = dragonfruit_action(*files, settings=dragonfruit)
            case _:
                raise typer.BadParameter("A slicer must be selected")
        save_slice(result, files[0], output, overwrite)
        report(result, strict, require_check)
    except (BaseSlicerError, OSError, ValueError) as error:
        failure(error)
        raise typer.Exit(1) from error
