import os
import tomllib
from pathlib import Path

from slicer_engine.core import PATH_TO_PRUSA_SLICER_FDM_DATADIR
from slicer_engine.engines.base import BaseModelInfo
from slicer_engine.schemas.engines.prusa_slicer import (
    ActionsOptions,
    OtherOptions,
    PSModelInfomation,
    PSSlicerSettings,
)
from slicer_engine.utils import generate_cli_args_for_slicer, run_exec

__all__ = ["PSModelInfo"]


class PSModelInfo(BaseModelInfo[PSSlicerSettings, PSModelInfomation]):
    async def info(self, *files: Path) -> list[PSModelInfomation]:
        info_status_code, info_stdout, info_stderr = await run_exec(
            self.slicer_settings.slicer_path.as_posix(),
            *generate_cli_args_for_slicer(
                ActionsOptions(info=True),
                OtherOptions(
                    datadir=Path(
                        PATH_TO_PRUSA_SLICER_FDM_DATADIR,
                    ),
                ),
                *files,
            ),
        )
        if info_status_code != 0:
            raise Exception(
                f"Error in getting information about files {files}: {info_stderr}"
            )

        raw_toml_with_warnings = (
            info_stdout.replace("[", '["')
            .replace("]", '"]')
            .replace("yes", "true")
            .replace("no", "false")
        )
        file_warnings = raw_toml_with_warnings.split('["')[0] or None
        toml_data = tomllib.loads(
            raw_toml_with_warnings.removeprefix(file_warnings)
            if file_warnings
            else raw_toml_with_warnings
        )
        return [
            PSModelInfomation(
                filename=file.name,
                file_path=Path(os.path.abspath(file)),
                **toml_data[ps_model_info_key],
                warnings=file_warnings,
            )
            for file, ps_model_info_key in zip(
                files, toml_data.keys(), strict=True
            )
        ]
