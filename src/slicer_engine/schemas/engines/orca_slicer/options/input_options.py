from pydantic import DirectoryPath, Field, FilePath

from slicer_engine.core import BaseOrcaSlicerSchema

__all__ = ["InputOptions"]


class InputOptions(BaseOrcaSlicerSchema):
    params_priority_: int = 2

    load_asseble_list: FilePath | None = Field(
        default=None,
        description="Load assemble object list from a configuration file.",
    )

    load_custom_gcodes: FilePath | None = Field(
        default=None,
        description="Load custom G-code definitions from a JSON file.",
    )

    load_filament_ids: list[int] | None = Field(
        default=None,
        min_length=1,
        description='Load filament IDs for each object, e.g. "1,2,3,1".',
    )

    load_filaments: list[FilePath] | None = Field(
        default=None,
        min_length=1,
        description="Load filament settings from the specified file list.",
    )

    load_settings: list[FilePath] | None = Field(
        default=None,
        min_length=1,
        description="Load process or machine settings from the specified files.",
    )

    outputdir: DirectoryPath | None = Field(
        default=None, description="Output directory for exported files."
    )

    uptodate_filaments: list[FilePath] | None = Field(
        default=None,
        min_length=1,
        description="Load up-to-date filament settings from the specified files.",
    )

    uptodate_settings: list[FilePath] | None = Field(
        default=None,
        min_length=1,
        description="Load up-to-date process or machine settings from the specified files.",
    )

    load_defaultfile: bool = Field(
        default=True,
        description="Load the first filament as default for objects without assigned filaments.",
    )

    load_slicedata: DirectoryPath | None = Field(
        default=None, description="Load cached slicing data from a directory."
    )

    downward_check: bool | list[FilePath] | None = Field(
        default=None,
        min_length=1,
        description=(
            "Check whether the current machine is downward compatible with machines "
            "specified in a list of machine JSON files."
        ),
    )

    downward_settings: list[FilePath] | None = Field(
        default=None,
        min_length=1,
        description="Machine settings list that needs to undergo downward compatibility checking.",
    )
