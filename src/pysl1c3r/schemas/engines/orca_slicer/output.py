# Generated from native definitions. Regenerate instead of editing.
from typing import Annotated, Any

from pydantic import ConfigDict, Field, model_validator

from pysl1c3r.core import BaseSlicerResult


class FilamentUsage(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    extruder: Annotated[int, Field(ge=0, le=18446744073709551615)]
    material_g: float
    material_ml: float
    model_material_g: float
    model_material_ml: float
    support_material_g: float
    support_material_ml: float
    flush_material_g: float
    flush_material_ml: float
    wipe_tower_material_g: float
    wipe_tower_material_ml: float


class Estimate(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    material_g: float
    material_ml: float
    estimated_print_time: float
    model_material_g: float
    model_material_ml: float
    support_material_g: float
    support_material_ml: float
    filaments: list[FilamentUsage]


class Result(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    estimate: Estimate
    output_path: str
    settings_json: str
    validation_error: str
    model_checked: bool
    calculation_time: float

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data: Any) -> Any:
        return data


class ModelInfo(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    min_x: float
    min_y: float
    min_z: float
    max_x: float
    max_y: float
    max_z: float
    volume: float
    number_of_facets: Annotated[int, Field(ge=0, le=18446744073709551615)]
    number_of_parts: Annotated[int, Field(ge=-2147483648, le=2147483647)]
    manifold: bool


class PreparedMesh(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    info: ModelInfo
    transform: tuple[
        tuple[float, float, float, float],
        tuple[float, float, float, float],
        tuple[float, float, float, float],
        tuple[float, float, float, float],
    ]


class PreviewPart(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    part_index: Annotated[int, Field(ge=0, le=18446744073709551615)]
    name: str
    role: str

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data: Any) -> Any:
        return data


class PreviewObject(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    object_index: Annotated[int, Field(ge=0, le=18446744073709551615)]
    name: str
    instance_count: Annotated[int, Field(ge=0, le=18446744073709551615)]
    parts: list[PreviewPart]

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data: Any) -> Any:
        return data


class MaterialAssignment(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    object_index: Annotated[int, Field(ge=0, le=18446744073709551615)]
    part_index: Annotated[int, Field(ge=0, le=18446744073709551615)] | None
    filament_slot: Annotated[int, Field(ge=0, le=18446744073709551615)]


class GCodeMove(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    layer: Annotated[int, Field(ge=0, le=4294967295)]
    tool: Annotated[int, Field(ge=0, le=4294967295)]
    extrusion: bool
    start: tuple[float, float, float]
    end: tuple[float, float, float]


class STLDiagnostics(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    open_edges: Annotated[int, Field(ge=0, le=18446744073709551615)]
    non_manifold_edges: Annotated[int, Field(ge=0, le=18446744073709551615)]
    non_manifold_vertices: bool | None
    inconsistent_winding_edges: Annotated[
        int, Field(ge=0, le=18446744073709551615)
    ]
    degenerate_faces: Annotated[int, Field(ge=0, le=18446744073709551615)]
    disconnected: bool | None
    outward_orientation: bool | None
    self_intersections: bool | None


class ModelPartDiagnostics(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    object_index: Annotated[int, Field(ge=0, le=18446744073709551615)]
    object_name: str
    part_index: Annotated[int, Field(ge=0, le=18446744073709551615)]
    part_name: str
    geometry: STLDiagnostics

    @model_validator(mode="before")
    @classmethod
    def validate_model_before_init(cls, data: Any) -> Any:
        return data


class ModelGeometryDiagnostics(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    parts: list[ModelPartDiagnostics]
    placed_surface_intersections: bool | None


class STLRepairStats(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    edges_fixed: Annotated[int, Field(ge=-2147483648, le=2147483647)]
    degenerate_facets: Annotated[int, Field(ge=-2147483648, le=2147483647)]
    facets_removed: Annotated[int, Field(ge=-2147483648, le=2147483647)]
    facets_reversed: Annotated[int, Field(ge=-2147483648, le=2147483647)]
    backwards_edges: Annotated[int, Field(ge=-2147483648, le=2147483647)]


class ProfileCompatibility(BaseSlicerResult):
    model_config = ConfigDict(
        extra="forbid",
        populate_by_name=True,
        validate_default=True,
        strict=True,
        allow_inf_nan=False,
        from_attributes=True,
    )
    errors: list[tuple[str, str]]
    checked: bool


__all__ = [
    "Estimate",
    "FilamentUsage",
    "GCodeMove",
    "MaterialAssignment",
    "ModelGeometryDiagnostics",
    "ModelInfo",
    "ModelPartDiagnostics",
    "PreparedMesh",
    "PreviewObject",
    "PreviewPart",
    "ProfileCompatibility",
    "Result",
    "STLDiagnostics",
    "STLRepairStats",
]
