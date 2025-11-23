from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["ExtrudersOptions"]


class ExtrudersOptions(BasePrusaSlicerOptions):
    # --bed-temperature-extruder N
    # The extruder which determines bed temperatures. 0 = use first printing extruder for first two layers. (default: 0)
    bed_temperature_extruder: int | None = None

    # --extruder N
    # The extruder to use unless more specific extruder settings are specified. Overrides perimeter and infill extruders, not support. (default: None)
    extruder: int | None = None

    # --infill-extruder N
    # The extruder to use when printing infill. (default: 1)
    infill_extruder: int | None = None

    # --perimeter-extruder N
    # The extruder to use when printing perimeters and brim. First extruder is 1. (default: 1)
    perimeter_extruder: int | None = None

    # --solid-infill-extruder N
    # The extruder to use when printing solid infill. (default: 1)
    solid_infill_extruder: int | None = None

    # --support-material-extruder N
    # The extruder to use when printing support material, raft, and skirt. 0 = current extruder. (default: 1)
    support_material_extruder: int | None = None

    # --support-material-interface-extruder N
    # The extruder to use when printing support material interface. 0 = current extruder. Affects raft too. (default: 1)
    support_material_interface_extruder: int | None = None

    # --wipe-tower-extruder N
    # The extruder to use for the perimeter of the wipe tower. 0 = use available extruder. (default: 0)
    wipe_tower_extruder: int | None = None

    # --extruder-clearance-height N
    # Vertical clearance of nozzle for collision checks. (mm, default: 20)
    extruder_clearance_height: float | None = None

    # --extruder-clearance-radius N
    # Radius for collision checking of extruder assembly. (mm, default: 20)
    extruder_clearance_radius: float | None = None

    # --extruder-colour ABCD
    # Visual help in UI for extruder color. (default: "")
    extruder_colour: str | None = None

    # --extruder-offset
    # XY displacement of extruders for firmware without built-in offset handling. (mm, default: 0x0)
    extruder_offset: tuple[float, float] | None = None

    # --extrusion-axis ABCD
    # Axis letter for extruder (usually E). (default: E)
    extrusion_axis: str | None = None

    # Increase extruder motor current during filament swap
    high_current_on_filament_swap: bool = False

    # --max-volumetric-speed
    # Maximum volumetric speed supported by the extruder. (mm³/s, default: 0)
    max_volumetric_speed: float | None = None

    # --min-layer-height
    # Minimum printable layer height for the extruder. (mm, default: 0.07)
    min_layer_height: float | None = None

    # --nozzle-diameter
    # Diameter of the extruder nozzle. (mm, default: 0.4)
    nozzle_diameter: float | None = None

    # --ooze-prevention
    # Drops inactive extruder temperature to prevent oozing.
    ooze_prevention: bool = False

    # --parking-pos-retraction
    # Distance of extruder tip from filament parking position when unloaded. (mm, default: 92)
    parking_pos_retraction: float | None = None

    # --single-extruder-multi-material
    # Printer multiplexes filaments into a single hot end.
    single_extruder_multi_material: bool = False

    # --single-extruder-multi-material-priming
    # Prime all printing extruders at the front edge of the bed at the start of the print.
    single_extruder_multi_material_priming: bool = False

    # --chamber-minimal-temperature N
    # Minimal chamber temperature before print starts (°C). Zero disables. Default: 0
    chamber_minimal_temperature: int | None = None

    # --chamber-temperature N
    # Required chamber temperature for the print (°C). Zero disables. Default: 0
    chamber_temperature: int | None = None

    # --standby-temperature-delta N
    # Temperature difference for inactive extruder. Ignored if idle_temperature is defined in filament settings. (∆°C, default: -5)
    standby_temperature_delta: float | None = None

    # --temperature N
    # Nozzle temperature for layers after first. Zero disables temperature control in output G-code. (°C, default: 200)
    temperature: float | None = None
