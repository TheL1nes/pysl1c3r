from typing import Annotated, ClassVar, Literal
from zipfile import ZipFile

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
)

from pysl1c3r.schemas.engines.orca_slicer.input import (
    PrintOptions as OrcaPrintOptions,
)
from pysl1c3r.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFSettings,
    Project3MFSource,
)
from pysl1c3r.schemas.engines.prusa_slicer.input import (
    PrintOptions as PrusaPrintOptions,
)
from pysl1c3r.utils.project_3mf.settings import (
    BAMBU_PROJECT_SETTINGS_PATH,
    XML_SIZE_LIMIT,
)

__all__ = ["prusa_settings"]


class BambuPrintSettings(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        allow_inf_nan=False, extra="allow"
    )

    layer_height: float | None = Field(default=None, gt=0)
    initial_layer_print_height: float | None = Field(default=None, gt=0)
    wall_loops: int | None = Field(default=None, ge=0, le=1000)
    top_shell_layers: int | None = Field(default=None, ge=0)
    bottom_shell_layers: int | None = Field(default=None, ge=0)
    top_shell_thickness: float | None = Field(default=None, ge=0)
    bottom_shell_thickness: float | None = Field(default=None, ge=0)
    sparse_infill_density: float | None = Field(default=None, ge=0, le=100)
    wall_generator: Literal["classic", "arachne"] | None = None
    skirt_distance: float | None = Field(default=None, ge=0, le=60)
    skirt_height: int | None = Field(default=None, ge=0, le=10000)
    skirt_loops: int | None = Field(default=None, ge=0, le=10)
    enable_support: bool | None = None
    support_on_build_plate_only: bool | None = None
    nozzle_temperature: (
        list[Annotated[int, Field(ge=0, le=1500)] | None] | None
    ) = None
    nozzle_temperature_initial_layer: (
        list[Annotated[int, Field(ge=0, le=1500)] | None] | None
    ) = None

    @field_validator(
        "nozzle_temperature", "nozzle_temperature_initial_layer", mode="before"
    )
    @classmethod
    def parse_temperatures(
        cls, values: list[float | str | None] | None
    ) -> list[float | str | None] | None:
        if not isinstance(values, list):
            return values
        return Project3MFSettings.normalize_empty_values(values)

    @field_validator("sparse_infill_density", mode="before")
    @classmethod
    def parse_density(cls, value: str | float | None) -> str | float | None:
        if isinstance(value, str):
            if not value.endswith("%"):
                raise ValueError("Infill density must be a percentage")
            return value[:-1]
        return value


def prusa_print_settings(
    source: BambuPrintSettings, material_count: int
) -> tuple[list[str], set[str]]:
    unconverted = set(source.model_extra or {})
    fields = (
        ("layer_height", "layer_height", source.layer_height),
        (
            "initial_layer_print_height",
            "first_layer_height",
            source.initial_layer_print_height,
        ),
        ("wall_loops", "perimeters", source.wall_loops),
        ("top_shell_layers", "top_solid_layers", source.top_shell_layers),
        (
            "bottom_shell_layers",
            "bottom_solid_layers",
            source.bottom_shell_layers,
        ),
        (
            "top_shell_thickness",
            "top_solid_min_thickness",
            source.top_shell_thickness,
        ),
        (
            "bottom_shell_thickness",
            "bottom_solid_min_thickness",
            source.bottom_shell_thickness,
        ),
        ("wall_generator", "perimeter_generator", source.wall_generator),
        ("skirt_distance", "skirt_distance", source.skirt_distance),
        ("skirt_height", "skirt_height", source.skirt_height),
        ("skirt_loops", "skirts", source.skirt_loops),
        (
            "sparse_infill_density",
            "fill_density",
            f"{source.sparse_infill_density}%"
            if source.sparse_infill_density is not None
            else None,
        ),
        ("enable_support", "support_material", source.enable_support),
        (
            "support_on_build_plate_only",
            "support_material_buildplate_only",
            source.support_on_build_plate_only,
        ),
    )
    result = []
    for source_key, target_key, value in fields:
        if value is not None:
            if isinstance(value, bool):
                value = int(value)
            result.append(f"; {target_key} = {value}")
        elif source_key in source.model_fields_set:
            unconverted.add(source_key)
    for source_key, target_key, values in (
        ("nozzle_temperature", "temperature", source.nozzle_temperature),
        (
            "nozzle_temperature_initial_layer",
            "first_layer_temperature",
            source.nozzle_temperature_initial_layer,
        ),
    ):
        if (
            values
            and None not in values
            and len(values) == (material_count or 1)
        ):
            result.append(f"; {target_key} = {','.join(map(str, values))}")
        elif source_key in source.model_fields_set:
            unconverted.add(source_key)
    enum_settings, converted = prusa_enum_settings(source)
    result.extend(enum_settings)
    return result, unconverted - converted


def prusa_enum_settings(
    source: BambuPrintSettings,
) -> tuple[list[str], set[str]]:
    result: list[str] = []
    converted: set[str] = set()
    extra_settings = source.model_extra or {}
    for source_key, target_key in (
        ("sparse_infill_pattern", "fill_pattern"),
        ("seam_position", "seam_position"),
        ("draft_shield", "draft_shield"),
    ):
        if source_key not in extra_settings:
            continue
        try:
            orca = OrcaPrintOptions.model_validate(
                {source_key: extra_settings[source_key]}
            )
            value = {
                "sparse_infill_pattern": orca.sparse_infill_pattern,
                "seam_position": orca.seam_position,
                "draft_shield": orca.draft_shield,
            }[source_key]
            PrusaPrintOptions.model_validate({target_key: value})
        except ValidationError:
            continue
        result.append(f"; {target_key} = {value}")
        converted.add(source_key)
    return result, converted


def prusa_settings(
    project: Project3MF, archive: ZipFile
) -> tuple[str, list[str]]:
    source = BambuPrintSettings()
    if BAMBU_PROJECT_SETTINGS_PATH in archive.namelist():
        entry = archive.getinfo(BAMBU_PROJECT_SETTINGS_PATH)
        if entry.file_size > XML_SIZE_LIMIT:
            raise ValueError("3MF project settings exceed size limit")
        source = BambuPrintSettings.model_validate_json(archive.read(entry))
    printer = next(
        (
            item
            for item in project.printers
            if item.source == Project3MFSource.BAMBU_COMPATIBLE
        ),
        None,
    )
    lines: list[str] = []
    converted: set[str] = set()
    if printer and printer.bed_shape_mm:
        shape = ",".join(f"{x}x{y}" for x, y in printer.bed_shape_mm)
        lines.append(f"; bed_shape = {shape}")
        converted.add("printable_area")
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
        converted.add(key)
    print_settings, unconverted = prusa_print_settings(source, len(slots))
    lines.extend(print_settings)
    settings = "\n" + "\n".join(lines) + "\n" if lines else ""
    return settings, sorted(unconverted - converted)
