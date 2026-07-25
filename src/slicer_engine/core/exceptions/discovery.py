from collections.abc import Sequence

from slicer_engine.core.types.platform_info import ArchEnum, OSFamilyEnum
from slicer_engine.core.types.slicers import SlicerKindEnum

from .common import BaseSlicerError

__all__ = ["SlicerNotFoundError", "UnsupportedPlatformError"]


def _rebuild_discovery_error(cls, state):
    error = cls.__new__(cls)
    error.__dict__.update(state)
    BaseSlicerError.__init__(
        error,
        state.get("status_code"),
        state.get("detail"),
        state.get("slicer_steps"),
        state.get("slicer_warnings"),
    )
    return error


class _DiscoveryError(BaseSlicerError):
    """Failures that happen before any slicer process starts.

    BaseSlicerError.__str__ renders the slicer's exit code and parsed
    steps/warnings, none of which exist here — hence the HTTP-ish status codes
    (mapped straight onto responses downstream) and the custom __str__.
    """

    def __str__(self) -> str:
        return self.detail or self.__class__.__name__

    def __reduce__(self):
        # BaseSlicerError puts four positional args on self.args, but these
        # subclasses are keyword-only, so the default unpickling path raises
        # TypeError and hides the real error at a process boundary.
        return (_rebuild_discovery_error, (type(self), self.__dict__))


class UnsupportedPlatformError(_DiscoveryError):
    def __init__(
        self,
        *,
        reason: str,
        os_family: OSFamilyEnum | None = None,
        arch: ArchEnum | None = None,
        kind: SlicerKindEnum | None = None,
    ) -> None:
        self.os_family, self.arch, self.kind = os_family, arch, kind
        subject = f"{kind.value} " if kind else ""
        where = os_family.value if os_family else "this system"
        super().__init__(
            501,
            f"{subject}is not supported on {where}.\n\n{reason}",
            None,
            None,
        )


class SlicerNotFoundError(_DiscoveryError):
    def __init__(
        self,
        *,
        kind: SlicerKindEnum,
        os_family: OSFamilyEnum,
        arch: ArchEnum,
        checked: Sequence[str] = (),
        env_var: str = "",
        install_hint: str = "",
    ) -> None:
        self.kind, self.os_family, self.arch = kind, os_family, arch
        self.checked = tuple(checked)
        lines = [
            f"{kind.value} was not found ({os_family.value}/{arch.value}). "
            "slicer-engine only downloads a slicer on Linux x86_64."
        ]
        if install_hint:
            lines.append(install_hint)
        if env_var:
            lines.append(
                f"Set {env_var} to the executable, its directory, "
                "or a .app bundle."
            )
        if checked:
            lines.append("Checked:\n" + "\n".join(f"  {c}" for c in checked))
        super().__init__(404, "\n".join(lines), None, None)
