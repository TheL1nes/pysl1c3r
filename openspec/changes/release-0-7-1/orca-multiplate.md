# Orca multi-plate comparison: issue #11

This investigation is incomplete. The initial tests below use candidate wheels;
the later published-wheel control does not establish physical print quality.

Review of commit `4425cda2` found that a plate translated to a printer bed
spanning -128 to 128 mm was still exported in the original positive coordinate
space. Its first object move was at (241.374, 179.798) mm despite the emitted
bed bounds. The corrected candidate accounts for the bed origin and accepts
zero as a valid shared-extruder-area center. Regression tests exercise shifted
256 mm and 220 mm beds and an extruder area centered at zero. Both shifted-bed
cases fail on the macOS CI wheel for `4425cda2`; the extruder-area case fails
on the intermediate local build before the zero-center correction.
For a 256 mm bed with a right-edge exclusion from X=200 to X=256, the
`a9ba224c` candidate rejected plate 2 because the model was too close to the
excluded area. Official Orca 2.5.3 on Linux also rejected a compatible copy of
the project (`a5e448f84213a71ad048d12f513a987a934f7b9ac11365a585db4628c873da6a`)
with that bed and exclusion. The printer profile SHA-256 was
`6dc4e069474ff0e93a1763c2ad64e1e6cce0eaabefe5cfb128535052b0d72b73`.
Other profile entries and the compatibility copy differ, so this is not a
fully matched configuration or a guarantee for other exclusion shapes. An
experimental change that moved the model away from this edge was removed;
the regression preserves the observed rejection.

A synthetic two-plate project exported by the wrapper contained no saved bed
dimensions (SHA-256
`7a881815c71e2f5f8c9e6bf1be83daaf12d8275b57c75aa817faf8b646b99a1f`).
On plate 2, the `4425cda2` Linux wheel first moved the model to (107.1,
105.1) mm, while official Orca 2.5.3 on Linux moved it to (202.3, 133.1) mm.
The upstream configuration creates the default printable area when the project
does not supply one. A macOS diagnostic binding using that default reproduced
the official first movement; a regression covers this missing-bed case. Both
exports rounded the estimated time to 2 m 44 s and material to 0.21 ml.
Their emitted configuration blocks differed in 13 entries, including preset
identifiers, flush matrix and inactive tower positions, so they are not a
fully matched configuration. In a control copy with a 256 mm bed recorded in
the project, both implementations first moved to (140.1, 143.1) mm. This
isolates a relevant metadata condition, not every possible placement difference.

For the saved-bed copy (SHA-256
`361d9a423d6130b2d9dcb70e3afc82852befa6d3e02f0cebeab638d44f0d8cf5`),
the Linux `4425cda2` wheel was also run with explicit metadata, flush matrix,
thumbnail and inactive tower settings selected so its emitted configuration
matched the official CLI export. The input tower coordinates differed between
the two runs. All 1,195 exported motion lines then matched exactly; the wheel's
estimate was 164.220064 s and 0.212400 ml, while the CLI footer rounded these
to 2 m 44 s and 0.21 ml. The wrapper and CLI G-code SHA-256 values were
`6baa488258c199d42fba6dc30a30c3d6b80aaa45f3f80f14048a4ef6155bee66` and
`905040e2f0fc86922654f32f9d92001b507d8aacb5d9dc7cae63a4fda58e8a6f`.
Matching emitted configuration and motion for this single-filament case does
not establish identical input settings or multi-material equivalence.

Pipeline 4840 built and tested commit `3b7b74df` on macOS arm64 (464 tests
passed). Its wheel SHA-256 is
`8ec67c1c0258f4aed9c0322aa696ed84aa527434d9bd08e14ca003f88345ad76`.
That wheel moved the missing-bed test object first to (202.3, 133.1) mm, as
the official Linux CLI did. Its repeated four-filament estimates and export
below matched at 5192.072841 s and 7.066406 ml. Its G-code SHA-256 was
`4ed1abc454b2460e00cc01be71f01e2176c8a264e17fb4af265ebda415a23b16`.
The wheel is a CI artifact, not a published release.

