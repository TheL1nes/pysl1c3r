from slicer_engine.core.schema.mixin import BaseSlicerSchema
from slicer_engine.schemas.engines.orca_slicer.options.transform_options import (
    TransformOptions as OrcaTransformOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.options.transform_options import (
    TransformOptions as PrusaTransformOptions,
)

__all__ = ["native_transforms"]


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
            )
        )
    return settings.model_dump_json(
        exclude_unset=True, exclude_none=True, exclude=excluded
    )
