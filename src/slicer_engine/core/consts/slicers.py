from slicer_engine.core.types.core import ConstType
from slicer_engine.core.types.platform_info import OSFamilyEnum
from slicer_engine.core.types.slicers import SlicerKindEnum, SlicerPlatformSpec

from .platform_info import (
    ENV_ORCA_SLICER_PATH,
    ENV_ORCA_SLICER_PATH_LEGACY,
    ENV_PRUSA_SLICER_PATH,
    ENV_PRUSA_SLICER_PATH_LEGACY,
)

__all__ = [
    "KNOWN_SLICER_SHA256",
    "LATEST_TESTED_SLICER_VERSIONS",
    "ORCA_SLICER_ASSET_TEMPLATE",
    "ORCA_SLICER_RELEASES_URL",
    "PRUSA_SLICER_ASSET_TEMPLATE",
    "PRUSA_SLICER_RELEASES_URL",
    "SLICER_ENV_VARS",
    "SLICER_SETTINGS_HINTS",
    "SLICER_SPECS",
    "SLICER_VERSION_PATTERNS",
    "SLICER_VERSION_PROBE_ARGS",
    "UNSUPPORTED_SLICER_PLATFORMS",
]

# Used to check that a slicer we merely *found* (rather than downloaded at a
# pinned version) is the one this library parses output for. Both slicers print
# "<Name>-<version>" on the first line of --help.
SLICER_VERSION_PROBE_ARGS: ConstType[tuple[str, ...]] = ("--help",)

SLICER_VERSION_PATTERNS: ConstType[dict[SlicerKindEnum, str]] = {
    SlicerKindEnum.PRUSA_SLICER: r"PrusaSlicer-(\d+\.\d+\.\d+(?:[\w.-]*)?)",
    SlicerKindEnum.ORCA_SLICER: r"OrcaSlicer-(\d+\.\d+\.\d+(?:[\w.-]*)?)",
}

# Preferred name first, legacy fallback second.
SLICER_ENV_VARS: ConstType[dict[SlicerKindEnum, tuple[str, ...]]] = {
    SlicerKindEnum.PRUSA_SLICER: (
        ENV_PRUSA_SLICER_PATH,
        ENV_PRUSA_SLICER_PATH_LEGACY,
    ),
    SlicerKindEnum.ORCA_SLICER: (
        ENV_ORCA_SLICER_PATH,
        ENV_ORCA_SLICER_PATH_LEGACY,
    ),
}

SLICER_SETTINGS_HINTS: ConstType[dict[SlicerKindEnum, str]] = {
    SlicerKindEnum.PRUSA_SLICER: (
        "PrusaSlicerFDM(slicer_settings="
        "PSFDMSlicerSettings(slicer_path=Path(...)))"
    ),
    SlicerKindEnum.ORCA_SLICER: (
        "OrcaSlicer(slicer_settings="
        "OrcaSlicerBBLSlicerSettings(slicer_path=Path(...)))"
    ),
}

# Single source of truth for every slicer version, asset name and release feed.
# core/consts/{prusa,orca}_slicer_repo.py re-export these under their legacy
# names, and the test fixtures derive their filenames from them, so a version
# bump is one edit here.
LATEST_TESTED_SLICER_VERSIONS: ConstType[dict[SlicerKindEnum, str]] = {
    SlicerKindEnum.PRUSA_SLICER: "2.9.4",
    SlicerKindEnum.ORCA_SLICER: "v2.3.1",
}

PRUSA_SLICER_RELEASES_URL: ConstType[str] = (
    "https://api.github.com/repos/gneiss15/PrusaSlicer.AppImage/releases"
)
ORCA_SLICER_RELEASES_URL: ConstType[str] = (
    "https://api.github.com/repos/OrcaSlicer/OrcaSlicer/releases"
)

PRUSA_SLICER_ASSET_TEMPLATE: ConstType[str] = (
    "PrusaSlicer-{version}-x86_64.AppImage"
)
ORCA_SLICER_ASSET_TEMPLATE: ConstType[str] = (
    "OrcaSlicer-{version}-x86_64.AppImage"
)

# Pinned digests of the exact binaries this library is tested against, verified
# against the upstream release assets. The `digest` field returned by the GitHub
# API travels in the same response as `browser_download_url`, so on its own it
# only proves transport integrity. Pinning here means a swapped upstream asset
# is caught, and it lets a cached binary be verified with no network at all.
KNOWN_SLICER_SHA256: ConstType[dict[tuple[SlicerKindEnum, str], str]] = {
    (
        SlicerKindEnum.PRUSA_SLICER,
        LATEST_TESTED_SLICER_VERSIONS[SlicerKindEnum.PRUSA_SLICER],
    ): ("0641e1489eddba9a01b445c931f26cf06d68b589148c1a950e8c3ca561b92567"),
    (
        SlicerKindEnum.ORCA_SLICER,
        LATEST_TESTED_SLICER_VERSIONS[SlicerKindEnum.ORCA_SLICER],
    ): ("f199e5408914efdbbbfa4fd6752cd6ad4727209b488bc47bff9a0da5f053a701"),
}

