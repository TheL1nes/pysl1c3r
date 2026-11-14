from enum import Enum
from typing import Generic, TypeVar

from pydantic import BaseModel, DirectoryPath, Field

from pysl1c3r.schemas.engines.orca_slicer.input import PrintOptions
from pysl1c3r.schemas.engines.orca_slicer.material_assignment import (
    OrcaMaterialAssignment,
)
from pysl1c3r.schemas.engines.orca_slicer.options import (
    OrcaSlicerFilamentOptions,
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
    options: PrintOptions | None = None
    profile: ProfileType | None = None
    printer: PrinterType | None = None
    filaments: list[FilamentType] | None = Field(default=None, min_length=1)
    process: ProcessType | None = None

    outputdir: DirectoryPath | None = None
    plate_id: int | None = Field(default=None, ge=1, le=2147483647)
    material_assignments: list[OrcaMaterialAssignment] | None = None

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
    slot_filament_options: list[OrcaSlicerFilamentOptions | None] | None = (
        Field(
            default=None,
            description="Optional overrides for each filament slot in profile order",
        )
    )
