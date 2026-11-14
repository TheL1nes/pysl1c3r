from pathlib import Path
from typing import Annotated

from pydantic import Field, FilePath, validate_call

from pysl1c3r.schemas.engines.uvtools import (
    ArchiveConversion,
    ArchiveDiagnostics,
    ArchiveIssue,
    ArchiveIssueType,
    ArchiveMetadata,
    ArchiveRepair,
    ArchiveThumbnail,
)

from . import uvtools_probe
from .uvtools_probe import (
    IcuRuntimeError,
    IncompatibleRuntimeError,
    InvalidArchiveError,
    SslRuntimeError,
    UnrecognizedArchiveError,
    UnsupportedArchiveError,
    UnsupportedConversionError,
)

__all__ = [
    "IcuRuntimeError",
    "IncompatibleRuntimeError",
    "InvalidArchiveError",
    "SslRuntimeError",
    "UnrecognizedArchiveError",
    "UnsupportedArchiveError",
    "UnsupportedConversionError",
    "convert",
    "diagnostics",
    "metadata",
    "preview_layers",
    "remove_empty_layers",
    "thumbnails",
]

runtime_directory = Path(__file__).resolve().parent
runtime_config = str(runtime_directory / "Probe.runtimeconfig.json")
assembly = str(runtime_directory / "Probe.dll")
dotnet_root = str(runtime_directory / "dotnet")


@validate_call
def convert(file: FilePath, *, output_file_path: Path) -> ArchiveConversion:
    result = uvtools_probe.convert(
        runtime_config, assembly, dotnet_root, str(file), str(output_file_path)
    )
    return ArchiveConversion(
        output_file_path=Path(result.output),
        layers=result.layers,
        changed_layers=result.changed_layers,
        changed_pixels=result.changed_pixels,
        max_difference=result.max_difference,
        losses=result.losses,
    )


@validate_call
def diagnostics(file: FilePath) -> ArchiveDiagnostics:
    report = uvtools_probe.diagnostics(
        runtime_config, assembly, dotnet_root, str(file)
    )
    return ArchiveDiagnostics(
        print_height_checked=report.print_height_checked,
        issues=[
            ArchiveIssue(
                type=ArchiveIssueType[issue.type.name],
                first_layer=issue.first_layer,
                last_layer=issue.last_layer,
                x=issue.x,
                y=issue.y,
                width=issue.width,
                height=issue.height,
                pixels=issue.pixels,
            )
            for issue in report.issues
        ],
    )


@validate_call
def metadata(file: FilePath, *, full: bool = False) -> ArchiveMetadata:
    result = uvtools_probe.metadata(
        runtime_config, assembly, dotnet_root, str(file), full
    )
    return ArchiveMetadata(
        layers=result.layers,
        seconds=result.seconds,
        milliliters=result.milliliters,
        image_volume_ml=result.image_volume_ml,
        recalculated_material_ml=result.recalculated_material_ml,
        stored_seconds=result.stored_seconds,
        stored_milliliters=result.stored_milliliters,
    )


@validate_call
def preview_layers(
    file: FilePath,
    *,
    first: Annotated[int, Field(ge=0)],
    end: Annotated[int, Field(ge=0)],
) -> list[bytes]:
    return uvtools_probe.preview_layers(
        runtime_config, assembly, dotnet_root, str(file), first, end
    )


@validate_call
def remove_empty_layers(
    file: FilePath, *, output_file_path: Path
) -> ArchiveRepair:
    result = uvtools_probe.remove_empty_layers(
        runtime_config, assembly, dotnet_root, str(file), str(output_file_path)
    )
    return ArchiveRepair(
        output_file_path=Path(result.output),
        layers_before=result.layers_before,
        layers_after=result.layers_after,
        removed_layers=result.removed_layers,
        height_before_mm=result.height_before_mm,
        height_after_mm=result.height_after_mm,
        seconds_before=result.seconds_before,
        seconds_after=result.seconds_after,
    )


@validate_call
def thumbnails(file: FilePath) -> list[ArchiveThumbnail]:
    return [
        ArchiveThumbnail(
            width=image.width,
            height=image.height,
            data=image.data,
            source=image.source,
            processing=image.processing,
            format=image.format,
        )
        for image in uvtools_probe.thumbnails(
            runtime_config, assembly, dotnet_root, str(file)
        )
    ]
