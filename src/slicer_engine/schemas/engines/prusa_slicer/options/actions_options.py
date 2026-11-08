from slicer_engine.core import BasePrusaSlicerSchema

__all__ = ["ActionsOptions"]


class ActionsOptions(BasePrusaSlicerSchema):
    estimate: bool = False
    params_priority_: int = 3

    # --export-3mf
    # Export the model(s) as 3MF.
    export_3mf: bool = False

    # --export-gcode, --gcode, -g
    # Slice the model and export toolpaths as G-code.
    export_gcode: bool = False

    # --export-obj
    # Export the model(s) as OBJ.
    export_obj: bool = False

    # --export-sla, --sla
    # Slice the model and export SLA printing layers as PNG.
    export_sla: bool = False

    # --export-stl
    # Export the model(s) as STL.
    export_stl: bool = False

    # --gcodeviewer
    # Visualize an already sliced and saved G-code.
    gcodeviewer: bool = False

    # --info
    # Write information about the model to the console.
    info: bool = False

    # --query-print-filament-profiles
    # Get list of print profiles and filament profiles for the selected 'printer-profile'
    # into JSON. Use 'output' to write JSON into a file, and 'datadir' to specify a config folder.
    query_print_filament_profiles: bool = False

    # --query-printer-models
    # Get list of installed printer models into JSON.
    # Use 'printer-technology' (FFF or SLA) to filter. Default is FFF.
    # Use 'output' to write JSON, and 'datadir' to specify a config folder.
    query_printer_models: bool = False

    # --save ABCD
    # Save configuration to the specified file.
    save: str | None = None

    # --slice, -s
    # Slice the model as FFF or SLA based on printer_technology and export the result.
    slice: bool = False
