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

## Orca CORE One L smoke comparison

The generated `Prusa CORE One L 0.4 nozzle`, `0.20mm SPEED @CORE One L 0.4` and `Prusament PLA @CORE One` combination was also checked with a 24-triangle overhang STL (SHA-256 `8f83017e658318b010c3b2ebeb3d163aad1ea067440147d80c541a1f96c6cb91`). The official Orca 2.5.0 CLI reported 1.02 g, 0.82 ml and 453 s. Native estimates were 1.022216 g, 0.824368 ml and 452.449 s on Linux, and 1.022216 g, 0.824368 ml and 452.232 s on macOS 27. The regression checks both this combination and CORE One 0.4. These values compare software outputs, not physical print measurements.

The upstream `Prusa CORE One L 0.6 nozzle` preset identifies `0.25mm SPEED @CORE One 0.6` and `Prusament PLA @CORE One 0.6` as defaults. Orca's native compatibility check rejects both for that printer; the official CLI rejected the process as well. The generator retains the upstream data, and the regression verifies that `validate_configuration()` reports the incompatibility.
