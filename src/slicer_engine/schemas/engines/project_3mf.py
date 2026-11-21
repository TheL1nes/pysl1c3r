from enum import StrEnum

from pydantic import ConfigDict, Field, FilePath

from slicer_engine.core import BaseSlicerResult

__all__ = [
    "Project3MF",
    "Project3MFComponent",
    "Project3MFInstance",
    "Project3MFObject",
    "Project3MFObjectMetadata",
    "Project3MFPart",
    "Project3MFPlacedObject",
    "Project3MFPlate",
    "Project3MFPlateInstance",
    "Project3MFPlateReferenceStatus",
    "Project3MFSource",
    "Project3MFTransform",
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
    BAMBU = "bambu"
    PRUSA = "prusa"


class Project3MFPlateReferenceStatus(StrEnum):
    RESOLVED = "resolved"
    MISSING = "missing"
    AMBIGUOUS = "ambiguous"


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


class Project3MFPart(BaseSlicerResult):
    part_id: int | None = Field(default=None, ge=1)
    name: str | None = None
    kind: str | None = None
    first_triangle: int | None = Field(default=None, ge=0)
    last_triangle: int | None = Field(default=None, ge=0)


class Project3MFObjectMetadata(BaseSlicerResult):
    source: Project3MFSource
    name: str | None = None
    parts: list[Project3MFPart]


class Project3MFObject(BaseSlicerResult):
    object_id: int = Field(ge=1)
    name: str | None = None
    model_path: str
    unit: Project3MFUnit
    slicer_metadata: list[Project3MFObjectMetadata] = Field(
        default_factory=list
    )
    components: list[Project3MFComponent] = Field(default_factory=list)


class Project3MFPlacedObject(BaseSlicerResult):
    object_id: int = Field(ge=1)
    model_path: str
    unit: Project3MFUnit
    transform: Project3MFTransform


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
    instances: list[Project3MFPlateInstance] = Field(default_factory=list)


class Project3MF(BaseSlicerResult):
    file_path: FilePath
    unit: Project3MFUnit
    application: str | None = None
    objects: list[Project3MFObject]
    instances: list[Project3MFInstance]
    plates: list[Project3MFPlate] | None = None