Pipeline 4841 tested commit `725751da` on macOS arm64 (464 tests passed).
The wheel SHA-256 is
`9b012dca01d1ef952cbaf529755000a1c9fc456be7eb1f291d03ac1cf8c74ee3`.
For the missing-bed project, its first object move was (202.3, 133.1) mm;
its estimate and export both reported 164.552246 s and 0.212400 ml. On the
four-filament control, two estimates and the export each reported 5192.199485 s
and 7.066406 ml; the export SHA-256 was
`596b15fa55204bde1da9ce81afa990216f6b524abf90e7684908a09f37bde48c`.
This is a CI candidate wheel, not a published release.

Pipeline 4841 also passed 464 Linux tests. Its Linux wheel SHA-256 is
`7aa31b1375bffc82c23e43f0d62a1ed0cabfd1ad916d1a2698e01b5eb1715f94`.
For the same four-filament project, two estimates and the export each reported
5193.393927 s and 7.066405 ml. Both platform exports placed the tower at
(126.503, 155.919) mm. The difference in print time between platforms was
1.194442 s; the platform outputs are not byte-identical.

With the same 370.85 × 284 mm target bed and reduced height used in the
four-filament control, the `3b7b74df` macOS wheel set the selected tower X
coordinate to 126.928 mm. The prior candidate and official 2.5.3 Linux CLI
export set it to 126.503 mm. Other emitted settings differ, so this control
does not establish complete configuration equivalence. The 0.425 mm shift
matches half the fractional bed width: the updated centering code used the
fractional width while the previous implementation used its integer value.
The upstream CLI converts bed width and depth to integers before centering.
An assertion on the existing four-filament test failed against the CI wheel;
using the integer dimensions with the bed origin made it and the other 19
plate tests pass on a local macOS diagnostic binding.

Pipeline 4836 built and tested commit `4425cda2` on macOS arm64 (458 tests
passed). Its wheel
SHA-256 is `9376b0693db7c4a7cf5969034472c58dadbe8263ffeb7000e3c34388be335aba`.
With the diagnostic settings below, two estimates and the slice result were
identical: 5192.199485 s and 7.066406 ml. This is a candidate wheel, not a
published release.

For an interim Linux comparison, the Orca native artifact built by job 25732
(SHA-256 `cfe797c7f582e69daca545c36c6f989e767327fb3db263522c7d2c9ebb4307f9`)
was overlaid on the prior Linux candidate wheel (SHA-256
`b014646be1150876eeb985108072d59e8294ed3c227d113fc51f16805d9fd6c3`).
On the same input and diagnostic settings, its two estimates and slice result
all reported 5193.393927 s and 7.066405 ml. The platform times differed by
1.194442 s; the emitted configuration blocks matched exactly, while the
Linux and macOS exports had 39,114 and 39,058 motion lines. This is an
assembled diagnostic environment, not the combined wheel built by Linux CI.
Its G-code SHA-256 was
`9bcb38cc0258e70ae9e4e2303e5e1607ff2045b350b2a50e4409370ba3e66f4c`.
The combined Linux wheel from job 25738 (458 tests passed), SHA-256
`b1d560d5ded93432c5f8061821b6cb83ee47eb478983e919b93ceedda2a87afa`,
reproduced the same estimates, material and motion lines. Its emitted
configuration block also matched the macOS wheel's block. Its G-code SHA-256
was `9f387b2c55733699354d2fc0bf5b3dc5d5d8f8bcebae2298cc8e87d90dfc3401`.
The 3 s test tolerance covers the observed 1.194442 s platform difference
and rounded upstream time for this fixture; it is not a general error bound.

With matching bed dimensions, height and exclusion area, the official 2.5.3
CLI's first object travel matched the candidate at (243.374, 154.238) mm; both
reported 1 h 26 m 32 s and rounded material totals of 2.63, 1.74, 1.08 and
1.62 ml. The CLI used a copy of the input project and 52 emitted configuration
entries differed, including filament identifiers and per-slot values. Tower
commands also differed. These observations therefore do not establish full
settings or G-code equivalence.

