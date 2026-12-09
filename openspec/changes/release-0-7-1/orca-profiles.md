# Orca CORE One profiles: issue #10

After the profile update, a four-filament 3MF sliced with explicitly selected
Generic PLA profiles still returned the project's Bambu PLA profile names and
`GFA00` identifiers. The selected profiles contain `OFDSrzZ8`. The same stale
metadata appeared in the exported G-code. Explicit printer and process names
were also empty. The wrapper now applies the selected profile metadata when
those profiles take priority; explicit settings still override it, and an
unknown filament identifier is represented by an empty string. A regression
covers the project assignments and four selected filament slots. On macOS,
the same multi-plate estimate with explicit metadata retained its previous
result of 5162.937 s and 9.189991 g; this check covers one project only.
All 37,967 movement commands matched the export without the metadata
overrides. Pipeline 4906 passed the metadata regression on Linux and macOS;
the multi-plate comparison with upstream remains subject to the configuration
and movement differences recorded below.

The published 0.7.0 wheel uses a 40° support threshold for the CORE One 0.4
mm / 0.20 mm SPEED profile. The profile in pinned Orca revision
`40c05129f566f3aef354ef4f9a6b3761fc678365` specifies 35°. With supports
enabled for `75mm_frances (1).stl` (SHA-256
`b6a6553b317714bc9271d7194ae35b3a4dbd29ce387ccc8f8a9c20b94b577e14`),
the published profile estimated 2.6771 g of supports on Linux, while an
explicit 35° override estimated 2.6626 g. On macOS, the corresponding values
were 2.6771 g and 2.6626 g. The 35° estimate and movement commands also matched
the profiles resolved by the pinned Orca backend on each platform.

Changing this threshold does not make the entire profile match Orca 2.5.3.
Other effective settings and vendor presets differ, including filament and
machine settings; those are covered by the separate open task 3.5. The
regression checks the effective threshold and support estimate for this model,
not every profile or printing configuration.

## Remaining profile investigation

On macOS arm64, a diagnostic build used the pinned backend's preset resolver
for the CORE One machine, process and filament. The existing profile and
support-estimate regressions passed with those resolved values. A Prusa 3MF
also retained explicit 0.1 mm layer height and disabled supports. These checks
do not establish parity for other profiles or project settings.

Not every currently accepted profile name exists in the pinned backend's
vendor manifests. For example, 139 of 146 accepted Prusa filament names and
150 of 212 accepted Elegoo process names were absent. Replacing the bundled
manifests directly would break those accepted names.

The diagnostic resolver successfully resolved all 1,049 accepted profile
names that also occur in those manifests: 694 Bambu, 238 Prusa and 117 Elegoo.
Their serialized values were strings or lists of strings. Storing all 1,049
resolved profiles would take about 11.4 MB uncompressed or 2.8 MB when each
file is compressed separately; this is a data-size estimate, not a measured
wheel-size change. Profiles absent from the upstream manifests still need
their existing definitions preserved.

A local package-copy experiment replaced seven existing profile JSON files
with backend-resolved data and left the Python implementation unchanged. The
CORE One profile and support tests passed, as did the Bambu two-material test
with the tower moved to Y=120 mm. This covers those specific profiles only; it
is not a tested release artifact or a complete profile update.

A second package-copy experiment used the existing profile inheritance code
to share one resolved base per vendor and profile type. Resolving each of the
1,049 matched profiles through that code reproduced the corresponding full
snapshot values, excluding profile metadata. Those profiles and nine bases
occupied 4.39 MB uncompressed and about 1.08 MB individually compressed;
the corresponding old leaf files occupied 1.32 MB and about 0.44 MB. This
is an estimate of changed data size, not a built-wheel measurement. Four
targeted macOS tests passed, including the two-material test with the tower
moved. The remaining full-suite failures and upstream time comparison below
still apply to this approach.

With the two changed numerical expectations adjusted to the observed profile
results and the two-material tower moved, the package-copy test run completed
with 476 passed and one Linux-only skip on macOS. This was an exploratory run
without coverage, not CI or independent confirmation of the time estimate.

