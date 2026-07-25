from collections.abc import Sequence

from slicer_engine.core.types.platform_info import ArchEnum, OSFamilyEnum
from slicer_engine.core.types.slicers import SlicerKindEnum, SlicerPlatformSpec

from .common import BaseSlicerError

__all__ = ["SlicerNotFoundError", "UnsupportedPlatformError"]

type SearchTrace = Sequence[tuple[str, str]]

_OS_DISPLAY_NAMES: dict[OSFamilyEnum, str] = {
    OSFamilyEnum.LINUX: "Linux",
    OSFamilyEnum.MACOS: "macOS",
    OSFamilyEnum.WINDOWS: "Windows",
}


def _os_display(os_family: OSFamilyEnum | None) -> str:
    if os_family is None:
        return "this system"
    return _OS_DISPLAY_NAMES.get(os_family, os_family.value)


def _render_trace(trace: SearchTrace) -> str:
    if not trace:
        return ""
    width = max(len(location) for location, _ in trace)
    lines = "\n".join(
        f"  - {location.ljust(width)}  ({status})" for location, status in trace
    )
    return f"\nSearched:\n{lines}"


class _DiscoveryError(BaseSlicerError):
    def __str__(self) -> str:
        return self.detail or self.__class__.__name__


class UnsupportedPlatformError(_DiscoveryError):
    def __init__(
        self,
        *,
        reason: str,
        os_family: OSFamilyEnum | None = None,
        arch: ArchEnum | None = None,
        kind: SlicerKindEnum | None = None,
    ) -> None:
        self.os_family = os_family
        self.arch = arch
        self.kind = kind
        subject = f"{kind.value} " if kind is not None else ""
        platform_desc = _os_display(os_family)
        if arch is not None:
            platform_desc = f"{platform_desc} / {arch.value}"
        super().__init__(
            501,
            f"{subject}is not supported on {platform_desc}.\n\n{reason}",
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
        spec: SlicerPlatformSpec | None = None,
        trace: SearchTrace = (),
        env_var: str = "",
        settings_hint: str = "",
        version: str = "",
    ) -> None:
        self.kind = kind
        self.os_family = os_family
        self.arch = arch
        self.spec = spec
        self.trace = tuple(trace)
        self.env_var = env_var
        self.settings_hint = settings_hint
        self.version = version
        super().__init__(404, self._render(), None, None)

    def _headline(self) -> list[str]:
        return [
            f"{self.kind.value} was not found on this system "
            f"({_os_display(self.os_family)} / {self.arch.value}).",
            "",
            "slicer-engine only downloads a slicer automatically on "
            "Linux x86_64.",
        ]

    def _install_step(self) -> list[str]:
        if self.spec is None or not self.spec.install_hint:
            return []
        hint = self.spec.install_hint
        if self.version:
            hint = hint.replace("<version>", self.version)
        return [
            "",
            f"  1. Install it — {self.spec.install_help_url}",
            f"     {hint}",
        ]

    def _override_step(self) -> list[str]:
        if not self.env_var:
            return []
        return [
            "  2. Or point slicer-engine at an existing install "
            "(a file, a directory, or a macOS .app bundle):",
            f'       export {self.env_var}="/path/to/{self.kind.value}"',
        ]

    def _explicit_step(self) -> list[str]:
        if not self.settings_hint:
            return []
        return ["  3. Or pass it explicitly:", f"       {self.settings_hint}"]

    def _render(self) -> str:
        parts = [
            *self._headline(),
            *self._install_step(),
            *self._override_step(),
            *self._explicit_step(),
        ]
        return "\n".join(parts) + _render_trace(self.trace)
