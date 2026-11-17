# CORE One profile comparison

The OrcaSlicer 2.5.0 presets bundled by this project are not identical to Prusa's CORE One+ presets. This comparison covers selected settings only; it is not a complete profile audit.

The Prusa source is [`PrusaResearch.ini` at `450d70dd81c9b8990bc6bc8e690e31f82ddceb11`](https://github.com/prusa3d/PrusaSlicer/blob/450d70dd81c9b8990bc6bc8e690e31f82ddceb11/resources/profiles/PrusaResearch.ini), SHA-256 `a6155d92471d3b0ae11bed051bb04a4c1157fd6b05fef22416eafd12bce9c839`. Its COREONE model names both CORE One and CORE One+. The compared sections are `Prusa CORE One 0.4 nozzle`, `Prusament PLA @COREONE`, and `0.20mm SPEED @COREONE 0.4`. Values were resolved through their `inherits` chains, applying later parents over earlier parents and the child over all parents, as in PrusaSlicer's bundle loader.

The Orca values are the generated and resolved `Prusa CORE One 0.4 nozzle`, `Prusament PLA @CORE One`, and `0.20mm SPEED @CORE One 0.4` presets from pinned OrcaSlicer 2.5.0. For corresponding fields:

| Setting | Prusa | Orca |
| --- | --- | --- |
| Bed and maximum height | 250 × 220 × 270 mm | 250 × 220 × 270 mm |
| Nozzle and filament diameter | 0.4 mm; 1.75 mm | 0.4 mm; 1.75 mm |
| Filament density | 1.24 g/cm³ | 1.24 g/cm³ |
| Nozzle temperatures, first/subsequent layer | 230 / 225 °C | 230 / 225 °C |
| Bed temperatures, first/subsequent layer | 60 / 60 °C | 60 / 60 °C |
| Layer height; perimeters; infill density | 0.20 mm; 2; 15% | 0.20 mm; 2; 15% |
| Sparse infill pattern | `grid` | `crosshatch` |

Orca maps `grid` and `crosshatch` to different infill implementations in its `FillBase.cpp`; they are not simply two names for the same option. Other settings and generated toolpaths have not been compared. The bundled presets should therefore be described as Orca presets, not as identical manufacturer settings. Matching selected values does not establish physical print equivalence.

## Generated Prusa manufacturer profiles

The three Prusa presets above are now generated with PrusaSlicer's own
`PresetBundle::load_configbundle(..., LoadSystem, Disable)`. The native loader
resolves inheritance and defaults; the generator removes the remaining
`inherits` metadata, replaces the timestamped file header and removes line-end
spacing. It does not
translate Orca options or change the wrapper's profile-loading API. The profile
files and the generated Python literal names were byte-identical on Linux
x86_64 and macOS 27 arm64; repeating generation on Linux also preserved their
bytes.

An independent export used the official macOS PrusaSlicer 2.9.7 executable,
SHA-256 `3cd83fba86b4e4f1293412e907f4deede8bbe01600de0dde0a165bb57327495d`,
and the 24-triangle overhang fixture with SHA-256
`8f83017e658318b010c3b2ebeb3d163aad1ea067440147d80c541a1f96c6cb91`.
The reference used one thread, centering at `(125, 110)`, plain G-code, and
the selected printer, process and material values. Its footer reported
1.04 g, 0.84 ml and 189 s. The Linux native estimate reported 1.043637929 g,
0.841643491 ml and 189.536850 s, within the existing footer tolerances of
0.0051 g/ml and 1.01 s. The regression also checks the resolved dimensions,
temperatures, filament properties and `grid` infill, and agreement with the
wrapper's full export. These are software comparisons, not print measurements.

The official CLI crashed in `CLI::load_print_data` when loading the three
partial profile files separately. For the reference export only, their
serialized entries were combined in printer/process/material order into one
file without changing values. That file's SHA-256 was
`4db15d065538f929883402ac2f41f4938fab7e214b3656604122a81b955224ca`.
The wrapper loads the separate files successfully into a full configuration.

## Orca CORE One L smoke comparison

The generated `Prusa CORE One L 0.4 nozzle`, `0.20mm SPEED @CORE One L 0.4` and `Prusament PLA @CORE One` combination was also checked with a 24-triangle overhang STL (SHA-256 `8f83017e658318b010c3b2ebeb3d163aad1ea067440147d80c541a1f96c6cb91`). The official Orca 2.5.0 CLI reported 1.02 g, 0.82 ml and 453 s. Native estimates were 1.022216 g, 0.824368 ml and 452.449 s on Linux, and 1.022216 g, 0.824368 ml and 452.232 s on macOS 27. The regression checks both this combination and CORE One 0.4. These values compare software outputs, not physical print measurements.

The upstream `Prusa CORE One L 0.6 nozzle` preset identifies `0.25mm SPEED @CORE One 0.6` and `Prusament PLA @CORE One 0.6` as defaults. Orca's native compatibility check rejects both for that printer; the official CLI rejected the process as well. The generator retains the upstream data, and the regression verifies that `validate_configuration()` reports the incompatibility.

## CORE One with Orca 2.5.1

For the three CORE One 0.4 mm, Prusament PLA and 0.20 mm SPEED presets, the
generated 2.5.1 files were also compared with the pinned upstream source
`eef7710cb102fdb51a9bcdbd9efd61047f44774a`. The upstream values were resolved
with Orca's native preset loader; the generated files were resolved by applying
each child over its generated base. The wrapper's `generate_inherits_system_file`
was also checked against the same three upstream results. All non-metadata keys and values matched
for these three presets. Names, inheritance and preset identifiers were excluded
from this comparison. This checks the generated Orca profiles against Orca,
not their equivalence to Prusa's profiles.

The three reference files under `src/tests/test_data/profiles/orca-2.5.1-core-one`
contain the native upstream results with those metadata fields removed. The
regression compares the wrapper's resolved bundled profiles with these files,
without requiring an upstream checkout at test time.
The reference values were also reproduced using the macOS arm64 native Orca
binding against a copy of the same pinned source: all 210 machine, 154 filament
and 396 process settings matched. This checks profile resolution, not the
equivalence of resulting toolpaths across platforms.

The wrapper resolves its bundled profiles before passing them to the native
binding. Loading the generated Prusa vendor directory directly through Orca's
native preset resolver failed: the manifest lists the generated base after its
children. Moving the base first in a temporary copy exposed duplicate preset
names and missing filament identifiers in retained profiles. The three successful
wrapper comparisons do not establish that the generated directory is a valid
standalone Orca vendor bundle.

With the same overhang, one thread and the CORE One 0.4 mm, 0.20 mm SPEED and Prusament PLA presets, the current Linux Orca binding estimated 454.260 s and 1.022215 g. The Prusa 2.9.7 manufacturer profiles estimated 189.537 s and 1.043638 g. Each estimate matched the time from its own G-code export. These profiles and slicers do not generate identical toolpaths; this is not a printer-speed comparison.

Orca's G-code processor adds 260 s for the first `G29` command on this non-Bambu printer. Removing the `G29` lines from a temporary copy of the Orca start G-code changed the estimate from 454.260 to 194.260 s without changing the material total. Setting `machine_prepare_compensation_time` to zero did not change the estimate. This isolates the processor's contribution in the tested configuration; it does not establish the printer's actual leveling time. The production start G-code remains unchanged.

Earlier wrapper builds defaulted to Cool Plate when no bed type was supplied. In this Orca filament preset that selected 35 °C, even though its High Temp Plate temperature is 60 °C. The wrapper now resolves the printer's default through Orca's `Preset::get_default_bed_type` and its bundled model metadata. For CORE One, both the default and `core_one_prusament_pla()` select High Temp Plate; the exported G-code sets 60 °C. The caller can still override the bed type. This helper selects Orca presets, not a complete conversion of the manufacturer's PrusaSlicer settings; their infill patterns already differ.
