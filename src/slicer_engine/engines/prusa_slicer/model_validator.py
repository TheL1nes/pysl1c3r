from abc import ABC
from pathlib import Path

from slicer_engine.core import (
    PRUSA_SLICER_ALLOWED_MESH_FILES,
    ModelToSmallError,
)
from slicer_engine.engines.base import BaseModelInfo, BaseModelValidator
from slicer_engine.schemas.engines.prusa_slicer import (
    PSModelInfomation,
    PSSlicerSettings,
)

__all__ = ["BasePSModelValidator", "PSSLAModelValidator", "PSSLAModelValidator"]


class BasePSModelValidator(
    BaseModelValidator[
        BaseModelInfo[PSSlicerSettings, PSModelInfomation], PSSlicerSettings
    ],
    ABC,
):
    async def validate(self, *files: Path) -> None:
        if not files:
            raise ValueError("Not provide files")
        elif not_allowed_files := list(
            filter(
                lambda file: "." + file.name.split(".")[-1]
                not in PRUSA_SLICER_ALLOWED_MESH_FILES,
                files,
            )
        ):
            raise FileExistsError(f"Not allowed files: {not_allowed_files}")
        elif not_exists_files := list(
            filter(
                lambda file: not file.is_file(),
                files,
            )
        ):
            raise FileExistsError(f"Not exists files : {not_exists_files}")

        models_information = await self._model_info.info(*files)
        for model_info in models_information:
            if model_info.volume < 0.1:
                raise ModelToSmallError(
                    None, f"Model {model_info.filename} to small", [], {}
                )


class PSFDMModelValidator(BasePSModelValidator):
    pass


class PSSLAModelValidator(BasePSModelValidator):
    pass
