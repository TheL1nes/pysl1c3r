from slicer_engine.engines.common import CommonModelValidator
from slicer_engine.schemas.engines.prusa_slicer import (
    PSModelInfomation,
    PSSLASlicerSettings,
)

__all__ = ["PSSLAModelValidator"]


class PSSLAModelValidator(
    CommonModelValidator[PSModelInfomation, PSSLASlicerSettings]
):
    pass
