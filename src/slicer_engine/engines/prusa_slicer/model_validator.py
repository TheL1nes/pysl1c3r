from slicer_engine.engines.common import CommonModelValidator
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSModelInfomation,
    PSSLASlicerSettings,
)

__all__ = ["PSSLAModelValidator", "PSSLAModelValidator"]


class PSFDMModelValidator(
    CommonModelValidator[PSModelInfomation, PSFDMSlicerSettings]
):
    pass


class PSSLAModelValidator(
    CommonModelValidator[PSModelInfomation, PSSLASlicerSettings]
):
    pass
