from slicer_engine.schemas.engines.prusa_slicer import (
    PSSLASlicerSettings,
)

from ..common import PSCommonProjectExporter

__all__ = ["PSSLAProjectExporter"]


class PSSLAProjectExporter(PSCommonProjectExporter[PSSLASlicerSettings]):
    """
    Project exporter for PrusaSlicer SLA that exports models to 3MF and SLA formats.
    """
