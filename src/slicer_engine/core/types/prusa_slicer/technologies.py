from enum import StrEnum

__all__ = ["PrusaSlicerTechnology"]


class PrusaSlicerTechnology(StrEnum):
    """A printer technology, and the configuration a slice of it accepts.

    ``finalize_print_config`` builds either a ``FullPrintConfig`` or an
    ``SLAFullPrintConfig`` and drops everything outside it, so an option of the
    wrong technology is silently ignored rather than refused. The names are the
    C++ class names, which is how the generated registry records membership.
    """

    FFF = "FullPrintConfig"
    SLA = "SLAFullPrintConfig"
