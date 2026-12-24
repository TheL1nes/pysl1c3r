from zipfile import ZipFile

from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFMaterialSlot,
    Project3MFPrinter,
    Project3MFSettings,
    Project3MFSource,
)

__all__ = ["read_bambu_project_settings", "read_prusa_project_settings"]

BAMBU_PROJECT_SETTINGS_PATH = "Metadata/project_settings.config"
PRUSA_PROJECT_SETTINGS_PATH = "Metadata/Slic3r_PE.config"
XML_SIZE_LIMIT = 64 * 1024 * 1024


def slot_value[T](values: list[T], index: int) -> T | None:
    return values[index] if index < len(values) else None


def read_bambu_project_settings(
    archive: ZipFile,
) -> tuple[Project3MFPrinter | None, list[Project3MFMaterialSlot] | None]:
    if BAMBU_PROJECT_SETTINGS_PATH not in archive.namelist():
        return None, None
    info = archive.getinfo(BAMBU_PROJECT_SETTINGS_PATH)
    if info.file_size > XML_SIZE_LIMIT:
        raise ValueError("3MF project settings exceed size limit")
    settings = Project3MFSettings.model_validate_json(archive.read(info))
    return project_settings_result(settings, Project3MFSource.BAMBU_COMPATIBLE)


def project_settings_result(
    settings: Project3MFSettings, source: Project3MFSource
) -> tuple[Project3MFPrinter | None, list[Project3MFMaterialSlot] | None]:
    printer = None
    if (
        settings.printer_model
        or settings.printer_settings_id
        or settings.printer_technology
        or settings.nozzle_diameter
        or settings.printable_area
    ):
        bed_shape = []
        for point in settings.printable_area:
            coordinates = point.split("x")
            if len(coordinates) != 2:
                raise ValueError("Invalid 3MF printable area point")
            bed_shape.append((float(coordinates[0]), float(coordinates[1])))
        printer = Project3MFPrinter(
            source=source,
            technology=settings.printer_technology,
            model=settings.printer_model or None,
            profile=settings.printer_settings_id or None,
            nozzle_diameters_mm=settings.nozzle_diameter,
            bed_shape_mm=bed_shape or None,
        )
    slot_fields = {
        "filament_colour",
        "filament_type",
        "filament_vendor",
        "filament_settings_id",
        "filament_ids",
        "filament_density",
        "filament_diameter",
    }
    if not (settings.model_fields_set & slot_fields):
        return printer, None
    count = max(
        len(settings.filament_colour),
        len(settings.filament_type),
        len(settings.filament_vendor),
        len(settings.filament_settings_id),
        len(settings.filament_ids),
        len(settings.filament_density),
        len(settings.filament_diameter),
    )
    slots = [
        Project3MFMaterialSlot(
            source=source,
            slot=index + 1,
            color=slot_value(settings.filament_colour, index),
            material=slot_value(settings.filament_type, index),
            manufacturer=slot_value(settings.filament_vendor, index),
            profile=slot_value(settings.filament_settings_id, index),
            filament_id=slot_value(settings.filament_ids, index),
            density_g_cm3=slot_value(settings.filament_density, index),
            diameter_mm=slot_value(settings.filament_diameter, index),
        )
        for index in range(count)
    ]
    return printer, slots


def parse_prusa_quoted(value: str, index: int) -> tuple[str, int]:
    chars: list[str] = []
    index += 1
    while index < len(value) and value[index] != '"':
        char = value[index]
        if char == "\\":
            index += 1
            if index == len(value):
                raise ValueError("Invalid escaped Prusa configuration value")
            char = {"n": "\n", "r": "\r"}.get(value[index], value[index])
        chars.append(char)
        index += 1
    if index == len(value):
        raise ValueError("Unterminated Prusa configuration value")
    return "".join(chars), index + 1


def parse_prusa_strings(value: str) -> list[str]:
    result: list[str] = []
    index = 0
    while index < len(value):
        while index < len(value) and value[index] in " \t":
            index += 1
        if index == len(value):
            break
        if value[index] == '"':
            part, index = parse_prusa_quoted(value, index)
            while index < len(value) and value[index] in " \t":
                index += 1
            if index < len(value) and value[index] != ";":
                raise ValueError("Invalid Prusa configuration value separator")
        else:
            end = value.find(";", index)
            end = len(value) if end < 0 else end
            part, index = value[index:end], end
        result.append(part)
        if index < len(value):
            index += 1
            if index == len(value):
                result.append("")
    return result


def parse_prusa_scalar(value: str) -> str:
    chars = iter(value)
    result: list[str] = []
    for char in chars:
        if char == "\\":
            escaped = next(chars, None)
            if escaped is None:
                raise ValueError("Invalid escaped Prusa configuration value")
            char = {"n": "\n", "r": "\r"}.get(escaped, escaped)
        result.append(char)
    return "".join(result)


def read_prusa_project_settings(
    archive: ZipFile,
) -> tuple[
    Project3MFPrinter | None, list[Project3MFMaterialSlot] | None, str | None
]:
    if PRUSA_PROJECT_SETTINGS_PATH not in archive.namelist():
        return None, None, None
    info = archive.getinfo(PRUSA_PROJECT_SETTINGS_PATH)
    if info.file_size > XML_SIZE_LIMIT:
        raise ValueError("3MF project settings exceed size limit")
    scalar_fields = {
        "printer_model",
        "printer_settings_id",
        "printer_technology",
        "filament_vendor",
    }
    vector_fields = {"filament_colour", "filament_type", "filament_settings_id"}
    numeric_fields = {
        "bed_shape",
        "filament_density",
        "filament_diameter",
        "nozzle_diameter",
    }
    data: dict[str, str | list[str]] = {}
    vendor: str | None = None
    for line in archive.read(info).decode("utf-8-sig").splitlines():
        if not line.startswith("; "):
            continue
        key, separator, value = line[2:].partition(" = ")
        if (
            not separator
            or key not in scalar_fields | vector_fields | numeric_fields
        ):
            continue
        target = "printable_area" if key == "bed_shape" else key
        if target in data or (key == "filament_vendor" and vendor is not None):
            raise ValueError(f"Duplicate Prusa project setting: {key}")
        if key == "filament_vendor":
            vendor = parse_prusa_scalar(value)
        elif key in vector_fields:
            data[key] = parse_prusa_strings(value)
        elif key in numeric_fields:
            data[target] = value.split(",") if value else []
        else:
            data[key] = parse_prusa_scalar(value)
    settings = Project3MFSettings.model_validate(data)
    printer, slots = project_settings_result(settings, Project3MFSource.PRUSA)
    return printer, slots, vendor or None
