from typing import Literal
from zipfile import ZipFile

from pydantic import BaseModel, ConfigDict, Field, field_validator

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFSource,
)
from slicer_engine.utils.project_3mf.settings import (
    BAMBU_PROJECT_SETTINGS_PATH,
    XML_SIZE_LIMIT,
)

__all__ = ["prusa_settings", "unconverted_settings"]


class BambuPrintSettings(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, extra="allow")

    layer_height: float | None = Field(default=None, gt=0)
    initial_layer_print_height: float | None = Field(default=None, gt=0)
    wall_loops: int | None = Field(default=None, ge=0, le=1000)
    top_shell_layers: int | None = Field(default=None, ge=0)
    bottom_shell_layers: int | None = Field(default=None, ge=0)
    top_shell_thickness: float | None = Field(default=None, ge=0)
    bottom_shell_thickness: float | None = Field(default=None, ge=0)
    sparse_infill_density: float | None = Field(default=None, ge=0, le=100)
    wall_generator: Literal["classic", "arachne"] | None = None

    @field_validator("sparse_infill_density", mode="before")
    @classmethod
    def parse_density(cls, value: str | float | None) -> str | float | None:
        if isinstance(value, str):
            if not value.endswith("%"):
                raise ValueError("Infill density must be a percentage")
            return value[:-1]
        return value


def unconverted_settings(archive: ZipFile) -> list[str]:
    if BAMBU_PROJECT_SETTINGS_PATH not in archive.namelist():
        return []
    entry = archive.getinfo(BAMBU_PROJECT_SETTINGS_PATH)
    if entry.file_size > XML_SIZE_LIMIT:
        raise ValueError("3MF project settings exceed size limit")
    source = BambuPrintSettings.model_validate_json(archive.read(entry))
    converted = {
        "printable_area",
        "filament_colour",
        "filament_type",
        "filament_density",
        "filament_diameter",
    }
    return sorted(set(source.model_extra or {}) - converted)


def prusa_print_settings(project: Project3MF) -> list[str]:
    with ZipFile(project.file_path) as archive:
        if BAMBU_PROJECT_SETTINGS_PATH not in archive.namelist():
            return []
        entry = archive.getinfo(BAMBU_PROJECT_SETTINGS_PATH)
        if entry.file_size > XML_SIZE_LIMIT:
            raise ValueError("3MF project settings exceed size limit")
        source = BambuPrintSettings.model_validate_json(archive.read(entry))
    fields = (
        ("layer_height", source.layer_height),
        ("first_layer_height", source.initial_layer_print_height),
        ("perimeters", source.wall_loops),
        ("top_solid_layers", source.top_shell_layers),
        ("bottom_solid_layers", source.bottom_shell_layers),
        ("top_solid_min_thickness", source.top_shell_thickness),
        ("bottom_solid_min_thickness", source.bottom_shell_thickness),
        ("perimeter_generator", source.wall_generator),
    )
    result = [
        f"; {key} = {value}" for key, value in fields if value is not None
    ]
    if source.sparse_infill_density is not None:
        result.append(f"; fill_density = {source.sparse_infill_density}%")
    return result


def prusa_settings(project: Project3MF) -> str:
    printer = next(
        (
            item
            for item in project.printers
            if item.source == Project3MFSource.BAMBU_COMPATIBLE
        ),
        None,
    )
    lines: list[str] = []
    if printer and printer.bed_shape_mm:
        shape = ",".join(f"{x}x{y}" for x, y in printer.bed_shape_mm)
        lines.append(f"; bed_shape = {shape}")
    slots = [
        slot
        for slot in project.material_slots or []
        if slot.source == Project3MFSource.BAMBU_COMPATIBLE
    ]
    for key, values in (
        ("filament_colour", [slot.color for slot in slots]),
        ("filament_type", [slot.material for slot in slots]),
        (
            "filament_density",
            [
                str(slot.density_g_cm3)
                if slot.density_g_cm3 is not None
                else None
                for slot in slots
            ],
        ),
        (
            "filament_diameter",
            [
                str(slot.diameter_mm) if slot.diameter_mm is not None else None
                for slot in slots
            ],
        ),
    ):
        if not any(value is not None for value in values):
            continue
        if any(value is None or "\x00" in value for value in values):
            raise ValueError(f"Incomplete material setting: {key}")
        present = [value for value in values if value is not None]
        if key == "filament_colour" and any(
            len(value) != 7 for value in present
        ):
            raise ValueError("Prusa filament colors must be RGB")
        if key in ("filament_colour", "filament_type"):
            encoded = [
                '"'
                + value.replace("\\", "\\\\")
                .replace('"', '\\"')
                .replace("\n", "\\n")
                .replace("\r", "\\r")
                + '"'
                for value in present
            ]
            lines.append(f"; {key} = {';'.join(encoded)}")
        else:
            lines.append(f"; {key} = {','.join(present)}")
    lines.extend(prusa_print_settings(project))
    return "\n" + "\n".join(lines) + "\n" if lines else ""
