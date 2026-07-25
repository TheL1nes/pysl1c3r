"""The diagnostics a user actually sees when no slicer can be found."""

import re

import pytest

from slicer_engine.core import (
    SLICER_ENV_VARS,
    SLICER_SETTINGS_HINTS,
    SLICER_SPECS,
    UNSUPPORTED_SLICER_PLATFORMS,
    ArchEnum,
    BaseSlicerError,
    OSFamilyEnum,
    SlicerKindEnum,
    SlicerNotFoundError,
    UnsupportedPlatformError,
)
from slicer_engine.utils import iter_slicer_candidates


def build_error(
    kind: SlicerKindEnum, os_family: OSFamilyEnum, version: str = "v2.3.1"
) -> SlicerNotFoundError:
    # Env var and hint come from the production tables, not hand-written here:
    # a test that supplies its own expected answer proves nothing.
    return SlicerNotFoundError(
        kind=kind,
        os_family=os_family,
        arch=ArchEnum.ARM64,
        spec=SLICER_SPECS[(kind, os_family)],
        trace=[("$SOME_VAR", "not set"), ("/Applications/X", "missing")],
        env_var=SLICER_ENV_VARS[kind][0],
        settings_hint=SLICER_SETTINGS_HINTS[kind],
        version=version,
    )


def test_not_found_is_a_slicer_error_with_404():
    error = build_error(SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.MACOS)
    assert isinstance(error, BaseSlicerError)
    assert error.status_code == 404


def test_unsupported_platform_is_501():
    error = UnsupportedPlatformError(
        kind=SlicerKindEnum.ORCA_SLICER,
        os_family=OSFamilyEnum.WINDOWS,
        reason="because",
    )
    assert error.status_code == 501


def test_message_does_not_fall_back_to_the_generic_slicer_rendering():
    """BaseSlicerError.__str__ talks about exit codes, which makes no sense."""
    message = str(build_error(SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.MACOS))
    assert "Exception from Slicer" not in message
    assert message.startswith("OrcaSlicer was not found")


def test_message_lists_where_we_looked():
    message = str(build_error(SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.MACOS))
    assert "Searched:" in message
    assert "$SOME_VAR" in message
    assert "not set" in message
    assert "/Applications/X" in message


def test_message_names_the_env_var_and_download_page():
    message = str(build_error(SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.MACOS))
    assert "SLICER_ENGINE_ORCA_SLICER_PATH" in message
    assert "github.com/OrcaSlicer/OrcaSlicer/releases" in message


def test_version_placeholder_is_substituted():
    message = str(
        build_error(SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.MACOS, "v2.3.1")
    )
    assert "<version>" not in message
    assert "v2.3.1" in message


def test_windows_message_calls_out_the_console_executable():
    message = str(
        build_error(SlicerKindEnum.PRUSA_SLICER, OSFamilyEnum.WINDOWS, "2.9.4")
    )
    assert "prusa-slicer-console.exe" in message
    assert "no output" in message


def test_orca_on_windows_explains_itself_rather_than_saying_not_found():
    reason = UNSUPPORTED_SLICER_PLATFORMS[
        (SlicerKindEnum.ORCA_SLICER, OSFamilyEnum.WINDOWS)
    ]
    message = str(
        UnsupportedPlatformError(
            kind=SlicerKindEnum.ORCA_SLICER,
            os_family=OSFamilyEnum.WINDOWS,
            reason=reason,
        )
    )
    assert "AttachConsole" in message
    assert "PrusaSlicer works on Windows today" in message


@pytest.mark.parametrize("kind", list(SlicerKindEnum))
def test_suggested_env_var_is_one_discovery_actually_reads(
    kind: SlicerKindEnum,
):
    """Closes the loop: the message would otherwise be free to name anything."""
    var = SLICER_ENV_VARS[kind][0]
    os_family = OSFamilyEnum.MACOS
    marker = "/probe-marker"
    found = [
        c.source
        for c in iter_slicer_candidates(
            kind,
            version="1.0.0",
            os_family=os_family,
            env={"HOME": "/home/dev", var: marker},
        )
        if c.path is not None and marker in str(c.path)
    ]
    assert found, f"{var} is advertised but never read by discovery"


@pytest.mark.parametrize("kind", list(SlicerKindEnum))
def test_settings_hint_references_symbols_that_exist(kind: SlicerKindEnum):
    """The hint is Python source held as data; nothing else keeps it honest."""
    import pathlib

    import slicer_engine
    import slicer_engine.schemas.engines.orca_slicer as orca_schemas
    import slicer_engine.schemas.engines.prusa_slicer as prusa_schemas

    namespaces = (slicer_engine, orca_schemas, prusa_schemas, pathlib)
    for symbol in re.findall(r"\b([A-Z]\w+)\(", SLICER_SETTINGS_HINTS[kind]):
        assert any(hasattr(ns, symbol) for ns in namespaces), (
            f"{symbol!r} in SLICER_SETTINGS_HINTS[{kind.name}] does not exist"
        )


@pytest.mark.parametrize(
    ("os_family", "expected"),
    [
        (OSFamilyEnum.LINUX, "Linux"),
        (OSFamilyEnum.MACOS, "macOS"),
        (OSFamilyEnum.WINDOWS, "Windows"),
    ],
)
def test_os_names_render_readably(os_family: OSFamilyEnum, expected: str):
    """Not the raw enum value: "macos" and "windows" read as typos."""
    message = str(
        UnsupportedPlatformError(os_family=os_family, reason="whatever")
    )
    assert expected in message
