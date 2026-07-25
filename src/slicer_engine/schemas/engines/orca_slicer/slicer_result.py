"""Results of an OrcaSlicer run.

The per-plate settings are the generated
:class:`~slicer_engine.schemas.engines.orca_slicer.options.OrcaSlicerSliceResultSettings`,
i.e. the same option set the overrides are written into, read back out of the
G-code config block.
"""

from datetime import timedelta

from pydantic import BaseModel, FilePath, computed_field

from slicer_engine.core import (
    BaseSlicerResult,
    OrcaSlicerFDMRunStatusEnum,
    TimeDeltaType,
)

from .options import OrcaSlicerSliceResultSettings

__all__ = [
    "OrcaSlicerSlicePlateResult",
    "OrcaSlicerSlicerResult",
]


class OrcaSlicerSlicePlateResult(BaseModel):
    estimated_first_layer_printing_time_normal_mode: TimeDeltaType
    estimated_time: TimeDeltaType
    model_printing_time: TimeDeltaType

    filament_used_cm3: float
    filament_used_mm: float
    filament_used_g: float = 0
    filament_cost_value: float = 0

    gcode_path: FilePath

    slice_settings: OrcaSlicerSliceResultSettings


class OrcaSlicerSlicerResult(BaseSlicerResult):
    plates: list[OrcaSlicerSlicePlateResult]
    slicer_run_steps: list[OrcaSlicerFDMRunStatusEnum]
    slicer_run_warnings: dict[OrcaSlicerFDMRunStatusEnum, str]
    slice_time: timedelta

    @computed_field(return_type=timedelta | None)
    @property
    def total_estimated_first_layer_printing_time_normal_mode(
        self,
    ) -> timedelta | None:
        return (
            timedelta(
                seconds=sum(
                    x.estimated_first_layer_printing_time_normal_mode.total_seconds()
                    for x in self.plates
                )
            )
            if self.plates
            else None
        )

    @computed_field(return_type=timedelta | None)
    @property
    def total_estimated_time(self) -> timedelta | None:
        return (
            timedelta(
                seconds=sum(
                    x.estimated_time.total_seconds() for x in self.plates
                )
            )
            if self.plates
            else None
        )

    @computed_field(return_type=timedelta | None)
    @property
    def total_model_printing_time(self) -> timedelta | None:
        return (
            timedelta(
                seconds=sum(
                    x.model_printing_time.total_seconds() for x in self.plates
                )
            )
            if self.plates
            else None
        )

    @computed_field(return_type=float | None)
    @property
    def total_filament_used_cm3(self) -> float | None:
        return (
            sum(x.filament_used_cm3 for x in self.plates)
            if self.plates
            else None
        )

    @computed_field(return_type=float | None)
    @property
    def total_filament_used_mm(self) -> float | None:
        return (
            sum(x.filament_used_mm for x in self.plates)
            if self.plates
            else None
        )

    @computed_field(return_type=float | None)
    @property
    def total_filament_used_g(self) -> float | None:
        return (
            sum(x.filament_used_g for x in self.plates) if self.plates else None
        )

    @computed_field(return_type=float | None)
    @property
    def total_filament_cost_value(self) -> float | None:
        return (
            sum(x.filament_cost_value for x in self.plates)
            if self.plates
            else None
        )
