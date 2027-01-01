from enum import StrEnum
from typing import Annotated, ClassVar, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FilePath,
    field_validator,
    model_validator,
)

from pysl1c3r.core import BaseSlicerResult

__all__ = [
    "Project3MF",
    "Project3MFBaseMaterial",
    "Project3MFBaseMaterialGroup",
    "Project3MFColorGroup",
    "Project3MFComponent",
    "Project3MFCreate",
    "Project3MFCreateObject",
    "Project3MFCreatePart",
    "Project3MFCreatePlate",
    "Project3MFInstance",
    "Project3MFMaterialSlot",
    "Project3MFMetadataLoss",
    "Project3MFNormalizationResult",
    "Project3MFObject",
    "Project3MFObjectMetadata",
    "Project3MFPaintMaterial",
    "Project3MFPaintRegion",
    "Project3MFPaintResult",
    "Project3MFPart",
    "Project3MFPlacedObject",
    "Project3MFPlate",
    "Project3MFPlateInstance",
    "Project3MFPlateMetadataLoss",
    "Project3MFPlateReferenceStatus",
    "Project3MFPreview",
    "Project3MFPreviewFormat",
    "Project3MFPreviewScope",
    "Project3MFPrinter",
    "Project3MFPropertyLoss",
    "Project3MFSavedEstimate",
    "Project3MFSavedMaterial",
    "Project3MFSettings",
    "Project3MFSource",
    "Project3MFTransform",
    "Project3MFUnit",
    "SliceWarning",
]


class Project3MFUnit(StrEnum):
    MICRON = "micron"
    MILLIMETER = "millimeter"
    CENTIMETER = "centimeter"
    INCH = "inch"
    FOOT = "foot"
    METER = "meter"


class Project3MFSource(StrEnum):
    BAMBU_COMPATIBLE = "bambu-compatible"
    PRUSA = "prusa"


class Project3MFPlateReferenceStatus(StrEnum):
    RESOLVED = "resolved"
    MISSING = "missing"
    AMBIGUOUS = "ambiguous"


class Project3MFPreviewFormat(StrEnum):
    PNG = "image/png"
    JPEG = "image/jpeg"


class Project3MFPreviewScope(StrEnum):
    PROJECT = "project"
    PLATE = "plate"
    OBJECT = "object"


class Project3MFSettings(BaseModel):
    printer_technology: Literal["FFF", "SLA"] | None = None
    printable_area: list[str] = Field(default_factory=list)
    filament_colour: list[str | None] = Field(default_factory=list)
    filament_type: list[str | None] = Field(default_factory=list)
    filament_vendor: list[str | None] = Field(default_factory=list)
    filament_settings_id: list[str | None] = Field(default_factory=list)
    filament_ids: list[str | None] = Field(default_factory=list)
    filament_density: list[float | None] = Field(default_factory=list)
    filament_diameter: list[float | None] = Field(default_factory=list)
    printer_model: str | None = None
    printer_settings_id: str | None = None
    nozzle_diameter: list[float | None] = Field(default_factory=list)

    @field_validator(
        "filament_colour",
        "filament_type",
        "filament_vendor",
        "filament_settings_id",
        "filament_ids",
        "filament_density",
        "filament_diameter",
        "nozzle_diameter",
        mode="before",
    )
    @classmethod
    def normalize_empty_values(
        cls, values: list[str | float | None]
    ) -> list[str | float | None]:
        return [None if value in ("", "nil") else value for value in values]


class Project3MFMaterialSlot(BaseSlicerResult):
    model_config: ClassVar[ConfigDict] = ConfigDict(allow_inf_nan=False)

    source: Project3MFSource = Project3MFSource.BAMBU_COMPATIBLE
    slot: int = Field(ge=1)
    color: str | None = Field(
        default=None, pattern=r"^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$"
    )
    material: str | None = None
    manufacturer: str | None = None
    profile: str | None = None
    filament_id: str | None = None
    density_g_cm3: float | None = Field(default=None, gt=0)
    diameter_mm: float | None = Field(default=None, gt=0)


class Project3MFPrinter(BaseSlicerResult):
    model_config: ClassVar[ConfigDict] = ConfigDict(allow_inf_nan=False)

    source: Project3MFSource = Project3MFSource.BAMBU_COMPATIBLE
    technology: Literal["FFF", "SLA"] | None = None
    model: str | None = None
    profile: str | None = None
    bed_shape_mm: list[tuple[float, float]] | None = None
    nozzle_diameters_mm: list[Annotated[float, Field(gt=0)] | None] = Field(
        default_factory=list
    )


