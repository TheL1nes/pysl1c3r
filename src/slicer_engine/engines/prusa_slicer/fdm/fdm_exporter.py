from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
)

from ..common import (
    PSCommonProjectExporter,
)

__all__ = ["PSFDMProjectExporter"]


class PSFDMProjectExporter(PSCommonProjectExporter[PSFDMSlicerSettings]):
    """
    Project exporter for PrusaSlicer FDM that exports models to 3MF format.
    """
