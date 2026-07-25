from enum import Enum

__all__ = ["ArchEnum", "OSFamilyEnum"]


class OSFamilyEnum(str, Enum):
    LINUX = "linux"
    MACOS = "macos"
    WINDOWS = "windows"


class ArchEnum(str, Enum):
    X86_64 = "x86_64"
    ARM64 = "arm64"
    UNKNOWN = "unknown"
