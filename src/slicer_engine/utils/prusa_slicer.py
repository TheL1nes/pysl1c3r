import os
from pathlib import Path

from slicer_engine.core import BasePrusaSlicerSchema

__all__ = ["generate_cli_args_for_prusa_slicer"]


def generate_cli_args_for_prusa_slicer(*args: BasePrusaSlicerSchema | Path):
    options = list(x for x in args if isinstance(x, BasePrusaSlicerSchema))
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
        for field_name in option.model_fields_set:
            value = getattr(option, field_name)
            if isinstance(value, str):
                list_of_args.append(
                    f'--{field_name.replace("_", "-")}="{value}"'
                )
            elif value is True:
                list_of_args.append(f"--{field_name.replace('_', '-')}")
            elif isinstance(value, int | float):
                list_of_args.append(f"--{field_name.replace('_', '-')}={value}")

    return list_of_args + exists_files