In a further macOS control, the two project objects and plate references were
swapped, moving the selected object from plate 2 to plate 1 while retaining its
plate-local position. Both projects had two plates; the temporary input SHA-256
was `370db2373481da0a5c4fff79bb1862e9ce934075122bae39e5485009b675ad32`.
The official CLI's plate-1 export and the candidate's plate-2 export had the
same 39,058 `G0`/`G1`/`G2`/`G3` lines beginning with a command and a space.
The official plate-2 export had 38,925 such lines; its first difference from
the candidate was move 331, in the tower wipe. Selected tower coordinates and
the emitted wipe distance, speed and retraction length matched. Upstream
`GCode.cpp` adds the plate origin when setting the end position but omits it
when storing that tool change's wipe path. The observation is consistent with
this omission, but swapping plates also changes project metadata, so it does
not isolate the source line or establish full configuration equivalence.

An isolated local macOS experiment used the same original project and settings
in three scratch bindings. With plate origin zero, the candidate produced
39,058 motion lines and estimated 5192.199485 s. Translating the model and
plate origin together by 444 mm produced 38,925 motion lines and 5192.465691 s;
its motion lines matched the official plate-2 export exactly. A third binding
kept the 444 mm translation and changed only the upstream wipe-path conversion
to add `plate_origin_2d`. It produced 39,058 motion lines and 5192.204254 s.
Against the zero-origin candidate, 55 motion lines differed numerically, with
maximum absolute differences of 0.001 mm in X/I and 0.00002 in E. This isolates
the omitted origin as the cause of the observed tower-wipe difference for this
input. The translated and patched bindings are experiments, not CI artifacts;
the result does not explain the separate Linux/macOS differences.

The Linux and macOS candidate wheels from pipelines 4829 and 4831 were run on
plate 2 of `kuwait-multiplate.3mf` with the same explicitly selected profiles,
four Generic PLA slots and one native thread. Linux reported 5277.679699 s and
7.066403 ml; macOS reported 5276.487640 s and 7.066405 ml. Each platform's
repeated estimates matched its export result. This diagnostic used modified
machine and tool-change scripts and a 370.85 × 284 mm build area; it does not
establish a general cross-platform error bound.

A control using both platform wheels from pipeline 4835 repeated that input
with one thread. With default wipe and arc fitting, Linux and macOS reported
5277.679699 s and 5276.487640 s. With `wipe=[False] * 4` and
`enable_arc_fitting="disabled"`, they reported 5313.465680 s and
5311.592679 s; each platform's two estimates matched its slice result. The
disabled-setting exports had identical G-code configuration blocks and zero
wipe markers, but 53,851 and 53,682 motion lines respectively. Their first
different movement was on the first layer, at the beginning of an outer wall:
Linux started at (186.311, 140.298) mm and extruded to (186.374, 140.238),
whereas macOS started directly at (186.374, 140.238). Both continued to
(186.441, 140.311). The difference therefore persists without wipe and arc
fitting in this control; it does not identify whether the earlier geometry,
seam selection or another step caused it. These wheels precede the plate
positioning change and are not release artifacts. Their SHA-256 values were
`b014646be1150876eeb985108072d59e8294ed3c227d113fc51f16805d9fd6c3`
(Linux) and
`0d3a4eef25367effe57201e6200e862f56ec2f8f7552f8c8ef3895573c4023f1`
(macOS). The corresponding disabled-setting G-code SHA-256 values were
`549e91c5e645dc65d80a5e97335bd5bde001cb0ce2b273416b8dd33e36edd3ae`
and `470080e3e62470b63347fecc5c9ac77cf9f481e754c4b7f8982d0f1d7102dd24`.

Changing only `seam_position` from `aligned` to `nearest` in that no-wipe,
no-arc control reduced the time difference from 1.873001 s to 1.028674 s
(Linux 5312.815322 s, macOS 5311.786648 s). Both platforms again repeated
their estimate exactly and matched it to their slice result. The emitted
configuration blocks matched; the first motion difference moved from the
first layer to the fourth, at an inner-wall start. The exports had 53,707 and
53,643 motion lines. This shows the output depends on the seam strategy for
this model, but does not prove that seam selection is the root cause or rule
out differences in the input to that step.

