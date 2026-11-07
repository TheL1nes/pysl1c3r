from slicer_engine.schemas.engines.prusa_slicer import PSSLASlicerSettings

from ..common import PSCommonProjectExporter
from .model_validator import PSSLAModelValidator

__all__ = ["PSSLAProjectExporter"]


class PSSLAProjectExporter(
    PSCommonProjectExporter[PSSLASlicerSettings, PSSLAModelValidator]
):
    pass
