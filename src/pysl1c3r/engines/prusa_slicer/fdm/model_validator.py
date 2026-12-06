from pysl1c3r.engines.common import CommonModelValidator
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSModelInfomation,
)

__all__ = ["PSFDMModelValidator"]


class PSFDMModelValidator(
    CommonModelValidator[PSModelInfomation, PSFDMSlicerSettings]
):
    pass
