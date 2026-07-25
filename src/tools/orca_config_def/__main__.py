"""Build the OrcaSlicer option registry and models from the C++ sources.

uv run python -m tools.orca_config_def --orca-src ../OrcaSlicer --tag v2.3.1
"""

import argparse
import json
import sys
from pathlib import Path

from .codegen import (
    GENERATED_MODELS,
    collect_enum_types,
    render_enum_types,
    render_module,
)
from .cpp import OrcaSlicerSources, strip_comments, strip_disabled_regions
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

#: ``ConfigDef`` constructors that build ``print_config_def``. The CLI and
#: placeholder-parser defs live in the same file but are separate objects.
PRINT_CONFIG_OWNERS = frozenset(
    {
        "PrintConfigDef::init_common_params",
        "PrintConfigDef::init_fff_params",
        "PrintConfigDef::init_sla_params",
    }
)

SOURCE_FILES = (
    "src/libslic3r/PrintConfig.cpp",
    "src/libslic3r/PrintConfig.hpp",
    "src/libslic3r/Preset.cpp",
    "src/libslic3r/PresetBundle.cpp",
    "src/libslic3r/Config.hpp",
    "src/libslic3r/Utils.hpp",
    "src/OrcaSlicer.cpp",
)


def build_registry(repo: Path, rev: str) -> Registry:
    """Parse one OrcaSlicer revision into a :class:`Registry`."""
    source = OrcaSlicerSources(repo=repo, rev=rev)
    raw = {path.rsplit("/", 1)[-1]: source.read(path) for path in SOURCE_FILES}
    clean = {
        name: strip_comments(strip_disabled_regions(text))
        for name, text in raw.items()
    }

    warnings: list[str] = []
    enums, enum_warnings = parse_enum_maps(clean["PrintConfig.cpp"])
    constants = parse_constants(
        clean["PrintConfig.cpp"], clean["PrintConfig.hpp"], clean["Config.hpp"]
    )
    options, option_warnings = parse_options(
        clean["PrintConfig.cpp"], enums, constants
    )
    scopes, scope_warnings = parse_scopes(clean)
    legacy, legacy_warnings = parse_handle_legacy(clean["PrintConfig.cpp"])
    warnings += (
        enum_warnings + option_warnings + scope_warnings + legacy_warnings
    )

    for option in options.values():
        option.scopes = scopes_for(option.key, scopes)

    exit_codes = parse_exit_codes(raw["Utils.hpp"])
    registry = Registry(
        version=source.version,
        tag=rev,
        commit=source.commit,
        options=options,
        enums=enums.values,
        scopes=scopes,
        constants=constants,
        exit_codes=exit_codes,
        exit_code_messages=parse_cli_errors(raw["OrcaSlicer.cpp"], exit_codes),
        legacy=legacy.to_json(),
        warnings=warnings,
    )
    registry.warnings.extend(_audit(registry))
    return registry


def _audit(registry: Registry) -> list[str]:
    """Report anything a consumer of the registry should not silently trust."""
    problems: list[str] = []
    for key, option in sorted(registry.options.items()):
        if option.owner not in PRINT_CONFIG_OWNERS:
            continue
        if option.value_kind == "enum" and not option.enum_keys:
            problems.append(f"{key}: enum with no resolved key map")
        if option.default is None and option.default_raw is None:
            problems.append(f"{key}: no default value found")
        if not option.scopes:
            problems.append(f"{key}: not in any preset key list")
    return problems


def _report(message: str) -> None:
    print(message, file=sys.stderr)  # noqa: T201 - developer tool


def _write_enum_types(path: Path, registry: Registry) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_enum_types(registry))
    aliases, _ = collect_enum_types(registry)
    _report(f"{path}: {len(aliases)} option types")


def _write_models(directory: Path, registry: Registry) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for spec in GENERATED_MODELS:
        (directory / f"{spec.module}.py").write_text(
            render_module(spec, registry)
        )
        _report(f"{directory / spec.module}.py: {spec.class_name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="orca_config_def",
        description="Extract the OrcaSlicer config definition into JSON.",
    )
    parser.add_argument(
        "--orca-src",
        type=Path,
        required=True,
        help="path to an OrcaSlicer git checkout",
    )
    parser.add_argument(
        "--tag",
        default="v2.3.1",
        help="git revision to read; must match the bundled AppImage",
    )
    parser.add_argument(
        "--registry-out",
        type=Path,
        default=Path("src/slicer_engine/resources/orca_config_def"),
        help="directory to write <version>.json into",
    )
    parser.add_argument(
        "--models-out",
        type=Path,
        default=Path("src/slicer_engine/schemas/engines/orca_slicer/options"),
        help="directory to write the option models into",
    )
    parser.add_argument(
        "--types-out",
        type=Path,
        default=Path(
            "src/slicer_engine/core/types/orca_slicer/config_options.py"
        ),
        help="file to write the shared option value types into",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="exit non-zero if the parser reported any warning",
    )
    args = parser.parse_args(argv)

    registry = build_registry(args.orca_src.resolve(), args.tag)

    args.registry_out.mkdir(parents=True, exist_ok=True)
    target = args.registry_out / f"{registry.version}.json"
    target.write_text(json.dumps(registry.to_json(), indent=2) + "\n")
    _report(
        f"{target}: {len(registry.options)} options, "
        f"{len(registry.enums)} enums, {len(registry.exit_codes)} exit codes"
    )

    _write_enum_types(args.types_out, registry)
    _write_models(args.models_out, registry)

    for warning in registry.warnings:
        _report(f"  warning: {warning}")
    return 1 if args.strict and registry.warnings else 0


if __name__ == "__main__":
    raise SystemExit(main())
