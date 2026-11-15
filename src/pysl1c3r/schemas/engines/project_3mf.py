from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, FilePath, field_validator

from pysl1c3r.core import BaseSlicerResult

__all__ = [
    "Project3MF",
    "Project3MFBaseMaterial",
    "Project3MFBaseMaterialGroup",
    "Project3MFBoundingBox",
    "Project3MFColorGroup",
    "Project3MFComponent",
    "Project3MFInstance",
    "Project3MFMaterialConfiguration",
    "Project3MFMaterialSlot",
    "Project3MFMeshBounds",
    "Project3MFMetadataLoss",
    "Project3MFNormalizationLoss",
    "Project3MFNormalizationResult",
    "Project3MFObject",
    "Project3MFObjectMetadata",
    "Project3MFObjectType",
    "Project3MFPart",
    "Project3MFPartBounds",
    "Project3MFPartBoundsStatus",
    "Project3MFPartReference",
    "Project3MFPartReferenceStatus",
    "Project3MFPartRole",
    "Project3MFPartSettings",
    "Project3MFPlacedObject",
    "Project3MFPlate",
    "Project3MFPlateInstance",
    "Project3MFPlateReferenceStatus",
    "Project3MFPreview",
    "Project3MFPreviewFormat",
    "Project3MFPreviewScope",
    "Project3MFPrintSettings",
    "Project3MFPrinter",
    "Project3MFPropertyKind",
    "Project3MFPropertyLoss",
    "Project3MFPropertyStatus",
    "Project3MFResolvedTriangleProperty",
    "Project3MFSavedEstimate",
    "Project3MFSavedMaterial",
    "Project3MFSettings",
    "Project3MFSource",
    "Project3MFTransform",
    "Project3MFTriangleProperty",
    "Project3MFUnit",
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


class Project3MFObjectType(StrEnum):
    MODEL = "model"
    SOLID_SUPPORT = "solidsupport"
    SUPPORT = "support"
    SURFACE = "surface"
    OTHER = "other"


class Project3MFPreviewFormat(StrEnum):
    PNG = "image/png"
    JPEG = "image/jpeg"


class Project3MFPreviewScope(StrEnum):
    PROJECT = "project"
    PLATE = "plate"
    OBJECT = "object"


class Project3MFPlateReferenceStatus(StrEnum):
    RESOLVED = "resolved"
    MISSING = "missing"
    AMBIGUOUS = "ambiguous"


class Project3MFPropertyKind(StrEnum):
    BASE_MATERIAL = "base-material"
    COLOR = "color"


class Project3MFPropertyStatus(StrEnum):
    RESOLVED = "resolved"
    NO_PROPERTY = "no-property"
    MISSING_INDEX = "missing-index"
    MISSING_GROUP = "missing-group"
    UNKNOWN_GROUP = "unknown-group"
    INVALID_INDEX = "invalid-index"
    INVALID_BASE_GRADIENT = "invalid-base-gradient"


class Project3MFPartBoundsStatus(StrEnum):
    MEASURED = "measured"
    MISSING_RANGE = "missing-range"


class Project3MFPartReferenceStatus(StrEnum):
    RESOLVED = "resolved"
    MISSING_ID = "missing-id"
    MISSING_COMPONENT = "missing-component"
    AMBIGUOUS = "ambiguous"


class Project3MFPartRole(StrEnum):
    MODEL = "model"
    NEGATIVE = "negative"
    MODIFIER = "modifier"
    SUPPORT_ENFORCER = "support-enforcer"
    SUPPORT_BLOCKER = "support-blocker"


class Project3MFMaterialConfiguration(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    filament_colour: list[str] | None = None
    flush_volumes_matrix: list[Annotated[float, Field(ge=0)]] | None = None
    flush_multiplier: list[Annotated[float, Field(ge=0)]] | None = None
    flush_multiplier_fast: list[Annotated[float, Field(ge=0)]] | None = None

    @field_validator("filament_colour", mode="before")
    @classmethod
    def normalize_colours(
        cls, colours: list[str | None] | None
    ) -> list[str] | None:
        return (
            ["" if colour is None else colour for colour in colours]
            if isinstance(colours, list)
            else colours
        )


class Project3MFSettings(BaseModel):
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
    printable_area: list[str] = Field(default_factory=list)
    bed_shape: str | None = None
    layer_height: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    initial_layer_print_height: float | None = Field(
        default=None, gt=0, allow_inf_nan=False
    )
    wall_loops: int | None = Field(default=None, ge=0, le=1000)
    top_shell_layers: int | None = Field(default=None, ge=0, le=2147483647)
    bottom_shell_layers: int | None = Field(default=None, ge=0, le=2147483647)
    top_shell_thickness: float | None = Field(
        default=None, ge=0, allow_inf_nan=False
    )
    bottom_shell_thickness: float | None = Field(
        default=None, ge=0, allow_inf_nan=False
    )
    sparse_infill_density: float | None = Field(
        default=None, ge=0, le=100, allow_inf_nan=False
    )
    wall_generator: Literal["classic", "arachne"] | None = None

    @field_validator("sparse_infill_density", mode="before")
    @classmethod
    def parse_infill_percent(
        cls, value: str | float | int | None
    ) -> str | float | int | None:
        return value.removesuffix("%") if isinstance(value, str) else value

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
    model_config = ConfigDict(allow_inf_nan=False)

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


class Project3MFPrintSettings(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    source: Project3MFSource = Project3MFSource.BAMBU_COMPATIBLE
    layer_height_mm: float | None = Field(default=None, gt=0)
    first_layer_height_mm: float | None = Field(default=None, gt=0)
    perimeters: int | None = Field(default=None, ge=0, le=1000)
    top_solid_layers: int | None = Field(default=None, ge=0, le=2147483647)
    bottom_solid_layers: int | None = Field(default=None, ge=0, le=2147483647)
    top_solid_min_thickness_mm: float | None = Field(default=None, ge=0)
    bottom_solid_min_thickness_mm: float | None = Field(default=None, ge=0)
    fill_density_percent: float | None = Field(default=None, ge=0, le=100)
    perimeter_generator: Literal["classic", "arachne"] | None = None


class Project3MFPrinter(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    source: Project3MFSource = Project3MFSource.BAMBU_COMPATIBLE
    model: str | None = None
    profile: str | None = None
    nozzle_diameters_mm: list[Annotated[float, Field(gt=0)] | None] = Field(
        default_factory=list
    )
    bed_shape_mm: list[tuple[float, float]] | None = None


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
    model_config = ConfigDict(allow_inf_nan=False)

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


class Project3MFComponent(BaseSlicerResult):
    object_id: int = Field(ge=1)
    model_path: str
    transform: Project3MFTransform = Field(default_factory=Project3MFTransform)


Project3MFPercent = Annotated[
    str, Field(pattern=r"^[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?%$")
]
Project3MFSpeed = Annotated[float, Field(ge=0)] | Project3MFPercent


class Project3MFPartSettings(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    perimeter_speed: float | None = Field(default=None, ge=0)
    external_perimeter_speed: Project3MFSpeed | None = None
    infill_speed: float | None = Field(default=None, ge=0)
    solid_infill_speed: Project3MFSpeed | None = None
    top_solid_infill_speed: Project3MFSpeed | None = None


class Project3MFPart(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    part_id: int | None = Field(default=None, ge=1)
    name: str | None = None
    kind: str | None = None
    role: Project3MFPartRole | None = None
    settings: Project3MFPartSettings | None = None
    other_metadata_keys: list[str] = Field(default_factory=list)
    declared_extruder: int | None = Field(default=None, ge=0)
    first_triangle: int | None = Field(default=None, ge=0)
    last_triangle: int | None = Field(default=None, ge=0)
    volume_matrix: (
        tuple[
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
            float,
            float,
            float,
            float,
        ]
        | None
    ) = None


class Project3MFObjectMetadata(BaseSlicerResult):
    source: Project3MFSource
    name: str | None = None
    settings: Project3MFPartSettings | None = None
    other_metadata_keys: list[str] = Field(default_factory=list)
    declared_extruder: int | None = Field(default=None, ge=0)
    parts: list[Project3MFPart]


class Project3MFPartReference(BaseSlicerResult):
    model_path: str
    object_id: int = Field(ge=1)
    part_index: int = Field(ge=0)
    part: Project3MFPart
    status: Project3MFPartReferenceStatus
    component_index: int | None = Field(default=None, ge=0)
    component: Project3MFComponent | None = None


class Project3MFObject(BaseSlicerResult):
    object_id: int = Field(ge=1)
    name: str | None = None
    model_path: str
    unit: Project3MFUnit
    object_type: Project3MFObjectType = Project3MFObjectType.MODEL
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
    model_config = ConfigDict(allow_inf_nan=False)

    slot: int = Field(ge=1)
    length_m: float | None = Field(default=None, ge=0)
    material_g: float | None = Field(default=None, ge=0)


class Project3MFSavedEstimate(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    source: Project3MFSource = Project3MFSource.BAMBU_COMPATIBLE
    plate_id: int = Field(ge=1)
    estimated_print_time: float | None = Field(default=None, ge=0)
    material_g: float | None = Field(default=None, ge=0)
    materials: list[Project3MFSavedMaterial] = Field(default_factory=list)


class Project3MFTriangleProperty(BaseSlicerResult):
    model_path: str
    object_id: int = Field(ge=1)
    triangle_index: int = Field(ge=0)
    property_group_id: int | None = Field(default=None, ge=1)
    first_property_index: int | None = Field(default=None, ge=0)
    second_property_index: int | None = Field(default=None, ge=0)
    third_property_index: int | None = Field(default=None, ge=0)
    bambu_paint_color: str | None = None
    bambu_paint_supports: str | None = None
    bambu_paint_seam: str | None = None
    prusa_mmu_segmentation: str | None = None
    prusa_custom_supports: str | None = None
    prusa_custom_seam: str | None = None
    prusa_fuzzy_skin: str | None = None


class Project3MFBoundingBox(BaseSlicerResult):
    model_config = ConfigDict(allow_inf_nan=False)

    min_mm: tuple[float, float, float]
    max_mm: tuple[float, float, float]
    size_mm: tuple[float, float, float]


class Project3MFMeshBounds(BaseSlicerResult):
    model_path: str
    object_id: int = Field(ge=1)
    instance_index: int = Field(ge=0)
    placed_index: int = Field(ge=0)
    triangle_count: int = Field(ge=0)
    bounds: Project3MFBoundingBox | None


class Project3MFPartBounds(BaseSlicerResult):
    model_path: str
    object_id: int = Field(ge=1)
    instance_index: int = Field(ge=0)
    placed_index: int = Field(ge=0)
    part_index: int = Field(ge=0)
    part: Project3MFPart
    status: Project3MFPartBoundsStatus
    triangle_count: int | None = Field(default=None, ge=0)
    bounds: Project3MFBoundingBox | None = None


class Project3MFResolvedTriangleProperty(BaseSlicerResult):
    model_path: str
    object_id: int = Field(ge=1)
    triangle_index: int = Field(ge=0)
    property_group_id: int | None = Field(default=None, ge=1)
    property_indices: tuple[int | None, int | None, int | None]
    kind: Project3MFPropertyKind | None = None
    status: Project3MFPropertyStatus
    material_names: tuple[str | None, str | None, str | None] = (
        None,
        None,
        None,
    )
    display_colors: tuple[str | None, str | None, str | None] = (
        None,
        None,
        None,
    )
    model_colors: tuple[str | None, str | None, str | None] = (None, None, None)


class Project3MF(BaseSlicerResult):
    file_path: FilePath
    root_model_path: str
    unit: Project3MFUnit
    application: str | None = None
    printers: list[Project3MFPrinter] = Field(default_factory=list)
    prusa_filament_vendor: str | None = None
    material_slots: list[Project3MFMaterialSlot] | None = None
    print_settings: Project3MFPrintSettings | None = None
    project_setting_keys: list[str] | None = None
    previews: list[Project3MFPreview] = Field(default_factory=list)
    saved_estimates: list[Project3MFSavedEstimate] | None = None
    base_material_groups: list[Project3MFBaseMaterialGroup] = Field(
        default_factory=list
    )
    color_groups: list[Project3MFColorGroup] = Field(default_factory=list)
    objects: list[Project3MFObject]
    instances: list[Project3MFInstance]
    plates: list[Project3MFPlate] | None = None


class Project3MFNormalizationLoss(StrEnum):
    SOURCE_METADATA = "source metadata and slicer-specific settings"
    PROJECT_SETTINGS = "project settings"
    PLATES = "plate assignments"
    PLATE_NAMES = "plate names"
    OBJECT_METADATA = "object metadata"
    UNREFERENCED_OBJECTS = "unreferenced 3MF objects"
    PART_METADATA = "part metadata"
    MATERIALS = "material profiles and other material settings"
    MATERIAL_COLORS = "material colors"
    MATERIAL_TYPES = "material types"
    MATERIAL_DENSITIES = "material densities"
    MATERIAL_DIAMETERS = "material diameters"
    VISUAL_PROPERTIES = "standard 3MF visual properties"
    PREVIEWS = "previews"
    ESTIMATES = "saved estimates"


class Project3MFMetadataLoss(BaseSlicerResult):
    model_path: str
    object_id: int = Field(ge=1)
    part_index: int | None = Field(default=None, ge=0)
    part_id: int | None = Field(default=None, ge=1)
    keys: list[str] = Field(min_length=1)


class Project3MFPropertyLoss(BaseSlicerResult):
    model_path: str
    object_id: int = Field(ge=1)
    object_defaults: bool = False
    triangle_overrides: bool = False


class Project3MFNormalizationResult(BaseSlicerResult):
    output_file_path: FilePath
    object_count: int = Field(ge=0)
    part_count: int = Field(ge=0)
    bed_shape_mm: list[tuple[float, float]] | None = None
    losses: list[Project3MFNormalizationLoss]
    metadata_losses: list[Project3MFMetadataLoss] = Field(default_factory=list)
    property_losses: list[Project3MFPropertyLoss] = Field(default_factory=list)
    omitted_objects: list[Project3MFObject] = Field(default_factory=list)
    project_setting_losses: list[str] = Field(default_factory=list)
