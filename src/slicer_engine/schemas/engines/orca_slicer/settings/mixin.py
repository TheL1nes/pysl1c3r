from enum import Enum
from typing import Generic, TypeVar

from pydantic import BaseModel, DirectoryPath, Field

from slicer_engine.schemas.engines.orca_slicer.options import (
    OrcaSlicerFilamentOptions,
    OrcaSlicerMachineOptions,
    OrcaSlicerProcessOptions,
    TransformOptions,
)

__all__ = ["BaseOrcaSlicerSettings"]


ProfileType = TypeVar("ProfileType", bound=Enum)
PrinterType = TypeVar("PrinterType", bound=str)
FilamentType = TypeVar("FilamentType", bound=str)
ProcessType = TypeVar("ProcessType", bound=str)


class BaseOrcaSlicerSettings(
    BaseModel,
    Generic[  # noqa: UP046
        ProfileType, PrinterType, FilamentType, ProcessType
    ],
):
    profile: ProfileType | None = None
    printer: PrinterType | None = None
    filaments: list[FilamentType] | None = Field(default=None, min_length=1)
    process: ProcessType | None = None

    outputdir: DirectoryPath | None = None

    transform_options: TransformOptions = Field(
        default_factory=TransformOptions
    )

    process_options: OrcaSlicerProcessOptions | None = Field(
        default=None,
        description="Optional process parameter overrides",
    )

    filament_options: OrcaSlicerFilamentOptions | None = Field(
        default=None,
        description="Optional filament parameter overrides",
    )

    machine_options: OrcaSlicerMachineOptions | None = Field(
        default=None,
        description=(
            "Optional machine (printer) parameter overrides, including the "
            "retraction and Z-hop family"
        ),
    )
