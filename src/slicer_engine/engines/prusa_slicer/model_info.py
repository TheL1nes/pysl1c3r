import os
import tomllib
from pathlib import Path
from tempfile import gettempdir

from slicer_engine.engines.base import BaseModelInfo
from slicer_engine.schemas.engines.prusa_slicer import (
    ActionsOptions,
    OtherOptions,
    PSModelInfomation,
    PSSlicerSettings,
)
from slicer_engine.utils import generate_cli_args_for_prusa_slicer, run_exec

__all__ = ["PSModelInfo"]


class PSModelInfo(BaseModelInfo[PSSlicerSettings, PSModelInfomation]):
    async def info(self, *files: Path) -> list[PSModelInfomation]:
        info_status_code, info_stdout, info_stderr = await run_exec(
            self.slicer_settings.slicer_path.as_posix(),
            *generate_cli_args_for_prusa_slicer(
                ActionsOptions(info=True),
                OtherOptions(
                    datadir=Path(gettempdir()),
                ),
                *files,
            ),
        )
        if info_status_code != 0:
            raise Exception(
                f"Error in getting information about files {files}: {info_stderr}"
            )

        toml_data = tomllib.loads(
            info_stdout.replace("[", '["')
            .replace("]", '"]')
            .replace("yes", "true")
            .replace("no", "false")
        )
        return [
            PSModelInfomation(
                filename=file.name,
                file_path=Path(os.path.abspath(file)),
                **toml_data[file.name],
            )
            for file in files
        ]
