from pydantic import BaseModel

from pysl1c3r.core.schema.mixin import BaseSlicerSchema
from pysl1c3r.schemas.engines.orca_slicer.options.transform_options import (
    TransformOptions as OrcaTransformOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer.options.transform_options import (
    TransformOptions as PrusaTransformOptions,
)

__all__ = ["merge_settings", "native_transforms"]


def merge_settings[Settings: BaseModel](
    settings: Settings, overrides: BaseModel | None
) -> Settings:
    values = settings.model_dump(exclude_unset=True, exclude_none=True)
    changes = (
        overrides.model_dump(exclude_unset=True, exclude_none=True)
        if overrides is not None
        else {}
    )
    for source, target in ((settings, values), (overrides, changes)):
        if source is None:
            continue
        # In-place edits of defaults do not mark the parent field as set.
        for name in type(source).model_fields.keys() - target.keys():
            value = getattr(source, name)
            if isinstance(value, BaseModel):
                target[name] = value.model_dump(
                    exclude_unset=True, exclude_none=True
                )
            elif source is settings and isinstance(value, list):
                target[name] = value
    pending = [(values, changes)]
    while pending:
        target, incoming = pending.pop()
        for name, value in incoming.items():
            previous = target.get(name)
            if isinstance(previous, dict) and isinstance(value, dict):
                pending.append((previous, value))
            elif value is not None:
                target[name] = value
    return type(settings).model_validate(values)


def native_transforms(
    settings: PrusaTransformOptions | OrcaTransformOptions | None,
) -> str:
    if settings is None:
        return "{}"
    excluded = set(BaseSlicerSchema.model_fields)
    if isinstance(settings, OrcaTransformOptions):
        excluded.update(
            (
                "allow_multicolor_oneplate",
                "assemble",
                "convert_unit",
                "repetitions",
                "clone_objects",
                "skip_objects",
            )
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
