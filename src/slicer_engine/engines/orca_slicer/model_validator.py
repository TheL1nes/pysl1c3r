from slicer_engine.engines.common import CommonModelValidator
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerModelInfomation,
    OrcaSlicerSlicerSettingsType,
)

__all__ = ["OrcaSlicerModelValidator"]


class OrcaSlicerModelValidator(
    CommonModelValidator[
        OrcaSlicerModelInfomation, OrcaSlicerSlicerSettingsType
    ]
):
    pass
