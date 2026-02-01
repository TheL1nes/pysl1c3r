from slicer_engine.engines.common import CommonModelValidator
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSModelInfomation,
)

__all__ = ["PSFDMModelValidator"]


class PSFDMModelValidator(
    CommonModelValidator[PSModelInfomation, PSFDMSlicerSettings]
):
    pass
