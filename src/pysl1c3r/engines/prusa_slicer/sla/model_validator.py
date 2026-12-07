from pysl1c3r.engines.common import CommonModelValidator
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSModelInfomation,
    PSSLASlicerSettings,
)

__all__ = ["PSSLAModelValidator"]


class PSSLAModelValidator(
    CommonModelValidator[PSModelInfomation, PSSLASlicerSettings]
):
    pass
