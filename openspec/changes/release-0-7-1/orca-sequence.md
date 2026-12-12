# Orca sequential jobs: issue #14

The published 0.7.0 Linux x86_64 and macOS arm64 wheels both reject the first
job from #14 when its four filament profiles are supplied explicitly. The
project contains an empty `filament_notes` vector; the profile merge resizes
it without a default and raises `ConfigOptionVector::resize(): No default
value provided`. This prevents the published wheel from reaching the second
job, independently of the original crash.

The regression retains the original project, plate, P1P settings, four Generic
PLA profiles, box geometry, two Prusament PLA slots, soluble process, support
slots, tower position and `threads=2`. The released wrapper no longer exposes
the historical CORE One MMU3 printer and soluble process profile names. The
second job therefore calls the released native binding with resolved snapshots
of those profiles, rather than claiming that the current public wrapper accepts
those names. The snapshots in `src/tests/test_data/profiles/orca-issue-14` were
resolved from the Orca Prusa profiles at commit `b605d36`, including their
inheritance. A second wrapper job uses the currently supported CORE One profile.
The sequence runs with memory release both enabled and disabled, as in #14,
and checks that a valid export succeeds after an invalid filament assignment.

The Orca source pinned by 0.7.0 (`40c05129f566f3aef354ef4f9a6b3761fc678365`)
already checks `tool_ordering.has_wipe_tower()` before passing the fake tower
to the conflict checker, matching the upstream fix identified in #14. The
original 2.5.0 crash was reported against a local test build, not a released
artifact. On each published 0.7.0 wheel, the original second job succeeds in
isolation. Source inspection alone does not establish that the released
sequence runs: the profile merge must first be corrected and the regression
run against fresh Linux and macOS artifacts.

A macOS arm64 test binding rebuilt from the corrected `runtime.cpp` and the
existing 0.7.0 native build passes the original native sequence, estimate and
export, and the current-profile wrapper job. The related plate and material
tests also passed (10 tests). This local build is not a release artifact.

Pipeline 4826 built and tested a macOS 27 arm64 wheel containing the fix:
441 tests passed. The wheel SHA-256 is
`a67baeb42eeffa2f983bcf36bda2eba03ad77c64d2a5385fc7df02e1806e160e`.
The expanded sequence, including both memory-release settings and recovery
after a rejected assignment, also passed against that installed wheel in two
separate subprocess tests.

Pipeline 4829 passed 442 tests on each platform with the expanded sequence and
100% reported coverage. Its Linux x86_64 wheel has SHA-256
`d09b0381890d1ceaea8cb38768b28adb3507bfd462cb92bd5ee9b1a9890b4a60`;
its macOS arm64 wheel has SHA-256
`861c29787efee7b38325205d554e7e1ada83434aac119666621a7b2de808a272`.
Both memory-release cases were also run against the extracted Linux wheel.
These are CI candidate artifacts, not published 0.7.1 wheels.

## Published 0.7.1 wheels

The sequence was repeated in subprocesses against the published Python 3.12
wheels: Linux x86_64 SHA-256
`5d34e847be6145ecbb3df1a7f0568bc29876e202f168c9df4dfa1c1ef8b86a98`
and macOS 27 arm64 SHA-256
`4a917a5f03c12b7a180b4ac5bc2fbde93be651923c1248ba105877c8ec9d1f26`.
Both memory-release settings completed the multi-plate estimate, original
profile-snapshot job, rejection of an invalid material assignment, subsequent
valid export and current-profile estimate on each platform.

The multi-plate estimate returned 9.1899887 g on Linux and 9.1899874 g on
macOS. These runs cover the recorded sequence and recovery; they do not prove
that all combinations of projects and profiles are free of native failures.