A broader macOS package-copy experiment replaced all 1,049 matched profiles
and moved the tower in the two-material fixture. The test run had 472 passes,
one Linux-only skip and four failures. One unit test exposed missing profile
metadata in the diagnostic serialization; retaining the upstream metadata
made that test pass on rerun. Three failures concerned fixed expectations for
the same multi-plate project: one print-time check and two checks of its
material estimate. With the supplied profiles and settings, its material
estimate changed from 8.7623 g to 9.1900 g and its time from 5192.20 s to
5163.89 s. The effective configurations differed in 125 fields. These numbers
have not yet been independently compared with the upstream executable, so
the expected results must not simply be replaced.

A first official macOS Orca 2.5.0 CLI run with the resolved Bambu profiles and the
compatible copy of the project did not provide that comparison: despite
four filament profiles and an enabled tower in the supplied settings, the
CLI disabled the tower after filament mapping. Its 4.1062 g result therefore
does not use the same effective configuration as the wrapper's 9.1900 g run.
The CLI deduplicates supplied filaments by profile name; giving the four
identical profiles distinct diagnostic names kept the tower enabled. For the
compatible project copy, both tools then reported 9.19 g to two decimal
places. With matching 256 mm bed dimensions and an empty exclusion area, the
wrapper estimated 5162.94 s and the official CLI reported 5205.71 s. Their
G-code configuration blocks still differed in 24 entries and contained
37,969 and 37,902 movement commands respectively. Matching mass alone does not
establish matching settings, paths or print time.
The differing configuration entries include printer and filament identifiers,
filament metadata, `pellet_flow_coefficient`, and the serialized lengths of
small-support speed settings. Their effect on the time difference has not been
isolated.
The same CLI procedure with the previously bundled profiles gave 8.7623 g
and 5112.89 s, compared with the wrapper's 8.76235 g and 5166.56 s on the
same compatible project and bed. The time discrepancy also occurs before the
profile update, although its direction differs. The CLI and wrapper still
emit different settings, so its cause and the extent to which profile
changes contribute remain unconfirmed.

Each 2.5.0 run was repeated three times with identical reported weight
and time. Disabling wiping kept the discrepancy: with the new profiles the
wrapper reported 5150.50 s and the CLI 5192.83 s; with the old profiles they
reported 5155.36 s and 5101.23 s respectively. The new-profile G-code still
differed in Z-hop and travel commands with wiping disabled. This excludes
wiping alone as the explanation; it does not identify a root cause.
For the new profiles, the generated G-code reports a first-layer time of
1 minute 24 seconds in the wrapper and 0.641184 seconds in the CLI output,
both with and without wiping. These are reported values, not independent
measurements, and do not by themselves explain the total-time difference.

That application was version 2.5.0, not the pinned 2.5.3 backend, so the
time differences above do not establish a discrepancy with the pinned CLI.
Repeating the new-profile comparison with the official 2.5.3 macOS application
required `--allow-newer-file` for this Bambu 3MF and emitted a warning that
`ensure_vertical_shell_thickness` was normalized. The wrapper and 2.5.3 CLI
reported identical per-filament masses to 0.01 g and rounded total times of
1 h 26 m 2 s and 1 h 26 m 3 s. Their first-layer times both rounded to
1 m 24 s. The configuration blocks still differed in 21 entries, including
profile identifiers and filament metadata, and the exports contained 37,967
and 37,905 motion lines. The first changed block follows `WIPE_TOWER_END`:
the wrapper emits six wipe movements where the CLI emits one. This resembles
the plate-origin issue isolated in `orca-multiplate.md`, but the present
comparison does not isolate its cause. This comparison therefore does not
prove identical effective settings or toolpaths. The CLI G-code SHA-256 was
`35e9adeb387dacd21fe534cb39c746f401a9274e9673bf25fb1e735613bb1f38`.
With wiping disabled, both rounded to 1 h 25 m 50 s and retained the same
per-filament masses to 0.01 g. The wrapper and 2.5.3 CLI produced 34,927 and
34,925 motion lines respectively. The first differing movement is 0.001 mm in
X; a later block uses different Z-hop commands. A further control selected
Normal Lift and disabled wiping, using the current machine and filament profiles
for both runs. The wrapper reported 5143.280 s and 9.189991 g; the 2.5.3 CLI
reported 5143.310 s and 9.19 g. The exports had 35,137 and 35,129 motion
commands. Some travel and Z movements were combined in one export and emitted
separately in the other. Their emitted configuration blocks matched for Z-hop,
wiping and printable area, but differed in 20 fields, including filament
metadata and pellet flow coefficient. The remaining movement differences are
not attributed to a specific cause.
The CLI G-code SHA-256 for the preceding wiping-disabled run was
`15571966300a0a7ccdec946a768b50ab20718db257972f54100f37e634b96e96`.

