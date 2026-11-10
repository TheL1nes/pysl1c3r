import json

from pydantic import BaseModel, JsonValue, TypeAdapter

from slicer_engine.core.schema.mixin import BaseSlicerSchema
from slicer_engine.schemas.engines.orca_slicer.options.transform_options import (
    TransformOptions as OrcaTransformOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.options.transform_options import (
    TransformOptions as PrusaTransformOptions,
)

__all__ = ["merge_settings", "native_transforms"]


def merge_settings[Settings: BaseModel](
    settings: Settings, overrides: BaseModel | None
) -> Settings:
    adapter = TypeAdapter(dict[str, JsonValue])
    values: dict[str, JsonValue] = {}
    changes: dict[str, JsonValue] = {}
    serialized = adapter.validate_json(
        settings.model_dump_json(exclude_none=True)
    )
    for source, target in ((settings, values), (overrides, changes)):
        if source is None:
            continue
        target.update(
            adapter.validate_json(
                source.model_dump_json(exclude_unset=True, exclude_none=True)
            )
        )
        for name in type(source).model_fields:
            value = getattr(source, name)
            if isinstance(value, BaseModel):
                target[name] = adapter.validate_json(
                    value.model_dump_json(exclude_unset=True, exclude_none=True)
                )
            elif source is settings and isinstance(value, list):
                target[name] = serialized[name]
    pending = [(values, changes)]
    while pending:
        target, incoming = pending.pop()
        for name, value in incoming.items():
            previous = target.get(name)
            if isinstance(previous, dict) and isinstance(value, dict):
                pending.append((previous, value))
            elif value is not None:
                target[name] = value
    return type(settings).model_validate_json(json.dumps(values))


def native_transforms(
    settings: PrusaTransformOptions | OrcaTransformOptions | None,
) -> str:
    if settings is None:
        return "{}"
    excluded = set(BaseSlicerSchema.model_fields)
    if isinstance(settings, OrcaTransformOptions):
        if (
            settings.orient
            or settings.allow_rotations
            or settings.allow_multicolor_oneplate
            or settings.assemble
            or settings.convert_unit
        ):
            raise ValueError(
                "Requested Orca transform is not supported by the native binding"
            )
        excluded.update(
            (
                "orient",
                "allow_rotations",
                "allow_multicolor_oneplate",
                "assemble",
                "convert_unit",
                "repetitions",
                "clone_objects",
                "skip_objects",
            )
        )
        if any(
            value is not None
            for value in (
                settings.repetitions,
                settings.clone_objects,
                settings.skip_objects,
            )
        ):
            raise ValueError(
                "Requested Orca transform is not supported by the native binding"
            )
    else:
        if settings.split or any(
            value is not None
            for value in (
                settings.align_xy,
                settings.center,
                settings.cut,
                settings.duplicate,
                settings.duplicate_grid,
                settings.scale_to_fit,
            )
        ):
            raise ValueError(
                "Requested Prusa transform is not supported by the native binding"
            )
        excluded.update(
            (
                "align_xy",
                "center",
                "cut",
                "duplicate",
                "duplicate_grid",
                "scale_to_fit",
                "split",
            )
        )
    return settings.model_dump_json(
        exclude_unset=True, exclude_none=True, exclude=excluded
    )
