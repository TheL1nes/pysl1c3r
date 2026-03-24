from pydantic import Field

from slicer_engine.core import BaseOrcaSlicerFilamentOptions

__all__ = ["TemperatureOptions"]


class TemperatureOptions(BaseOrcaSlicerFilamentOptions):
    """Temperature settings for OrcaSlicer filament configuration.

    OrcaSlicer stores temperatures as lists (one per extruder).
    """

    # nozzle_temperature
    nozzle_temperature: list[int] | None = Field(
        default=None,
        min_length=1,
        description="Nozzle temperature per extruder",
    )

    # nozzle_temperature_initial_layer
    nozzle_temperature_initial_layer: list[int] | None = Field(
        default=None,
        min_length=1,
        description="Nozzle temperature for first layer per extruder",
    )

    # hot_plate_temp
    hot_plate_temp: list[int] | None = Field(
        default=None,
        min_length=1,
        description="Hot plate temperature per extruder",
    )

    # hot_plate_temp_initial_layer
    hot_plate_temp_initial_layer: list[int] | None = Field(
        default=None,
        min_length=1,
        description="Hot plate temperature for first layer per extruder",
    )

    # cool_plate_temp
    cool_plate_temp: list[int] | None = Field(
        default=None,
        min_length=1,
        description="Cool plate temperature per extruder",
    )

    # cool_plate_temp_initial_layer
    cool_plate_temp_initial_layer: list[int] | None = Field(
        default=None,
        min_length=1,
        description="Cool plate temperature for first layer per extruder",
    )

    # eng_plate_temp
    eng_plate_temp: list[int] | None = Field(
        default=None,
        min_length=1,
        description="Engineering plate temperature per extruder",
    )

    # eng_plate_temp_initial_layer
    eng_plate_temp_initial_layer: list[int] | None = Field(
        default=None,
        min_length=1,
        description="Engineering plate temperature for first layer per extruder",
    )

    # textured_plate_temp
    textured_plate_temp: list[int] | None = Field(
        default=None,
        min_length=1,
        description="Textured plate temperature per extruder",
    )

    # textured_plate_temp_initial_layer
    textured_plate_temp_initial_layer: list[int] | None = Field(
        default=None,
        min_length=1,
        description="Textured plate temperature for first layer per extruder",
    )
