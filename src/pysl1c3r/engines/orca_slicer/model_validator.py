from pysl1c3r.engines.common import CommonModelValidator
from pysl1c3r.schemas.engines.orca_slicer import (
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
