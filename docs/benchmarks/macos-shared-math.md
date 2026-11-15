# Shared math-library measurements on macOS

On an Apple M5 Max with macOS 27.0 and Python 3.12.16, the current static
candidate was compared with an overlay containing the newly built shared GMP,
MPFR and NLopt Prusa and Orca bindings. Both used the same Python code,
profiles and `CaliCat_Platform.stl` (SHA-256
`48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`).
The shared wheels were built from the current branch using an external
dependency prefix and a restored Orca build cache; they are not clean builds.

Each backend ran in a separate process with default profiles, two native threads
and `release_memory=True`. Each process performed 30 estimates. The table shows
the median wall and process CPU time for the last 29 estimates and the
process-wide peak RSS. Prusa SLA was measured three times per variant, in
alternating order; its ranges cover those three processes. Other processes were
running and CPU frequency was not controlled.

| Backend | Libraries | Warm wall median (s) | Warm CPU median (s) | Peak RSS (MiB) |
| --- | --- | ---: | ---: | ---: |
| Orca | Static | 0.0475 | 0.0839 | 111.52 |
| Orca | Shared | 0.0476 | 0.0840 | 111.52 |
| Prusa FDM | Static | 0.0123 | 0.0205 | 102.00 |
| Prusa FDM | Shared | 0.0122 | 0.0204 | 102.31 |
| Prusa SLA | Static | 0.3731–0.3771 | 0.6968–0.7062 | 243.81–253.44 |
| Prusa SLA | Shared | 0.3732–0.3780 | 0.6985–0.7068 | 247.58–258.22 |

All 300 estimates succeeded and the material and time fields agreed between
the two builds within `1e-7` relative or `1e-6` absolute tolerance. These
results do not establish physical print accuracy. Python startup and imports
are outside the measured wall and CPU times. The peak includes the whole
process. Both variants ran in a sandbox without network or Homebrew access.

The Prusa native archive grew from 27.053 to 27.553 MiB and its uncompressed
native libraries from 81.148 to 82.008 MiB. The Orca archive grew from 22.064
to 22.563 MiB and its uncompressed native libraries from 61.761 to 62.637 MiB.
The shared builds bundle separate copies of the four math libraries in each
backend; both copies are loaded when both backends are imported. These are
native archive sizes, not complete wheel sizes. The archives also differ in
included license files. The sample does not establish a RAM or speed benefit.

The command was `python scripts/benchmark_runtime.py MODEL --engine ENGINE
--repeat 30 --threads 2 --build-label LABEL --output OUTPUT`. The SLA repeats
used the same command in fresh processes. Raw records remain in the local
benchmark work directory and are not part of this report.
