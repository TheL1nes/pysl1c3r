from typing import Any

from .common import BaseSlicerError

__all__ = [
    "MAP_ORCA_SLICER_ERROR",
    "BuildVolumeExceededError",
    "InvalidOrcaOptionValueError",
    "LayerHeightExceedsNozzleError",
    "NoExtrusionsError",
    "OrcaSlicerConfigError",
    "OrcaSlicerError",
    "OrcaSlicerOptionScopeError",
    "OrcaSlicerValidationError",
    "RelativeExtruderAddressingError",
    "SpiralModeNotApplicableError",
    "UnknownOrcaOptionError",
]


class OrcaSlicerError(BaseSlicerError):
    """Generic error from Orca Slicer for unrecognized errors."""


# The strings below are copied verbatim from ``Print::validate`` in
# ``src/libslic3r/Print.cpp`` at the pinned OrcaSlicer tag. They are matched
# against stderr with ``startswith``, since upstream prints the validation
# message raw and un-prefixed.


class NoExtrusionsError(OrcaSlicerError):
    """The settings produce no extrusions at all."""

    comment = "No extrusions under current settings."


class BuildVolumeExceededError(OrcaSlicerError):
    """The model does not fit the printer's build volume."""

    comment = "The object"


class LayerHeightExceedsNozzleError(OrcaSlicerError):
    """Layer height is larger than the nozzle can extrude."""

    comment = "Layer height cannot exceed nozzle diameter."


class RelativeExtruderAddressingError(OrcaSlicerError):
    """The prime tower requires relative extruder addressing."""

    comment = (
        "The Wipe Tower is currently only supported with the relative "
        "extruder addressing (use_relative_e_distances=1)."
    )


class SpiralModeNotApplicableError(OrcaSlicerError):
    """Spiral vase mode cannot be applied to this job."""

    comment = (
        'Please select "By object" print sequence to print multiple objects '
        "in spiral vase mode."
    )


#: ``{upstream message prefix: exception type}``.
MAP_ORCA_SLICER_ERROR: dict[str, type[BaseSlicerError]] = {
    error.comment: error
    for error in (
        NoExtrusionsError,
        LayerHeightExceedsNozzleError,
        RelativeExtruderAddressingError,
        SpiralModeNotApplicableError,
        BuildVolumeExceededError,
    )
}


class OrcaSlicerConfigError(OrcaSlicerError):
    """A configuration problem detected before OrcaSlicer is invoked.

    These are raised by the pre-flight checks that compare settings against the
    generated configuration definition. Catching them early matters because
    OrcaSlicer itself does not report bad option names at all: unknown keys are
    dropped silently and the slice succeeds with default values.
    """

    def __init__(
        self,
        detail: str,
        *,
        option: str | None = None,
        status_code: int | None = None,
        slicer_steps: Any = None,
        slicer_warnings: Any = None,
    ) -> None:
        super().__init__(
            status_code, detail, slicer_steps or [], slicer_warnings or {}
        )
        self.option = option

    def __str__(self) -> str:
        prefix = f"{self.option}: " if self.option else ""
        return f"{prefix}{self.detail}"


class UnknownOrcaOptionError(OrcaSlicerConfigError):
    """The option does not exist in this OrcaSlicer version."""


class OrcaSlicerOptionScopeError(OrcaSlicerConfigError):
    """The option exists but belongs in a different preset file.

    Writing a machine option into the process JSON (or vice versa) has no
    effect, so this is reported rather than silently accepted.
    """


class InvalidOrcaOptionValueError(OrcaSlicerConfigError):
    """The value is outside the range or enum OrcaSlicer accepts."""


class OrcaSlicerValidationError(OrcaSlicerConfigError):
    """A cross-field rule from ``Slic3r::validate`` failed."""

    def __init__(
        self,
        detail: str,
        *,
        issues: dict[str, str] | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(detail, **kwargs)
        self.issues = issues or {}
