"""Parametrized unit tests verifying CLI arg differences across PrusaSlicer option classes.

Each scenario specifies:
- which option class to use and how to construct it
- args that MUST be present in the output
- args that MUST be absent from the output

Tests cover ~100 configurations across:
- SupportMaterialOptions (on / off / unset)
- InfillOptions (density, angle, pattern, per-layer variants)
- LayersAndPerimetersOptions (layer_height, perimeters, solid layers)
- ExtrusionWidthOptions (perimeter width, infill width, external width)
- SpeedOptions (speeds for bridges, perimeters, infill, overhangs)
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from slicer_engine.core import BasePrusaSlicerOptions
from slicer_engine.schemas.engines.prusa_slicer.options.fff_options.extrusion_width_options import (
    ExtrusionWidthOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.options.fff_options.infill_options import (
    InfillOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.options.fff_options.layers_and_perimeters_options import (
    LayersAndPerimetersOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.options.fff_options.speed_options import (
    SpeedOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.options.fff_options.support_material import (
    SupportMaterialOptions,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def args_of(instance: BasePrusaSlicerOptions) -> list[str]:
    """Shorthand: return CLI args for the given options instance."""
    return instance.convert_to_cli_args()


def assert_present(args: list[str], *flags: str) -> None:
    """Assert that each flag string appears somewhere in args."""
    for flag in flags:
        assert flag in args, f"Expected {flag!r} in args, got: {args}"


def assert_absent(args: list[str], *flags: str) -> None:
    """Assert that each flag string does NOT appear in args."""
    for flag in flags:
        assert flag not in args, f"Expected {flag!r} to be absent, got: {args}"


def sequential_pair(args: list[str], flag: str, value: str) -> bool:
    """Return True if flag is immediately followed by value in args."""
    try:
        idx = args.index(flag)
        return idx + 1 < len(args) and args[idx + 1] == value
    except ValueError:
        return False


# ---------------------------------------------------------------------------
# Scenario dataclass
# ---------------------------------------------------------------------------


@dataclass
class CliScenario:
    """One parametrized test case."""

    id: str
    opts: BasePrusaSlicerOptions
    present: list[str] = field(default_factory=list)
    absent: list[str] = field(default_factory=list)
    sequential: list[tuple[str, str]] = field(
        default_factory=list
    )  # (flag, value)


# ---------------------------------------------------------------------------
# SUPPORT MATERIAL SCENARIOS  (30 scenarios)
# ---------------------------------------------------------------------------

SUPPORT_SCENARIOS: list[CliScenario] = [
    # --- enable / disable ---
    CliScenario(
        id="support_material=True → flag only",
        opts=SupportMaterialOptions(support_material=True),
        present=["--support-material"],
        absent=["--support-material=True", "--support-material=False"],
    ),
    CliScenario(
        id="support_material=False → flag=0",
        opts=SupportMaterialOptions(support_material=False),
        present=["--support-material=0"],
        absent=["--support-material=False", "--support-material=True"],
    ),
    CliScenario(
        id="support_material unset → nothing emitted",
        opts=SupportMaterialOptions(),
        absent=["--support-material"],
    ),
    # --- auto vs manual ---
    CliScenario(
        id="support_material_auto=True → flag only",
        opts=SupportMaterialOptions(support_material_auto=True),
        present=["--support-material-auto"],
        absent=["--support-material"],
    ),
    CliScenario(
        id="support_material_auto=False → flag=0",
        opts=SupportMaterialOptions(support_material_auto=False),
        present=["--support-material-auto=0"],
    ),
    CliScenario(
        id="support_material_auto unset → nothing",
        opts=SupportMaterialOptions(),
        absent=["--support-material-auto"],
    ),
    # --- buildplate only ---
    CliScenario(
        id="support_material_buildplate_only=True",
        opts=SupportMaterialOptions(support_material_buildplate_only=True),
        present=["--support-material-buildplate-only"],
    ),
    CliScenario(
        id="support_material_buildplate_only=False",
        opts=SupportMaterialOptions(support_material_buildplate_only=False),
        present=["--support-material-buildplate-only=0"],
    ),
    # --- material contact distance ---
    CliScenario(
        id="support_material_contact_distance=0.1",
        opts=SupportMaterialOptions(support_material_contact_distance=0.1),
        present=["--support-material-contact-distance=0.1"],
        absent=["--support-material"],
    ),
    CliScenario(
        id="support_material_contact_distance=0.2",
        opts=SupportMaterialOptions(support_material_contact_distance=0.2),
        present=["--support-material-contact-distance=0.2"],
    ),
    CliScenario(
        id="support_material_contact_distance unset → nothing",
        opts=SupportMaterialOptions(),
        absent=["--support-material-contact-distance"],
    ),
    # --- spacing ---
    CliScenario(
        id="support_material_spacing=1.5",
        opts=SupportMaterialOptions(support_material_spacing=1.5),
        present=["--support-material-spacing=1.5"],
    ),
    CliScenario(
        id="support_material_spacing=2.5",
        opts=SupportMaterialOptions(support_material_spacing=2.5),
        present=["--support-material-spacing=2.5"],
    ),
    CliScenario(
        id="support_material_spacing unset → nothing",
        opts=SupportMaterialOptions(),
        absent=["--support-material-spacing"],
    ),
    # --- speed ---
    CliScenario(
        id="support_material_speed=40",
        opts=SupportMaterialOptions(support_material_speed=40.0),
        present=["--support-material-speed=40.0"],
    ),
    CliScenario(
        id="support_material_speed=60",
        opts=SupportMaterialOptions(support_material_speed=60.0),
        present=["--support-material-speed=60.0"],
    ),
    # --- threshold angle ---
    CliScenario(
        id="support_material_threshold=0 (auto)",
        opts=SupportMaterialOptions(support_material_threshold=0.0),
        present=["--support-material-threshold=0.0"],
    ),
    CliScenario(
        id="support_material_threshold=45",
        opts=SupportMaterialOptions(support_material_threshold=45.0),
        present=["--support-material-threshold=45.0"],
    ),
    # --- raft ---
    CliScenario(
        id="raft_layers=3",
        opts=SupportMaterialOptions(raft_layers=3),
        present=["--raft-layers=3"],
        absent=["--support-material"],
    ),
    CliScenario(
        id="raft_layers=0",
        opts=SupportMaterialOptions(raft_layers=0),
        present=["--raft-layers=0"],
    ),
    CliScenario(
        id="raft_layers unset → nothing",
        opts=SupportMaterialOptions(),
        absent=["--raft-layers"],
    ),
    # --- interface layers ---
    CliScenario(
        id="support_material_interface_layers=3",
        opts=SupportMaterialOptions(support_material_interface_layers=3),
        present=["--support-material-interface-layers=3"],
    ),
    CliScenario(
        id="support_material_interface_layers=0",
        opts=SupportMaterialOptions(support_material_interface_layers=0),
        present=["--support-material-interface-layers=0"],
    ),
    # --- style ---
    CliScenario(
        id="support_material_style=organic",
        opts=SupportMaterialOptions(support_material_style="organic"),
        present=["--support-material-style"],
        sequential=[("--support-material-style", "organic")],
    ),
    CliScenario(
        id="support_material_style=grid",
        opts=SupportMaterialOptions(support_material_style="grid"),
        sequential=[("--support-material-style", "grid")],
    ),
    CliScenario(
        id="support_material_style=snug",
        opts=SupportMaterialOptions(support_material_style="snug"),
        sequential=[("--support-material-style", "snug")],
    ),
    # --- combined: full support config ---
    CliScenario(
        id="full support config ON",
        opts=SupportMaterialOptions(
            support_material=True,
            support_material_auto=True,
            support_material_contact_distance=0.2,
            support_material_spacing=2.5,
            support_material_speed=60.0,
            support_material_threshold=45.0,
        ),
        present=[
            "--support-material",
            "--support-material-auto",
            "--support-material-contact-distance=0.2",
            "--support-material-spacing=2.5",
            "--support-material-speed=60.0",
            "--support-material-threshold=45.0",
        ],
    ),
    CliScenario(
        id="full support config OFF (explicit False)",
        opts=SupportMaterialOptions(
            support_material=False,
            support_material_auto=False,
        ),
        present=["--support-material=0", "--support-material-auto=0"],
        absent=["--support-material-contact-distance"],
    ),
    CliScenario(
        id="support + raft combined",
        opts=SupportMaterialOptions(
            support_material=True,
            raft_layers=2,
            raft_first_layer_density=90.0,
        ),
        present=[
            "--support-material",
            "--raft-layers=2",
            "--raft-first-layer-density=90.0",
        ],
    ),
    CliScenario(
        id="tree support angle",
        opts=SupportMaterialOptions(
            support_material=True,
            support_material_style="organic",
            support_tree_angle=40.0,
            support_tree_angle_slow=25.0,
        ),
        present=["--support-tree-angle=40.0", "--support-tree-angle-slow=25.0"],
        sequential=[("--support-material-style", "organic")],
    ),
]

# ---------------------------------------------------------------------------
# INFILL SCENARIOS  (25 scenarios)
# ---------------------------------------------------------------------------

INFILL_SCENARIOS: list[CliScenario] = [
    # --- fill density ---
    CliScenario(
        id="fill_density=0 (hollow)",
        opts=InfillOptions(fill_density=0.0),
        present=["--fill-density=0.0"],
    ),
    CliScenario(
        id="fill_density=15",
        opts=InfillOptions(fill_density=15.0),
        present=["--fill-density=15.0"],
    ),
    CliScenario(
        id="fill_density=20 (default)",
        opts=InfillOptions(fill_density=20.0),
        present=["--fill-density=20.0"],
    ),
    CliScenario(
        id="fill_density=40",
        opts=InfillOptions(fill_density=40.0),
        present=["--fill-density=40.0"],
        absent=["--fill-density=20.0"],
    ),
    CliScenario(
        id="fill_density=100 (solid)",
        opts=InfillOptions(fill_density=100.0),
        present=["--fill-density=100.0"],
    ),
    CliScenario(
        id="fill_density unset → nothing",
        opts=InfillOptions(),
        absent=["--fill-density"],
    ),
    # --- fill angle ---
    CliScenario(
        id="fill_angle=0",
        opts=InfillOptions(fill_angle=0.0),
        present=["--fill-angle=0.0"],
    ),
    CliScenario(
        id="fill_angle=45 (default)",
        opts=InfillOptions(fill_angle=45.0),
        present=["--fill-angle=45.0"],
    ),
    CliScenario(
        id="fill_angle=90",
        opts=InfillOptions(fill_angle=90.0),
        present=["--fill-angle=90.0"],
    ),
    CliScenario(
        id="fill_angle unset → nothing",
        opts=InfillOptions(),
        absent=["--fill-angle"],
    ),
    # --- fill pattern ---
    CliScenario(
        id="fill_pattern=gyroid",
        opts=InfillOptions(fill_pattern="gyroid"),
        sequential=[("--fill-pattern", "gyroid")],
    ),
    CliScenario(
        id="fill_pattern=honeycomb",
        opts=InfillOptions(fill_pattern="honeycomb"),
        sequential=[("--fill-pattern", "honeycomb")],
        absent=["--fill-pattern gyroid"],
    ),
    CliScenario(
        id="fill_pattern=cubic",
        opts=InfillOptions(fill_pattern="cubic"),
        sequential=[("--fill-pattern", "cubic")],
    ),
    CliScenario(
        id="fill_pattern=rectilinear",
        opts=InfillOptions(fill_pattern="rectilinear"),
        sequential=[("--fill-pattern", "rectilinear")],
    ),
    CliScenario(
        id="fill_pattern=lightning",
        opts=InfillOptions(fill_pattern="lightning"),
        sequential=[("--fill-pattern", "lightning")],
    ),
    CliScenario(
        id="fill_pattern unset → nothing",
        opts=InfillOptions(),
        absent=["--fill-pattern"],
    ),
    # --- infill every layers ---
    CliScenario(
        id="infill_every_layers=1",
        opts=InfillOptions(infill_every_layers=1),
        present=["--infill-every-layers=1"],
    ),
    CliScenario(
        id="infill_every_layers=3",
        opts=InfillOptions(infill_every_layers=3),
        present=["--infill-every-layers=3"],
    ),
    CliScenario(
        id="infill_every_layers unset → nothing",
        opts=InfillOptions(),
        absent=["--infill-every-layers"],
    ),
    # --- solid infill below area ---
    CliScenario(
        id="solid_infill_below_area=0 (disabled)",
        opts=InfillOptions(solid_infill_below_area=0.0),
        present=["--solid-infill-below-area=0.0"],
    ),
    CliScenario(
        id="solid_infill_below_area=70 (default)",
        opts=InfillOptions(solid_infill_below_area=70.0),
        present=["--solid-infill-below-area=70.0"],
    ),
    CliScenario(
        id="solid_infill_below_area unset → nothing",
        opts=InfillOptions(),
        absent=["--solid-infill-below-area"],
    ),
    # --- infill_first boolean ---
    CliScenario(
        id="infill_first=True → flag only",
        opts=InfillOptions(infill_first=True),
        present=["--infill-first"],
        absent=["--infill-first=True"],
    ),
    CliScenario(
        id="infill_first=False → flag=0",
        opts=InfillOptions(infill_first=False),
        present=["--infill-first=0"],
    ),
    # --- combined: full infill config ---
    CliScenario(
        id="full infill config: gyroid 20% 45°",
        opts=InfillOptions(
            fill_density=20.0,
            fill_angle=45.0,
            fill_pattern="gyroid",
            infill_every_layers=1,
        ),
        present=[
            "--fill-density=20.0",
            "--fill-angle=45.0",
            "--infill-every-layers=1",
        ],
        sequential=[("--fill-pattern", "gyroid")],
    ),
]

# ---------------------------------------------------------------------------
# LAYERS & PERIMETERS SCENARIOS  (25 scenarios)
# ---------------------------------------------------------------------------

LAYERS_SCENARIOS: list[CliScenario] = [
    # --- layer_height ---
    CliScenario(
        id="layer_height=0.05 (fine)",
        opts=LayersAndPerimetersOptions(layer_height=0.05),
        present=["--layer-height=0.05"],
    ),
    CliScenario(
        id="layer_height=0.1",
        opts=LayersAndPerimetersOptions(layer_height=0.1),
        present=["--layer-height=0.1"],
    ),
    CliScenario(
        id="layer_height=0.2 (standard)",
        opts=LayersAndPerimetersOptions(layer_height=0.2),
        present=["--layer-height=0.2"],
    ),
    CliScenario(
        id="layer_height=0.3",
        opts=LayersAndPerimetersOptions(layer_height=0.3),
        present=["--layer-height=0.3"],
        absent=["--layer-height=0.2"],
    ),
    CliScenario(
        id="layer_height=0.35",
        opts=LayersAndPerimetersOptions(layer_height=0.35),
        present=["--layer-height=0.35"],
    ),
    CliScenario(
        id="layer_height unset → nothing",
        opts=LayersAndPerimetersOptions(),
        absent=["--layer-height"],
    ),
    # --- perimeters ---
    CliScenario(
        id="perimeters=1",
        opts=LayersAndPerimetersOptions(perimeters=1),
        present=["--perimeters=1"],
    ),
    CliScenario(
        id="perimeters=2",
        opts=LayersAndPerimetersOptions(perimeters=2),
        present=["--perimeters=2"],
        absent=["--perimeters=3"],
    ),
    CliScenario(
        id="perimeters=3 (default)",
        opts=LayersAndPerimetersOptions(perimeters=3),
        present=["--perimeters=3"],
    ),
    CliScenario(
        id="perimeters=5",
        opts=LayersAndPerimetersOptions(perimeters=5),
        present=["--perimeters=5"],
    ),
    CliScenario(
        id="perimeters unset → nothing",
        opts=LayersAndPerimetersOptions(),
        absent=["--perimeters"],
    ),
    # --- bottom/top solid layers ---
    CliScenario(
        id="bottom_solid_layers=3",
        opts=LayersAndPerimetersOptions(bottom_solid_layers=3),
        present=["--bottom-solid-layers=3"],
    ),
    CliScenario(
        id="bottom_solid_layers=5",
        opts=LayersAndPerimetersOptions(bottom_solid_layers=5),
        present=["--bottom-solid-layers=5"],
        absent=["--bottom-solid-layers=3"],
    ),
    CliScenario(
        id="top_solid_layers=3",
        opts=LayersAndPerimetersOptions(top_solid_layers=3),
        present=["--top-solid-layers=3"],
    ),
    CliScenario(
        id="top_solid_layers=7",
        opts=LayersAndPerimetersOptions(top_solid_layers=7),
        present=["--top-solid-layers=7"],
    ),
    CliScenario(
        id="bottom and top solid layers unset → nothing",
        opts=LayersAndPerimetersOptions(),
        absent=["--bottom-solid-layers", "--top-solid-layers"],
    ),
    # --- boolean flags ---
    CliScenario(
        id="extra_perimeters=True",
        opts=LayersAndPerimetersOptions(extra_perimeters=True),
        present=["--extra-perimeters"],
        absent=["--extra-perimeters=True"],
    ),
    CliScenario(
        id="extra_perimeters=False → flag=0",
        opts=LayersAndPerimetersOptions(extra_perimeters=False),
        present=["--extra-perimeters=0"],
    ),
    CliScenario(
        id="extra_perimeters unset → nothing",
        opts=LayersAndPerimetersOptions(),
        absent=["--extra-perimeters"],
    ),
    CliScenario(
        id="thin_walls=True",
        opts=LayersAndPerimetersOptions(thin_walls=True),
        present=["--thin-walls"],
    ),
    CliScenario(
        id="thin_walls=False",
        opts=LayersAndPerimetersOptions(thin_walls=False),
        present=["--thin-walls=0"],
    ),
    # --- first_layer_height ---
    CliScenario(
        id="first_layer_height=0.2",
        opts=LayersAndPerimetersOptions(first_layer_height=0.2),
        present=["--first-layer-height=0.2"],
    ),
    CliScenario(
        id="first_layer_height=0.35",
        opts=LayersAndPerimetersOptions(first_layer_height=0.35),
        present=["--first-layer-height=0.35"],
    ),
    # --- combined layer config ---
    CliScenario(
        id="combined: 0.2mm layer, 3 perimeters, 5 top+bottom",
        opts=LayersAndPerimetersOptions(
            layer_height=0.2,
            perimeters=3,
            bottom_solid_layers=5,
            top_solid_layers=5,
        ),
        present=[
            "--layer-height=0.2",
            "--perimeters=3",
            "--bottom-solid-layers=5",
            "--top-solid-layers=5",
        ],
    ),
    CliScenario(
        id="combined: 0.3mm layer, 2 perimeters, 3 top+bottom",
        opts=LayersAndPerimetersOptions(
            layer_height=0.3,
            perimeters=2,
            bottom_solid_layers=3,
            top_solid_layers=3,
        ),
        present=[
            "--layer-height=0.3",
            "--perimeters=2",
        ],
        absent=["--layer-height=0.2", "--perimeters=3"],
    ),
]

# ---------------------------------------------------------------------------
# EXTRUSION WIDTH SCENARIOS  (12 scenarios)
# ---------------------------------------------------------------------------

EXTRUSION_WIDTH_SCENARIOS: list[CliScenario] = [
    CliScenario(
        id="perimeter_extrusion_width=0.4",
        opts=ExtrusionWidthOptions(perimeter_extrusion_width=0.4),
        present=["--perimeter-extrusion-width=0.4"],
    ),
    CliScenario(
        id="perimeter_extrusion_width=0.45",
        opts=ExtrusionWidthOptions(perimeter_extrusion_width=0.45),
        present=["--perimeter-extrusion-width=0.45"],
        absent=["--perimeter-extrusion-width=0.4"],
    ),
    CliScenario(
        id="perimeter_extrusion_width=0.6",
        opts=ExtrusionWidthOptions(perimeter_extrusion_width=0.6),
        present=["--perimeter-extrusion-width=0.6"],
    ),
    CliScenario(
        id="perimeter_extrusion_width unset → nothing",
        opts=ExtrusionWidthOptions(),
        absent=["--perimeter-extrusion-width"],
    ),
    CliScenario(
        id="external_perimeter_extrusion_width=0.4",
        opts=ExtrusionWidthOptions(external_perimeter_extrusion_width=0.4),
        present=["--external-perimeter-extrusion-width=0.4"],
    ),
    CliScenario(
        id="external_perimeter_extrusion_width=0.5",
        opts=ExtrusionWidthOptions(external_perimeter_extrusion_width=0.5),
        present=["--external-perimeter-extrusion-width=0.5"],
        absent=["--external-perimeter-extrusion-width=0.4"],
    ),
    CliScenario(
        id="infill_extrusion_width=0.4",
        opts=ExtrusionWidthOptions(infill_extrusion_width=0.4),
        present=["--infill-extrusion-width=0.4"],
    ),
    CliScenario(
        id="infill_extrusion_width=0.6",
        opts=ExtrusionWidthOptions(infill_extrusion_width=0.6),
        present=["--infill-extrusion-width=0.6"],
        absent=["--infill-extrusion-width=0.4"],
    ),
    CliScenario(
        id="automatic_extrusion_widths=True",
        opts=ExtrusionWidthOptions(automatic_extrusion_widths=True),
        present=["--automatic-extrusion-widths"],
    ),
    CliScenario(
        id="automatic_extrusion_widths=False → flag=0",
        opts=ExtrusionWidthOptions(automatic_extrusion_widths=False),
        present=["--automatic-extrusion-widths=0"],
    ),
    CliScenario(
        id="extrusion_width=0.45 (global)",
        opts=ExtrusionWidthOptions(extrusion_width=0.45),
        present=["--extrusion-width=0.45"],
    ),
    CliScenario(
        id="combined: perimeter + external + infill width",
        opts=ExtrusionWidthOptions(
            perimeter_extrusion_width=0.45,
            external_perimeter_extrusion_width=0.4,
            infill_extrusion_width=0.5,
        ),
        present=[
            "--perimeter-extrusion-width=0.45",
            "--external-perimeter-extrusion-width=0.4",
            "--infill-extrusion-width=0.5",
        ],
    ),
]

# ---------------------------------------------------------------------------
# SPEED SCENARIOS  (10 scenarios)
# ---------------------------------------------------------------------------

SPEED_SCENARIOS: list[CliScenario] = [
    CliScenario(
        id="perimeter_speed=60",
        opts=SpeedOptions(perimeter_speed=60.0),
        present=["--perimeter-speed=60.0"],
    ),
    CliScenario(
        id="perimeter_speed=80",
        opts=SpeedOptions(perimeter_speed=80.0),
        present=["--perimeter-speed=80.0"],
        absent=["--perimeter-speed=60.0"],
    ),
    CliScenario(
        id="infill_speed=80",
        opts=SpeedOptions(infill_speed=80.0),
        present=["--infill-speed=80.0"],
    ),
    CliScenario(
        id="bridge_speed=30",
        opts=SpeedOptions(bridge_speed=30.0),
        present=["--bridge-speed=30.0"],
    ),
    CliScenario(
        id="bridge_speed=60",
        opts=SpeedOptions(bridge_speed=60.0),
        present=["--bridge-speed=60.0"],
        absent=["--bridge-speed=30.0"],
    ),
    CliScenario(
        id="external_perimeter_speed=50",
        opts=SpeedOptions(external_perimeter_speed=50.0),
        present=["--external-perimeter-speed=50.0"],
    ),
    CliScenario(
        id="enable_dynamic_overhang_speeds=True",
        opts=SpeedOptions(enable_dynamic_overhang_speeds=True),
        present=["--enable-dynamic-overhang-speeds"],
    ),
    CliScenario(
        id="enable_dynamic_overhang_speeds=False → flag=0",
        opts=SpeedOptions(enable_dynamic_overhang_speeds=False),
        present=["--enable-dynamic-overhang-speeds=0"],
    ),
    CliScenario(
        id="speeds unset → nothing",
        opts=SpeedOptions(),
        absent=[
            "--perimeter-speed",
            "--infill-speed",
            "--bridge-speed",
            "--external-perimeter-speed",
        ],
    ),
    CliScenario(
        id="combined: perimeter + infill + bridge speed",
        opts=SpeedOptions(
            perimeter_speed=60.0,
            infill_speed=80.0,
            bridge_speed=30.0,
        ),
        present=[
            "--perimeter-speed=60.0",
            "--infill-speed=80.0",
            "--bridge-speed=30.0",
        ],
    ),
]

# ---------------------------------------------------------------------------
# PARAMETRIZED TESTS  (one per scenario group, max 100 each)
# ---------------------------------------------------------------------------


def _run_scenario(scenario: CliScenario) -> None:
    args = args_of(scenario.opts)
    for flag in scenario.present:
        assert flag in args, (
            f"[{scenario.id}] Expected {flag!r} in args.\nActual args: {args}"
        )
    for flag in scenario.absent:
        assert flag not in args, (
            f"[{scenario.id}] Expected {flag!r} to be absent.\nActual args: {args}"
        )
    for flag, value in scenario.sequential:
        assert sequential_pair(args, flag, value), (
            f"[{scenario.id}] Expected {flag!r} followed by {value!r}.\nActual args: {args}"
        )


@pytest.mark.parametrize(
    "scenario", SUPPORT_SCENARIOS, ids=[s.id for s in SUPPORT_SCENARIOS]
)
def test_cli_args_support(scenario: CliScenario) -> None:
    """Verify CLI args for SupportMaterialOptions scenarios."""
    _run_scenario(scenario)


@pytest.mark.parametrize(
    "scenario", INFILL_SCENARIOS, ids=[s.id for s in INFILL_SCENARIOS]
)
def test_cli_args_infill(scenario: CliScenario) -> None:
    """Verify CLI args for InfillOptions scenarios."""
    _run_scenario(scenario)


@pytest.mark.parametrize(
    "scenario", LAYERS_SCENARIOS, ids=[s.id for s in LAYERS_SCENARIOS]
)
def test_cli_args_layers(scenario: CliScenario) -> None:
    """Verify CLI args for LayersAndPerimetersOptions scenarios."""
    _run_scenario(scenario)


@pytest.mark.parametrize(
    "scenario",
    EXTRUSION_WIDTH_SCENARIOS,
    ids=[s.id for s in EXTRUSION_WIDTH_SCENARIOS],
)
def test_cli_args_extrusion_width(scenario: CliScenario) -> None:
    """Verify CLI args for ExtrusionWidthOptions scenarios."""
    _run_scenario(scenario)


@pytest.mark.parametrize(
    "scenario", SPEED_SCENARIOS, ids=[s.id for s in SPEED_SCENARIOS]
)
def test_cli_args_speed(scenario: CliScenario) -> None:
    """Verify CLI args for SpeedOptions scenarios."""
    _run_scenario(scenario)


# ---------------------------------------------------------------------------
# DIFF TESTS: side-by-side comparison of ON vs OFF vs UNSET
# ---------------------------------------------------------------------------


class TestSupportDiff:
    """Verify that support ON / OFF / unset produce distinctly different args."""

    def test_support_on_vs_off_differ(self) -> None:
        # given
        on = SupportMaterialOptions(support_material=True).convert_to_cli_args()
        off = SupportMaterialOptions(
            support_material=False
        ).convert_to_cli_args()

        # when / then
        assert on != off
        assert "--support-material" in on
        # ON: bare flag only; OFF: flag=0
        assert "--support-material=0" not in on
        assert "--support-material=0" in off

    def test_support_on_vs_unset_differ(self) -> None:
        # given
        on = SupportMaterialOptions(support_material=True).convert_to_cli_args()
        unset = SupportMaterialOptions().convert_to_cli_args()

        # when / then
        assert on != unset
        assert "--support-material" in on
        assert "--support-material" not in unset

    def test_support_off_vs_unset_differ(self) -> None:
        # given
        off = SupportMaterialOptions(
            support_material=False
        ).convert_to_cli_args()
        unset = SupportMaterialOptions().convert_to_cli_args()

        # when / then
        assert off != unset
        assert "--support-material=0" in off
        assert "--support-material=0" not in unset

    def test_contact_distance_diff(self) -> None:
        # given
        low = SupportMaterialOptions(
            support_material_contact_distance=0.1
        ).convert_to_cli_args()
        high = SupportMaterialOptions(
            support_material_contact_distance=0.3
        ).convert_to_cli_args()

        # when / then
        assert low != high
        assert "--support-material-contact-distance=0.1" in low
        assert "--support-material-contact-distance=0.3" in high


class TestInfillDiff:
    """Verify that different infill configs produce distinctly different args."""

    def test_density_values_differ(self) -> None:
        # given
        low = InfillOptions(fill_density=15.0).convert_to_cli_args()
        high = InfillOptions(fill_density=40.0).convert_to_cli_args()

        # when / then
        assert low != high
        assert "--fill-density=15.0" in low
        assert "--fill-density=40.0" in high

    def test_hollow_vs_solid_differ(self) -> None:
        # given
        hollow = InfillOptions(fill_density=0.0).convert_to_cli_args()
        solid = InfillOptions(fill_density=100.0).convert_to_cli_args()

        # when / then
        assert hollow != solid

    def test_patterns_differ(self) -> None:
        # given
        gyroid = InfillOptions(fill_pattern="gyroid").convert_to_cli_args()
        cubic = InfillOptions(fill_pattern="cubic").convert_to_cli_args()

        # when / then
        assert gyroid != cubic
        assert "gyroid" in gyroid
        assert "cubic" in cubic
        assert "gyroid" not in cubic
        assert "cubic" not in gyroid

    def test_angle_values_differ(self) -> None:
        # given
        zero = InfillOptions(fill_angle=0.0).convert_to_cli_args()
        ninety = InfillOptions(fill_angle=90.0).convert_to_cli_args()

        # when / then
        assert zero != ninety


class TestLayersDiff:
    """Verify that different layer configs produce distinctly different args."""

    def test_layer_height_values_differ(self) -> None:
        # given
        fine = LayersAndPerimetersOptions(
            layer_height=0.1
        ).convert_to_cli_args()
        draft = LayersAndPerimetersOptions(
            layer_height=0.3
        ).convert_to_cli_args()

        # when / then
        assert fine != draft
        assert "--layer-height=0.1" in fine
        assert "--layer-height=0.3" in draft
        assert "--layer-height=0.1" not in draft

    def test_perimeter_counts_differ(self) -> None:
        # given
        thin = LayersAndPerimetersOptions(perimeters=2).convert_to_cli_args()
        thick = LayersAndPerimetersOptions(perimeters=5).convert_to_cli_args()

        # when / then
        assert thin != thick
        assert "--perimeters=2" in thin
        assert "--perimeters=5" in thick

    def test_solid_layer_counts_differ(self) -> None:
        # given
        few = LayersAndPerimetersOptions(
            bottom_solid_layers=2, top_solid_layers=2
        ).convert_to_cli_args()
        many = LayersAndPerimetersOptions(
            bottom_solid_layers=7, top_solid_layers=7
        ).convert_to_cli_args()

        # when / then
        assert few != many

    def test_extra_perimeters_on_vs_off(self) -> None:
        # given
        on = LayersAndPerimetersOptions(
            extra_perimeters=True
        ).convert_to_cli_args()
        off = LayersAndPerimetersOptions(
            extra_perimeters=False
        ).convert_to_cli_args()
        unset = LayersAndPerimetersOptions().convert_to_cli_args()

        # when / then — all three must be different
        assert on != off
        assert on != unset
        assert off != unset


class TestExtrusionWidthDiff:
    """Verify that different extrusion widths produce distinctly different args."""

    def test_perimeter_width_values_differ(self) -> None:
        # given
        narrow = ExtrusionWidthOptions(
            perimeter_extrusion_width=0.4
        ).convert_to_cli_args()
        wide = ExtrusionWidthOptions(
            perimeter_extrusion_width=0.6
        ).convert_to_cli_args()

        # when / then
        assert narrow != wide

    def test_external_vs_internal_perimeter_width(self) -> None:
        # given
        opts_ext = ExtrusionWidthOptions(
            external_perimeter_extrusion_width=0.4
        ).convert_to_cli_args()
        opts_int = ExtrusionWidthOptions(
            perimeter_extrusion_width=0.4
        ).convert_to_cli_args()

        # when / then — different flags emitted
        assert opts_ext != opts_int
        assert "--external-perimeter-extrusion-width=0.4" in opts_ext
        assert "--perimeter-extrusion-width=0.4" in opts_int


class TestSpeedDiff:
    """Verify that different speed values produce distinctly different args."""

    def test_perimeter_speed_values_differ(self) -> None:
        # given
        slow = SpeedOptions(perimeter_speed=40.0).convert_to_cli_args()
        fast = SpeedOptions(perimeter_speed=100.0).convert_to_cli_args()

        # when / then
        assert slow != fast

    def test_bridge_speed_values_differ(self) -> None:
        # given
        slow = SpeedOptions(bridge_speed=20.0).convert_to_cli_args()
        fast = SpeedOptions(bridge_speed=80.0).convert_to_cli_args()

        # when / then
        assert slow != fast
        assert "--bridge-speed=20.0" in slow
        assert "--bridge-speed=80.0" in fast
