"""Build a slicer's option registry and models from its C++ sources.

uv run python -m tools.slicer_config_def --slicer orca --src ../OrcaSlicer
uv run python -m tools.slicer_config_def --slicer orca --check
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .codegen import collect_enum_types, render_enum_types, render_module
from .cpp import SourceTree, strip_comments, strip_disabled_regions
from .dialects import DIALECTS, Dialect
from .parse import (
    parse_cli_errors,
    parse_constants,
    parse_enum_maps,
    parse_exit_codes,
    parse_handle_legacy,
    parse_options,
    parse_scopes,
    scopes_for,
)
from .registry import Registry


def build_registry(dialect: Dialect, repo: Path, rev: str) -> Registry:
    """Parse one revision of one slicer into a :class:`Registry`."""
    source = SourceTree(
        repo=repo, rev=rev, version_variable=dialect.version_variable
    )
    raw = {
        path.rsplit("/", 1)[-1]: source.read(path)
        for path in dialect.source_files
    }
    clean = {
        name: strip_comments(strip_disabled_regions(text))
        for name, text in raw.items()
    }

    enums, enum_warnings = parse_enum_maps(clean["PrintConfig.cpp"])
    constants = parse_constants(
        *(
            clean[name]
            for name in ("PrintConfig.cpp", "PrintConfig.hpp", "Config.hpp")
        )
    )
    context = dialect.prepare(clean)
    options, option_warnings = parse_options(
        clean["PrintConfig.cpp"], enums, constants, dialect, context
    )
    scopes, scope_warnings = parse_scopes(clean, dialect)
    scopes.update(dialect.extra_scopes(clean))
    legacy, legacy_warnings = parse_handle_legacy(
        clean["PrintConfig.cpp"], dialect.legacy_ignore_identifier
    )

    finalize_warnings = dialect.finalize(clean["PrintConfig.cpp"], options)

    for option in options.values():
        option.scopes = scopes_for(option.key, scopes)

    exit_codes = (
        parse_exit_codes(raw[dialect.exit_codes_file])
        if dialect.exit_codes_file
        else {}
    )
    registry = Registry(
        version=source.version,
        tag=rev,
        commit=source.commit,
        options=options,
        enums=enums.values,
        scopes=scopes,
        constants=constants,
        exit_codes=exit_codes,
        exit_code_messages=(
            parse_cli_errors(raw[dialect.exit_messages_file], exit_codes)
            if dialect.exit_messages_file
            else {}
        ),
        legacy=legacy.to_json(),
        warnings=(
            enum_warnings
            + option_warnings
            + scope_warnings
            + legacy_warnings
            + finalize_warnings
        ),
    )
    registry.warnings.extend(_audit(registry, dialect))
    return registry


def _audit(registry: Registry, dialect: Dialect) -> list[str]:
    """Report anything a consumer of the registry should not silently trust."""
    problems: list[str] = []
    for key, option in sorted(registry.options.items()):
        if option.owner not in dialect.print_config_owners:
            continue
        if option.value_kind == "enum" and not option.enum_keys:
            problems.append(f"{key}: enum with no resolved key map")
        if option.default is None and option.default_raw is None:
            problems.append(f"{key}: no default value found")
        if not option.scopes:
            problems.append(f"{key}: not in any preset key list")
    return problems


def render_all(dialect: Dialect, registry: Registry) -> dict[Path, str]:
    """Every file this dialect generates, as ``{path: contents}``."""
    rendered = {
        dialect.registry_dir / f"{registry.version}.json": json.dumps(
            registry.to_json(), separators=(",", ":")
        )
        + "\n",
        dialect.types_file: render_enum_types(registry, dialect),
    }
    for spec in dialect.models:
        rendered[dialect.models_dir / f"{spec.module}.py"] = render_module(
            spec, registry, dialect
        )
    return {
        path: _formatted(source, path) if path.suffix == ".py" else source
        for path, source in rendered.items()
    }


def _formatted(source: str, path: Path) -> str:
    """Run the repo's own formatter over generated source.

    Without this the committed files differ from what the generator emits the
    moment anyone runs ``ruff``, which would make ``--check`` report staleness
    forever and stop being a usable gate.
    """
    for command in (
        (
            "ruff",
            "check",
            "--fix",
            "--quiet",
            "--stdin-filename",
            str(path),
            "-",
        ),
        ("ruff", "format", "--quiet", "--stdin-filename", str(path), "-"),
    ):
        result = subprocess.run(
            command, input=source, capture_output=True, text=True, check=False
        )
        if result.returncode not in (0, 1):
            raise RuntimeError(
                f"{command[1]} failed for {path}: {result.stderr}"
            )
        source = result.stdout
    return source


def _report(message: str) -> None:
    print(message, file=sys.stderr)  # noqa: T201 - developer tool


def _write(rendered: dict[Path, str]) -> None:
    for path, contents in rendered.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(contents)
        _report(f"  wrote {path}")


def _check(rendered: dict[Path, str]) -> int:
    """Report files whose committed contents differ from what we would write."""
    stale = [
        path
        for path, contents in rendered.items()
        if not path.is_file() or path.read_text() != contents
    ]
    for path in stale:
        _report(f"  STALE {path}")
    if stale:
        _report(f"{len(stale)} file(s) differ; re-run without --check")
    else:
        _report("all generated files are up to date")
    return 1 if stale else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="slicer_config_def",
        description="Extract a slicer's config definition from its sources.",
    )
    parser.add_argument("--slicer", choices=sorted(DIALECTS), required=True)
    parser.add_argument(
        "--src",
        type=Path,
        help="path to the slicer's git checkout (default: ../<name>)",
    )
    parser.add_argument(
        "--tag",
        help="git revision to read; must match the bundled AppImage",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="report whether the committed files are up to date, write nothing",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit non-zero if the parser reported any warning",
    )
    args = parser.parse_args(argv)

    dialect = DIALECTS[args.slicer]
    repo = (args.src or Path("..") / dialect.display_name).resolve()
    registry = build_registry(dialect, repo, args.tag or dialect.default_tag)

    _report(
        f"{dialect.display_name} {registry.version}: {len(registry.options)} "
        f"options, {len(registry.enums)} enums, "
        f"{len(registry.exit_codes)} exit codes"
    )
    aliases, _ = collect_enum_types(registry, dialect)
    _report(
        f"  {len(aliases)} option value types, {len(dialect.models)} models"
    )
    for warning in registry.warnings:
        _report(f"  warning: {warning}")

    rendered = render_all(dialect, registry)
    if args.check:
        return _check(rendered)
    _write(rendered)
    return 1 if args.strict and registry.warnings else 0


if __name__ == "__main__":
    raise SystemExit(main())
