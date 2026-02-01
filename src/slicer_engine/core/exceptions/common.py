from typing import Any, ClassVar

__all__ = ["BaseSlicerError", "Export3MFError"]


class BaseSlicerError(Exception):
    comment: ClassVar[str] = ""

    def __init__(
        self,
        status_code: int | None,
        detail: str | None,
        slicer_steps: Any,
        slicer_warnings: Any,
        *args: object,
    ) -> None:
        super().__init__(
            status_code, detail, slicer_steps, slicer_warnings, *args
        )
        self.status_code = status_code
        self.detail = detail
        self.slicer_steps = slicer_steps
        self.slicer_warnings = slicer_warnings

    def __str__(self):
        return f"Exception from Slicer (status_code={self.status_code}) ({self.slicer_steps}) ({self.slicer_warnings}): {self.detail}"


class Export3MFError(BaseSlicerError):
    comment = "All objects are outside of the print volume."
