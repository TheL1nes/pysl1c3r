# Orca multi-plate comparison: issue #11

This investigation is incomplete. The tests below use candidate wheels, not a
published 0.7.1 release, and do not establish physical print quality.

The Linux and macOS candidate wheels from pipelines 4829 and 4831 were run on
plate 2 of `kuwait-multiplate.3mf` with the same explicitly selected profiles,
four Generic PLA slots and one native thread. Linux reported 5277.679699 s and
7.066403 ml; macOS reported 5276.487640 s and 7.066405 ml. Each platform's
repeated estimates matched its export result. This diagnostic used modified
machine and tool-change scripts and a 370.85 × 284 mm build area; it does not
establish a general cross-platform error bound.

The official OrcaSlicer 2.5.3 macOS application matches the pinned backend
revision `40c05129f566f3aef354ef4f9a6b3761fc678365`. On two single-plate STL
models its G-code footer and the candidate estimates matched within 1.01 s and
0.0051 ml, including a run with automatic supports. That comparison does not
cover multi-plate projects.

For a multi-plate control, both runs used the project's 256 × 256 mm bed and
the original printer startup and tool-change scripts. The official application
required a copy with `raft_first_layer_expansion` changed from -1 to 0; its
log confirmed that the bed was not resized. The first object feature's
extruding endpoints were at X 131.679–132.047, Y 148.358–149.620 mm in the
official export, and X 128.758–129.125, Y 126.277–127.539 mm in the wrapper
export. Other configuration entries still differed, so this is not a complete
matched-settings comparison or proof of a collision.

The wrapper unconditionally centers the selected Orca model when arrangement
is disabled. A regression using the real project shifts the selected build item
10 mm on X and expects its exported feature to shift by 10 mm. Against the
pipeline 4835 Linux wheel the measured shift is 0 mm, confirming that the
wrapper discards the project position.

A separate candidate-wheel control changed only the second entry of
`wipe_tower_x` from 25 to 80 mm, keeping the first entry at 15 mm. Both
exports contained the same 49,738 non-comment commands after removing progress
commands; only the recorded configuration differed. The wrapper creates
`Print` with the default plate index 0. Orca's `PrintBase::set_plate_index`
selects the per-plate tower position, and the upstream plate implementation sets
that index. A second regression checks the selected plate's tower movement.
A locally rebuilt macOS arm64 binding that sets the selected plate index moved
the first tower `G1` X coordinate from 59.577 to 114.577 mm when that setting
changed from 25 to 80 mm. This local binding is not a CI or release artifact.

The pinned Orca importer filters objects for the selected plate but retains
their project coordinates. For the control project, plate 2 starts at X 307.2
mm in the project grid, and its object has an X translation of 435.200012 mm.
The grid has `ceil(sqrt(plate_count))` columns and a stride of 1.2 times the
source bed size. The official CLI also handles a changed bed separately:
enlargement shifts the plate center, while reduction or changed exclusion areas
can cause different repositioning. Preserving positions therefore requires the
source plate origin and a verified treatment of changed bed settings, rather
than merely removing the centering call.

For a 300 × 300 mm target bed and the 256 × 256 mm source, the official
Orca 2.5.3 CLI moved the first object feature by 22 mm on each axis and the
selected tower setting from (15, 150) to (37, 172) mm. A local macOS binding
prototype produces the same first feature position and selected tower setting;
its integration test checks the 22 mm change in model and tower G-code. The
CLI export did not emit tower motion in this run and other configuration values
differed, so it is not a full matched-settings or tower-path comparison.

For a 220 × 220 mm target bed, the initial prototype did not reproduce Orca's
positioning: the CLI's first object travel began at (159.374, 108.238) mm,
compared with (131.870, 148.319) mm in the wrapper. After accounting for the
combined model and tower bounding box, the local macOS binding matches the CLI
travel coordinates and selected tower position (42.503, 109.919) mm to the
recorded G-code precision. The input tower position is (15, 150) mm. Other
settings differ, so this is not a full matched-settings comparison or a time
tolerance. A regression also checks that the model and tower move together.

Orca centers the combined bounds on the intersection of configured extruder
printable areas when their number matches the height settings. A separate
regression shifts that intersection by 10 mm on X; the initial prototype
did not move the tower. This test exercises the local binding, not a released
wheel, and does not by itself establish equivalence for every printer profile.

A local macOS binding prototype subtracts the source grid origin and sets the
native print plate index. Both new position regressions passed on that binding,
and the first object feature's X/Y endpoints matched the official same-bed
control to the recorded G-code precision. A synthetic four-plate test passed for
both plates in the second grid row. The original synthetic fixture was fixed
to place its instances on the Orca plate grid. The current local binding passed
14 plate tests and 71 related native library, material and orientation tests on
macOS arm64; these are not CI results.

When a selected plate index exceeds the length of both the old and new tower
position vectors, Orca's `Print::apply` skips the changed value even though
`get_at` otherwise reuses entry zero. Extending those vectors with their first
entry before `Print::apply` preserved the explicit single-value settings in the
original sequential-job regression. A test that previously estimated the real
project with the first plate's tower position failed once the actual second
plate's saved position was used: the tower was outside the printable area.

A separate official Orca 2.5.3 CLI test forced the second plate's tower to
(300, 300) mm on the 256 × 256 mm bed and enabled the tower. The CLI rejected
the placement as partially outside the printable area. A prototype that moved
such a tower automatically therefore changed backend behavior for this input
and was removed. The regression now verifies that the wrapper also rejects the
invalid placement; the positive real-project test provides a valid tower
position for both plates. These observations do not establish that the CLI
always rejects invalid saved positions: its GUI-backed placement code contains
additional conditional relocation logic.
