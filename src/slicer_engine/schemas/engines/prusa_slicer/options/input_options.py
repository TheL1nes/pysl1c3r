from pydantic import FilePath

from slicer_engine.core import BasePrusaSlicerSchema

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
    material_profile: list[FilePath] | None = None

    # --print-profile ABCD
    # Name of the print preset used for slicing.
    print_profile: str | None = None

    # --printer-profile ABCD
    # Name of the printer preset used for slicing.
    printer_profile: str | None = None

    # Note: To load configuration from profiles, you need to set a whole batch of presets.
