import re
import tomllib
from pathlib import Path
from uuid import uuid4

from pydantic.types import FilePath
from pydantic.validate_call_decorator import validate_call

from slicer_engine.core import (
    ORCA_SLICER_DATADIR_PATH,
    ORCA_SLICER_NON_FATAL_STDERR_PATTERNS,
    REGEX_ORCA_SLICER_LOG_INFO,
    REGEX_TOML_LABEL_KEY,
)
from slicer_engine.engines.base import BaseModelInfo
from slicer_engine.schemas.engines.orca_slicer import (
    ActionsOptions,
    OrcaSlicerModelInfomation,
    OrcaSlicerSlicerSettingsType,
    OtherOptions,
)
from slicer_engine.utils import (
    found_the_bast_match,
    generate_cli_args_for_slicer,
    run_exec,
    temporary_directory,
)

__all__ = ["OrcaSlicerModelInfo"]


def _strip_non_fatal_stderr(stderr: str) -> str:
    remaining = [
        line
        for line in stderr.splitlines()
        if line.strip()
        and not any(
            pattern in line for pattern in ORCA_SLICER_NON_FATAL_STDERR_PATTERNS
        )
    ]
    return "\n".join(remaining).strip()


class OrcaSlicerModelInfo(
    BaseModelInfo[OrcaSlicerSlicerSettingsType, OrcaSlicerModelInfomation]
):
    @validate_call
    async def info(self, *files: FilePath) -> list[OrcaSlicerModelInfomation]:
        files = tuple(set(files))
        async with temporary_directory() as tmpdir:
            status_code, stdout, stderr = await run_exec(
                self.slicer_settings.slicer_path,
                *generate_cli_args_for_slicer(
                    ActionsOptions(info=True),
                    OtherOptions(
                        datadir=Path(ORCA_SLICER_DATADIR_PATH), debug=0
                    ),
                    *files,
                ),
                cwd=tmpdir,
            )
        stdout = re.sub(
            REGEX_ORCA_SLICER_LOG_INFO, "", stdout, flags=re.MULTILINE
        )

        fatal_stderr = _strip_non_fatal_stderr(stderr)
        if status_code != 0 or fatal_stderr:
            raise Exception(
                f"Error in getting information about files {files}: {stderr}"
            )

        raw_toml_with_warnings = stdout.replace("[", '["').replace("]", '"]')
        # Replace "yes" and "no" only when they are standalone TOML values
        raw_toml_with_warnings = re.sub(
            r"= yes\b", "= true", raw_toml_with_warnings
        )
        raw_toml_with_warnings = re.sub(
            r"= no\b", "= false", raw_toml_with_warnings
        )
        file_warnings = raw_toml_with_warnings.split('["')[0].strip() or None
        stdout = (
            (
                raw_toml_with_warnings.removeprefix(file_warnings)
                if file_warnings
                else raw_toml_with_warnings
            )
            .strip()
            .split("\n")
        )
        map_label_to_filename: dict[str, str] = {}
        map_filename_to_path: dict[str, Path] = {x.name: x for x in files}
        for i, line in enumerate(stdout):
            if regex_result := re.findall(REGEX_TOML_LABEL_KEY, line):
                filename, *_ = regex_result
                if (
                    filename not in map_filename_to_path
                    and len(map_filename_to_path) > 1
                ):
                    found_filename = found_the_bast_match(
                        filename, map_filename_to_path.keys()
                    )
                    if found_filename is None:
                        raise ValueError(
                            f"Filename {filename} not found in provided files {files}"
                        )
                    filename = found_filename
                elif filename not in map_filename_to_path:
                    filename = next(iter(map_filename_to_path.keys()))
                new_label = f"{uuid4().hex}__{filename}"
                map_label_to_filename.update({new_label: filename})
                stdout[i] = f'["{new_label}"]'

        toml_data = tomllib.loads("\n".join(stdout))
        return [
            OrcaSlicerModelInfomation(
                filename=map_label_to_filename[label],
                file_path=map_filename_to_path[map_label_to_filename[label]],
                **part_data,
                warnings=file_warnings,
            )
            for label, part_data in toml_data.items()
        ]
