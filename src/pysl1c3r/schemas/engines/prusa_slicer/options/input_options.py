from itertools import chain
from typing import Any

from pydantic import FilePath

from pysl1c3r.core import BasePrusaSlicerSchema
from pysl1c3r.core.types.catalog_profiles import (
    PrusaMaterialProfile,
    PrusaPrinterProfile,
    PrusaProcessProfile,
)

__all__ = ["InputOptions"]


class InputOptions(BasePrusaSlicerSchema):
    params_priority_: int = 1

    # --load ABCD
    # Load configuration from the specified file.
    # Can be used multiple times to load options from multiple files.
    load: list[FilePath] | None = None

    # --material-profile ABCD
    # Name(s) of the material preset(s) used for slicing.
    # Could be filaments or sla_material preset names depending on printer technology.
    material_profile: PrusaMaterialProfile | None = None

    # --print-profile ABCD
    # Name of the print preset used for slicing.
    print_profile: PrusaProcessProfile | None = None

    # --printer-profile ABCD
    # Name of the printer preset used for slicing.
    printer_profile: PrusaPrinterProfile | None = None

    # Note: To load configuration from profiles, you need to set a whole batch of presets.

    def _convert_option_value_by_type(
        self, field_name: str, value: Any
    ) -> list[str]:
        if field_name == "load" and isinstance(value, list):
            return list(chain(*(["--load", x.as_posix()] for x in value)))
        elif field_name == "material_profile" and isinstance(value, list):
            return list(chain(*[("--material-profile", x) for x in value]))
        return super()._convert_option_value_by_type(field_name, value)
