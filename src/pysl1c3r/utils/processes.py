import os
from pathlib import Path

from pysl1c3r.core.schema.mixin import BaseSlicerSchema

__all__ = ["generate_cli_args_for_slicer"]


def generate_cli_args_for_slicer(*args: BaseSlicerSchema | Path) -> list[str]:
    options = list(x for x in args if isinstance(x, BaseSlicerSchema))
    files = list(x for x in args if isinstance(x, Path))
    exists_files = list(
        os.path.abspath(x.as_posix()) for x in files if x.is_file()
    )
    if len(exists_files) != len(files):
        raise Exception(
            f"Not exists some files: {[x for x in files if not x.is_file()]}"
        )

    sorted_options = sorted(
        options, key=lambda x: x.params_priority_, reverse=False
    )
    list_of_args: list[str] = []

    for option in sorted_options:
        list_of_args.extend(option.convert_to_cli_args())

    return list_of_args + exists_files
