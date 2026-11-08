from slicer_engine.schemas.engines.prusa_slicer import PSFDMSlicerSettings

from ..common import PSCommonProjectExporter
from .model_validator import PSFDMModelValidator

__all__ = ["PSFDMProjectExporter"]


class PSFDMProjectExporter(
    PSCommonProjectExporter[PSFDMSlicerSettings, PSFDMModelValidator]
):
    pass