# (kind, os) combinations that are known-broken rather than merely undiscovered.
# The value is the reason, surfaced verbatim by UnsupportedPlatformError.
UNSUPPORTED_SLICER_PLATFORMS: ConstType[
    dict[tuple[SlicerKindEnum, OSFamilyEnum], str]
] = {
    (SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.WINDOWS): (
        "OrcaSlicer on Windows is a GUI-subsystem binary that calls "
        "AttachConsole(ATTACH_PARENT_PROCESS) and reopens CONOUT$ on startup "
        "(OrcaSlicer PR #9450). That replaces the inherited pipe handle, so "
        "slicer-engine cannot capture the stdout it needs to parse progress "
        "and model info. A separate console executable was declined upstream "
        "(PR #9232). Support is planned once OrcaSlicer >= 2.4.0 can be "
        "required on Windows, where the --logfile flag provides a reliable "
        "alternative. PrusaSlicer works on Windows today."
    ),
}


_PRUSA_HELP_URL = "https://github.com/prusa3d/PrusaSlicer/releases"
_ORCA_HELP_URL = "https://github.com/OrcaSlicer/OrcaSlicer/releases"

SLICER_SPECS: ConstType[
    dict[tuple[SlicerKindEnum, OSFamilyEnum], SlicerPlatformSpec]
] = {
    (SlicerKindEnum.PRUSA_SLICER, OSFamilyEnum.LINUX): SlicerPlatformSpec(
        executable_names=("prusa-slicer", "PrusaSlicer"),
        path_lookup_names=("prusa-slicer", "PrusaSlicer"),
        install_dir_templates=(
            "/usr/bin",
            "/usr/local/bin",
            "/opt/PrusaSlicer",
            "~/.local/bin",
        ),
        sandboxed_dir_templates=(
            "/var/lib/flatpak/exports/bin",
            "~/.local/share/flatpak/exports/bin",
            "/snap/bin",
        ),
        download_asset_template=PRUSA_SLICER_ASSET_TEMPLATE,
        releases_api_url=PRUSA_SLICER_RELEASES_URL,
        install_help_url=_PRUSA_HELP_URL,
        install_hint=(
            "On Linux x86_64 slicer-engine downloads PrusaSlicer for you; if "
            "you are seeing this, the download was disabled or failed."
        ),
    ),
    (SlicerKindEnum.PRUSA_SLICER, OSFamilyEnum.MACOS): SlicerPlatformSpec(
        executable_names=("PrusaSlicer",),
        path_lookup_names=("prusa-slicer", "PrusaSlicer"),
        install_dir_templates=(
            "/Applications",
            "~/Applications",
            "/Applications/Original Prusa Drivers",
        ),
        app_bundle_names=("PrusaSlicer.app",),
        bundle_exec_subdir="Contents/MacOS",
        install_help_url=_PRUSA_HELP_URL,
        install_hint=(
            "Download PrusaSlicer-<version>.dmg and drag PrusaSlicer.app into "
            "/Applications."
        ),
    ),
    (SlicerKindEnum.PRUSA_SLICER, OSFamilyEnum.WINDOWS): SlicerPlatformSpec(
        # prusa-slicer-console.exe MUST come first: prusa-slicer.exe is a
        # GUI-subsystem binary that detaches from the console and writes no
        # stdout/stderr, so slicing against it silently yields no output.
        executable_names=("prusa-slicer-console.exe", "prusa-slicer.exe"),
        path_lookup_names=("prusa-slicer-console", "prusa-slicer"),
        install_dir_templates=(
            r"%ProgramFiles%\Prusa3D\PrusaSlicer",
            r"%ProgramW6432%\Prusa3D\PrusaSlicer",
            r"%ProgramFiles(x86)%\Prusa3D\PrusaSlicer",
            r"%LOCALAPPDATA%\Programs\Prusa3D\PrusaSlicer",
        ),
        install_help_url=_PRUSA_HELP_URL,
        install_hint=(
            "Install PrusaSlicer-<version>-setup.exe, then make sure "
            "slicer-engine uses prusa-slicer-console.exe — the plain "
            "prusa-slicer.exe is a GUI binary that produces no output."
        ),
    ),
    (SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.LINUX): SlicerPlatformSpec(
        executable_names=("orca-slicer", "OrcaSlicer"),
        path_lookup_names=("orca-slicer", "OrcaSlicer"),
        install_dir_templates=(
            "/usr/bin",
            "/usr/local/bin",
            "/opt/OrcaSlicer",
            "~/.local/bin",
        ),
        sandboxed_dir_templates=(
            "/var/lib/flatpak/exports/bin",
            "~/.local/share/flatpak/exports/bin",
            "/snap/bin",
        ),
        download_asset_template=ORCA_SLICER_ASSET_TEMPLATE,
        releases_api_url=ORCA_SLICER_RELEASES_URL,
        install_help_url=_ORCA_HELP_URL,
        install_hint=(
            "On Linux x86_64 slicer-engine downloads OrcaSlicer for you; if "
            "you are seeing this, the download was disabled or failed."
        ),
    ),
    (SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.MACOS): SlicerPlatformSpec(
        executable_names=("OrcaSlicer",),
        path_lookup_names=("orca-slicer", "OrcaSlicer"),
        install_dir_templates=("/Applications", "~/Applications"),
        app_bundle_names=("OrcaSlicer.app",),
        bundle_exec_subdir="Contents/MacOS",
        install_help_url=_ORCA_HELP_URL,
        install_hint=(
            "Download OrcaSlicer_Mac_universal_V<version>.dmg and drag "
            "OrcaSlicer.app into /Applications."
        ),
    ),
}