In the bundled manifests, none of the accepted profile names absent from the
pinned manifests inherits from one of the 1,049 matched accepted profiles.
That check covers the current inheritance graph only; retained profiles still
need behavior tests before replacing any shipped data.

A local data-update prototype resolved the 1,049 matched profiles in one
native process and wrote their values using the existing inheritance format.
Reading them back through `generate_inherits_system_file` reproduced all
1,049 native results, excluding profile metadata. All 319 accepted names
absent from the newer vendor manifests retained their previous resolved
settings; this check included the repaired AliZ bases. Two consecutive updates
produced the same SHA-256 over the profile JSON files. These are local macOS
checks; the update tool and candidate wheel still require review and CI.

The initial prototype lost inherited filament identifiers. Resolving the
upstream inheritance before writing metadata now preserves `name`, `type`,
`instantiation`, `setting_id`, and `filament_id` for all 1,049 matched
profiles. The upstream filament identifiers differ from the previously bundled
values for 589 profiles. One regression covers the inherited Generic TPU
identifier and the Linux multi-material and 3MF assignment tests pass with
the updated data. This does not establish compatibility of every existing
project or external AMS integration with the changed identifiers.

In a separate Bambu P1P two-material test, replacing the bundled profiles with
the backend-resolved profiles caused the prime tower to extend beyond the bed.
The upstream PLA and PETG profiles provide different
`filament_adhesiveness_category` values (100 and 300); adding that field alone
reproduced the error. Moving the test's tower from Y=220 to Y=120 mm allowed
the two-material test to pass. Updating profiles must therefore exercise
multi-material placement rather than assuming old tower coordinates remain
valid. The same existing two-material test failed with the updated profiles
on Linux because its tower was partially outside the printable area. The five
AliZ filament estimate regressions passed with the updated Linux data.

The resolver diagnostic loaded both the installed Orca extension and a
separately built diagnostic extension. Its resident memory rose from about
99 MiB to 188 MiB after loading the Prusa vendor profiles. Reusing the
resolved vendor bundle reduced the three-profile lookup from about 0.27 s on
the first lookup to 0.002 s on a second lookup. These are single-process
diagnostic measurements on one Mac, not package benchmarks. Caching, memory
retention, thread safety and changes to profile files still require evaluation.

## Updating the profile data

With the pinned Orca source and its native dependencies prepared, build the
resolver with CMake and run the update from the repository root:

```sh
cmake -S src/native/tools/orca -B build/orca-profile-tool -G Ninja \
  -DSLICER_ENGINE_SOURCE="$ORCA_SOURCE" -DCMAKE_PREFIX_PATH="$ORCA_DEPENDENCIES"
cmake --build build/orca-profile-tool --target orca_profile_resolver -j1
uv run python scripts/orcaslicer/update_profile_data.py \
  "$ORCA_SOURCE" build/orca-profile-tool/orca_profile_resolver
```

The resolver uses the pinned backend's config semantics. The update rejects
another revision or locally modified upstream profile data, and preserves
existing names absent from the pinned manifests. On macOS the resolver was
configured and compiled through this CMake target; linking reused native
libraries from the runner's existing build. A clean native tool build remains
to be verified.

With the updated Bambu P1P machine, 0.20 mm Standard process and Generic PLA
filament profiles supplied to both the wrapper and official Orca 2.5.3 on
macOS, a separate CaliCat STL estimate returned 688.193877 s and 2.134203 g.
The CLI export statistics reported 688.194 s and 2.1342 g. This is a
single-model, single-filament check; the multi-plate differences above remain.
Both G-code exports contained 4,839 motion commands in the same order. Their
numeric parameters differed only in Y: 2,748 values were 0.001 mm greater
in the wrapper output, and 1,225 matched. This comparison does not establish
parity for the multi-plate case.