class Project3MFBaseMaterial(BaseSlicerResult):
    name: str
    display_color: str = Field(pattern=r"^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$")


class Project3MFBaseMaterialGroup(BaseSlicerResult):
    group_id: int = Field(ge=1)
    model_path: str
    materials: list[Project3MFBaseMaterial]


class Project3MFColorGroup(BaseSlicerResult):
    group_id: int = Field(ge=1)
    model_path: str
    display_properties_id: int | None = Field(default=None, ge=1)
    colors: list[
        Annotated[str, Field(pattern=r"^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$")]
    ]


class Project3MFTransform(BaseSlicerResult):
    model_config: ClassVar[ConfigDict] = ConfigDict(allow_inf_nan=False)

    values: tuple[
        float,
        float,
        float,
        float,
        float,
        float,
        float,
        float,
        float,
        float,
        float,
        float,
    ] = (1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0)


class Project3MFPaintRegion(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(extra="forbid", frozen=True)

    model_path: str = Field(min_length=1)
    object_id: int = Field(ge=1)
    triangle_indices: tuple[Annotated[int, Field(ge=0)], ...] = Field(
        min_length=1
    )


class Project3MFPaintMaterial(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(extra="forbid", frozen=True)

    region: Project3MFPaintRegion
    material_slot: int | None = Field(ge=1)


class Project3MFPaintResult(BaseSlicerResult):
    output_file_path: FilePath
    possibly_stale_entries: list[str] = Field(default_factory=list)


class Project3MFCreatePart(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(extra="forbid")

    file_path: FilePath
    name: str | None = None
    transform: Project3MFTransform = Field(default_factory=Project3MFTransform)
    material_slot: int | None = Field(default=None, ge=1)


class Project3MFCreateObject(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(extra="forbid")

    parts: list[Project3MFCreatePart] = Field(min_length=1)
    name: str | None = None
    transform: Project3MFTransform = Field(default_factory=Project3MFTransform)


class Project3MFCreatePlate(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(extra="forbid")

    plate_id: int = Field(ge=1)
    objects: list[Project3MFCreateObject] = Field(min_length=1)
    name: str | None = None


class Project3MFCreate(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(extra="forbid")

    plates: list[Project3MFCreatePlate] = Field(min_length=1)
    material_slots: list[Project3MFMaterialSlot] = Field(default_factory=list)
    printer: Project3MFPrinter | None = None

    @model_validator(mode="after")
    def validate_references(self) -> "Project3MFCreate":
        if self.printer is not None:
            bed = self.printer.bed_shape_mm
            if bed is not None and len(bed) < 3:
                raise ValueError(
                    "Printer bed shape needs at least three points"
                )
            if any(value is None for value in self.printer.nozzle_diameters_mm):
                raise ValueError("Printer nozzle diameters cannot be missing")
        plate_ids = [plate.plate_id for plate in self.plates]
        slots = [slot.slot for slot in self.material_slots]
        if len(set(plate_ids)) != len(plate_ids):
            raise ValueError("Plate IDs must be unique")
        if len(set(slots)) != len(slots):
            raise ValueError("Material slots must be unique")
        for plate in self.plates:
            for obj in plate.objects:
                for part in obj.parts:
                    if (
                        part.material_slot is not None
                        and part.material_slot not in slots
                    ):
                        raise ValueError(
                            "Part references an unknown material slot"
                        )
        return self


class Project3MFComponent(BaseSlicerResult):
    object_id: int = Field(ge=1)
    model_path: str
    transform: Project3MFTransform = Field(default_factory=Project3MFTransform)


class Project3MFPart(BaseSlicerResult):
    part_id: int | None = Field(default=None, ge=1)
    name: str | None = None
    kind: str | None = None
    declared_extruder: int | None = Field(default=None, ge=0)
    first_triangle: int | None = Field(default=None, ge=0)
    last_triangle: int | None = Field(default=None, ge=0)


class Project3MFObjectMetadata(BaseSlicerResult):
    source: Project3MFSource
    name: str | None = None
    declared_extruder: int | None = Field(default=None, ge=0)
    parts: list[Project3MFPart]


class Project3MFObject(BaseSlicerResult):
    object_id: int = Field(ge=1)
    name: str | None = None
    model_path: str
    unit: Project3MFUnit
    thumbnail_path: str | None = None
    property_group_id: int | None = Field(default=None, ge=1)
    property_index: int | None = Field(default=None, ge=0)
    slicer_metadata: list[Project3MFObjectMetadata] = Field(
        default_factory=list
    )
    components: list[Project3MFComponent] = Field(default_factory=list)


class Project3MFPlacedObject(BaseSlicerResult):
    object_id: int = Field(ge=1)
    model_path: str
    unit: Project3MFUnit
    transform: Project3MFTransform
    component_indices: tuple[Annotated[int, Field(ge=0)], ...] = ()


class Project3MFInstance(BaseSlicerResult):
    object_id: int = Field(ge=1)
    model_path: str
    transform: Project3MFTransform = Field(default_factory=Project3MFTransform)
    printable: bool = True
    placed_objects: list[Project3MFPlacedObject] = Field(default_factory=list)


class Project3MFPlateInstance(BaseSlicerResult):
    object_id: int = Field(ge=1)
    instance_id: int = Field(ge=0)
    status: Project3MFPlateReferenceStatus
    build_item_index: int | None = Field(default=None, ge=0)


class Project3MFPlate(BaseSlicerResult):
    plate_id: int = Field(ge=1)
    name: str | None = None
    thumbnail_path: str | None = None
    instances: list[Project3MFPlateInstance] = Field(default_factory=list)


class Project3MFPreview(BaseSlicerResult):
    path: str
    format: Project3MFPreviewFormat
    scope: Project3MFPreviewScope
    plate_id: int | None = Field(default=None, ge=1)
    object_id: int | None = Field(default=None, ge=1)
    model_path: str | None = None


class Project3MFSavedMaterial(BaseSlicerResult):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", allow_inf_nan=False
    )

    slot: int = Field(ge=1)
    length_m: float | None = Field(default=None, ge=0)
    material_g: float | None = Field(default=None, ge=0)


class SliceWarning(BaseSlicerResult):
    source: Literal["slice_info", "native"]
    sources: list[Literal["slice_info", "native"]] = Field(default_factory=list)
    plate_id: int | None = Field(default=None, ge=1)
    code: str | None = None
    level: int | None = None
    message: str

    @model_validator(mode="after")
    def include_source(self) -> Self:
        if self.source not in self.sources:
            self.sources.insert(0, self.source)
        return self


class Project3MFSavedEstimate(BaseSlicerResult):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", allow_inf_nan=False
    )

    source: Project3MFSource = Project3MFSource.BAMBU_COMPATIBLE
    plate_id: int = Field(ge=1)
    estimated_print_time: float | None = Field(default=None, ge=0)
    material_g: float | None = Field(default=None, ge=0)
    warnings: list[SliceWarning] = Field(default_factory=list)
    materials: list[Project3MFSavedMaterial] = Field(default_factory=list)


class Project3MF(BaseSlicerResult):
    file_path: FilePath
    unit: Project3MFUnit
    application: str | None = None
    orca_slicer_version: str | None = None
    settings_sources: list[Project3MFSource] = Field(default_factory=list)
    printers: list[Project3MFPrinter] = Field(default_factory=list)
    prusa_filament_vendor: str | None = None
    material_slots: list[Project3MFMaterialSlot] | None = None
    previews: list[Project3MFPreview] = Field(default_factory=list)
    saved_estimates: list[Project3MFSavedEstimate] | None = None
    base_material_groups: list[Project3MFBaseMaterialGroup] = Field(
        default_factory=list
    )
    color_groups: list[Project3MFColorGroup] = Field(default_factory=list)
    objects: list[Project3MFObject]
    instances: list[Project3MFInstance]
    plates: list[Project3MFPlate] | None = None


class Project3MFMetadataLoss(BaseSlicerResult):
    object_id: int = Field(ge=1)
    part_index: int | None = Field(default=None, ge=0)
    part_id: int | None = Field(default=None, ge=1)
    keys: list[str] = Field(min_length=1)


class Project3MFPlateMetadataLoss(BaseSlicerResult):
    plate_id: int = Field(ge=1)
    keys: list[str] = Field(min_length=1)


class Project3MFPropertyLoss(BaseSlicerResult):
    model_path: str
    object_id: int = Field(ge=1)
    object_defaults: bool = False
    triangle_overrides: bool = False
    face_properties: bool = False


class Project3MFNormalizationResult(BaseSlicerResult):
    output_file_path: FilePath
    unconverted_settings: list[str] = Field(default_factory=list)
    omitted_archive_entries: list[str] = Field(default_factory=list)
    omitted_objects: list[Project3MFObject] = Field(default_factory=list)
    metadata_losses: list[Project3MFMetadataLoss] = Field(default_factory=list)
    plate_metadata_losses: list[Project3MFPlateMetadataLoss] = Field(
        default_factory=list
    )
    property_losses: list[Project3MFPropertyLoss] = Field(default_factory=list)