The official Linux 2.5.3 AppImage SHA-256 matched the GitHub release digest
`9f267beb0d6264d0326c888616d2a5a81461acb847de1c44a5a3178b3049b89a`.
The host lacked OpenGL and GTK/WebKit libraries; Ubuntu packages were
downloaded and extracted into a temporary directory, without installation,
and the executable was run against those libraries. The wrapper does not
acquire these dependencies.

Official Orca 2.5.3 on Linux and macOS sliced the same compatible 3MF
(`a5e448f84213a71ad048d12f513a987a934f7b9ac11365a585db4628c873da6a`)
and the same profile files. Their emitted configuration blocks matched exactly
and rounded per-filament volumes were 2.63, 1.74, 1.08 and 1.62 ml on both.
Their rounded total times were 1 h 26 m 33 s and 1 h 26 m 32 s; the exports
contained 38,981 and 38,925 motion lines. The first difference was on the
first layer, at an outer-wall start: Linux travelled to (243.310, 154.298) mm
and printed an arc to (243.374, 154.238), while macOS travelled directly to
the latter point. Both then printed to (243.441, 154.311). Linux output
SHA-256 was `85307bde469c388842e6437fe5d863756e23b70e436efd8a7e80ae162f13a695`;
macOS output SHA-256 was
`d47c212831c4fe5b9f1166e1c60b4f1826f2bc2e613abf91f202c0ffbd764456`.
This establishes a similar cross-platform toolpath difference in upstream
for this input, independently of the wrapper; it does not identify whether
geometry, segmentation, seam placement, or another upstream step causes it.

Repeating the official-application comparison with wiping and arc fitting
disabled produced identical emitted configuration blocks and zero wipe
markers. The Linux and macOS exports contained 53,850 and 53,682 motion
lines, with rounded total times of 1 h 27 m 9 s and 1 h 27 m 7 s. Their first
difference was again the first-layer outer-wall start at (243.310, 154.298)
versus (243.374, 154.238) mm. Thus the corresponding wrapper observation also
occurs in upstream without wiping and arcs. For this first wall, the shared
vertices match; the Linux endpoint lies within 0.0003 mm of a segment printed
by macOS, and the macOS endpoint lies within 0.0002 mm of a segment printed
by Linux. The exported G-code is rounded to 0.001 mm. This indicates different
start and end positions on that contour, but does not establish that the
remaining contours or the pre-G-code geometry are identical. Linux output SHA-256 was
`c07abdac551e8cec5f4afac6a2c5edf0d5a3bf8d042ddfa0681c326b089b0f29`;
macOS output SHA-256 was
`2cd5e4d401b422fcadd91463f7e87bdfb66a26ba80223639ff148683ba2f0071`.

Earlier diagnostic builds of the 2.5.0 backend recorded identical perimeter
polylines before G-code generation on this model, but differing seam starts.
They also showed that the platforms' `std::shuffle` implementations gave
different orders to the seam-visibility mesh decimator; replacing that shuffle
in both diagnostic builds reduced, but did not eliminate, the time difference.
The detailed controls and their limitations are recorded in
[issue #11](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/11). Those
results identify contributing behavior in that version and input; they do not
prove the entire 2.5.3 difference has the same cause.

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

## Published 0.7.1 wheel control

The published Linux x86_64 and macOS 27 arm64 wheels were installed in clean
Python 3.12 environments. Their SHA-256 values were
`5d34e847be6145ecbb3df1a7f0568bc29876e202f168c9df4dfa1c1ef8b86a98`
and `4a917a5f03c12b7a180b4ac5bc2fbde93be651923c1248ba105877c8ec9d1f26`.
Both ran two estimates and one export of plate 2 of the original
`kuwait-multiplate.3mf` (SHA-256
`09e1ae5f4c9fb0e90a3393821bb7312eeb4ab10d1c1fbf439ef863c7c6ebabbb`).
The test used one native thread, a 256 × 256 × 256 mm bed without excluded
areas, P1P 0.4 mm, 0.20 mm Standard, four Generic PLA slots, textured PEI and
an enabled prime tower at (15, 150) mm. Machine-start and tool-change G-code
were empty. `raft_first_layer_expansion`, `internal_solid_filament_id`,
`sparse_infill_filament_id`, `outer_wall_filament_id` and
`tree_support_wall_count` were set to zero.

Each platform's two estimates matched its export result. Linux returned
5164.286237 s and 7.411283388 ml; macOS returned 5162.937115 s and
7.411282955 ml. Their G-code configuration blocks were byte-identical;
the G-code SHA-256 values were
`19760ac7014adbb79842e631dc586ee620eb60d15404b213e9469e49d8b82b35`
and `9c0524936921a89859f76b8cb98c3df4a3117339065b4f97cf3ded3366c9bc51`.

Official Linux OrcaSlicer 2.5.3 (AppImage SHA-256
`9f267beb0d6264d0326c888616d2a5a81461acb847de1c44a5a3178b3049b89a`)
used a copy of the project changing only `raft_first_layer_expansion` from
`-1` to `0`, with the same resolved profile inputs and explicit overrides.
The CLI also substituted `ensure_vertical_shell_thickness=enabled` with
`ensure_all` and reported no bed relocation. The copy's SHA-256 was
`ce2abedd827b4c1335e3492a2117f70d49fd002ad002faaf5fd138192ac03577`.
The official export reported 1 h 26 m 4 s and per-filament volumes
2.90, 1.76, 1.09 and 1.66 ml, matching the Linux wheel's rounded footer.
The first annotated object's extruding endpoints had bounds X 131.134–132.047
and Y 147.814–149.620 mm in all three exports. The official G-code SHA-256 was
`0943f4eccb6ae199a5fb9e63758551b7bcb3c3763adcde9c9a5c0aa701d708a8`.

The Linux wheel and CLI configuration blocks differed in 16 entries, including
filament vector fields and preset metadata. Excluding comments and progress
commands, their exports contained 41,414 and 41,366 commands; the first
observed difference was a retraction in a wipe region. In annotated object
blocks, the first observed difference was an X coordinate of 131.743 versus
131.744 mm. These inputs and configurations are not identical, and this one
control does not establish a general tolerance or the cause of the differences.

A further Linux wheel run used the same compatibility-copy input as the CLI
and explicitly aligned those 16 emitted configuration entries. In addition to
the settings above, the four mixed-filament flags and gradients were disabled,
their component and gradient strings were empty, and pellet flow coefficients
were `0.4157`. Drying limitations were `["1", "0"] * 4`, temperatures were
`[45] * 16` and times were `[12] * 16`. Compatible printers contained P1P;
the compatibility and inheritance expression lists were empty strings, and
the different-settings list contained `enable_prime_tower` and empty strings.
The exported configuration blocks were then byte-identical
(SHA-256 `7b1f0803ec10cb0d87e01f38ad8469975072ecfb36db91392e2d4aab51d075dc`,
without a trailing newline). The wheel still emitted 41,414 non-comment,
non-progress commands versus the CLI's 41,366; the first difference remained
the retraction in the wipe region. The wheel's estimate was 5164.286237 s and
7.411283388 ml, and its G-code SHA-256 was
`6fdfc8a6c6142a557deff1db88ca1c1d70f1eebd43af08ecc3c12586c00e69da`.
Matching emitted fields does not prove that the two execution paths used
identical internal state or explain the remaining path difference.

A plate-placement control moved both project objects by 307.2 mm in opposite
X directions and swapped their plate references, placing the selected object
on plate 1 at the same local coordinates. The modified project SHA-256 was
`74cd60949825563a4cb30e05f1be28391ffa1e1c982c03f57aadedb5c8f0e2e8`.
With the same CLI profiles and overrides, the plate-1 export's configuration
block matched the wheel's, and all 41,414 commands matched after excluding
comments and progress commands. Its G-code SHA-256 was
`b9b308fec8edb4fa0864ee1766306c42dd925a7879b750438dcf19b6692fad0c`.
This supports the earlier plate-origin finding for this case. Swapping the
objects also changes project metadata, so this control alone does not isolate
the underlying implementation difference.
