# Upstream comparison for 0.6.1

This report predates the `pysl1c3r` rename. Reproduce it with the scripts from the 0.6.1 checkout and the `slicer_engine` distribution used in that release.

Executed on 2026-11-09 on Linux x86_64 with Python 3.12.14. **18/18 comparisons passed** with matched profiles, placement and a two-CPU reference limit. The package estimators used two native threads. This checks agreement with full slicing, not physical print accuracy.

## Method

- Three existing corpus models: `CaliCat_Platform.stl` (156 input triangles), `cap.stl` (179,770) and `75mm_frances (1).stl` (232,539). Inputs come from `src/tests/test_data/raw_data/fdm_stls`.
- Prusa FDM, Orca FDM and Prusa SLA; automatic supports both disabled and enabled. SLA also disables/enables the pad with that switch. Other profile parameters retain the bundled defaults.
- Prusa FDM profiles: Bambu Lab P1P / P1P Standard - 0.20mm / Bambu PLA. Orca profiles: Bambu Lab X1 0.4 nozzle / 0.20mm Standard @BBL X1C / Bambu PLA Basic @BBL X1C. SLA profiles: Anycubic M7 Max / 0.05 Normal @ANYCUBIC M7 MAX / Generic Resin @M7 MAX 0.05.
- Reference paths export complete G-code or SL1, including SLA rasterization at 256×256 pixels. No comparison invokes the CLI `--estimate` extension. Reference CLIs were built from the pinned upstream revisions below with the earlier estimate extension present; these were not pristine vendor release binaries.
- Prusa receives an explicit bed center and `--dont-arrange`. Its three INI profiles are merged in load order before the single CLI load: upstream normalizes each partial file independently and can dereference a missing `nozzle_diameter` in a partial print profile.
- Orca receives a translated copy of each STL with its XY bounding-box center at the configured bed center. Both the library and CLI read that same copy. CLI arrangement, orientation and rotations are explicitly disabled. Mesh scale and topology are preserved; binary coordinates retain STL float precision.
- Every reference process is restricted to the same two allowed CPUs with `taskset`. Prusa also receives `--threads 2`. Replaying full reference exports uses the recorded native estimates; reference commands and their exported files are retained per case.
- FDM tolerances are **0.0051 g**, **0.0051 ml** and **1.01 s**, covering one-filament footer rounding to two decimals and whole seconds. SLA tolerances are **0.00001 g**, **0.00001 ml** and **0.00001 s**, covering archive statistics rounded to six decimals. Tolerances were set before the corpus comparison and were not widened after failures.
- SLA archive volume is converted to grams using `material_density` from the exported `prusaslicer.ini`. Default SLA density here is 1 g/ml. Model/support role weights are not independently available in the reference files; the table checks totals and time. Separate library integration tests compare estimate and slice results, including role usage.

## Results

Deltas are library minus reference. Time columns describe predicted print time, not computation time.

| Engine | Model | Supports | Library g | Reference g | Δ g | Δ ml | Δ seconds | Result |
|---|---|---|---:|---:|---:|---:|---:|---|
| orca | CaliCat_Platform.stl | off | 2.401860481 | 2.400000 | +0.001860481 | -0.003761509 | +0.928040 | PASS |
| orca | cap.stl | off | 48.195008108 | 48.200000 | -0.004991892 | +0.000006725 | +0.219727 | PASS |
| orca | 75mm_frances (1).stl | off | 2.195633983 | 2.200000 | -0.004366017 | +0.002566666 | +0.326172 | PASS |
| orca | CaliCat_Platform.stl | on | 2.401860481 | 2.400000 | +0.001860481 | -0.003761509 | +0.928040 | PASS |
| orca | cap.stl | on | 49.647263069 | 49.650000 | -0.002736931 | +0.002590035 | -0.034180 | PASS |
| orca | 75mm_frances (1).stl | on | 7.501292563 | 7.500000 | +0.001292563 | +0.003406841 | +0.234131 | PASS |
| prusa-fdm | CaliCat_Platform.stl | off | 2.442906038 | 2.440000 | +0.002906038 | +0.000085514 | +0.502197 | PASS |
| prusa-fdm | cap.stl | off | 52.038697503 | 52.040000 | -0.001302497 | -0.003308465 | +0.883301 | PASS |
| prusa-fdm | 75mm_frances (1).stl | off | 2.329007002 | 2.330000 | -0.000992998 | -0.001768546 | +0.358398 | PASS |
| prusa-fdm | CaliCat_Platform.stl | on | 2.442906038 | 2.440000 | +0.002906038 | +0.000085514 | +0.502197 | PASS |
| prusa-fdm | cap.stl | on | 52.805555498 | 52.810000 | -0.004444502 | -0.004874599 | +0.316406 | PASS |
| prusa-fdm | 75mm_frances (1).stl | on | 3.367895012 | 3.370000 | -0.002104988 | -0.003955636 | +0.519165 | PASS |
| prusa-sla | CaliCat_Platform.stl | off | 1.867801828 | 1.867802 | -0.000000172 | -0.000000172 | +0.000000 | PASS |
| prusa-sla | cap.stl | off | 60.755345531 | 60.755346 | -0.000000469 | -0.000000469 | +0.000000 | PASS |
| prusa-sla | 75mm_frances (1).stl | off | 1.646407500 | 1.646407 | +0.000000500 | +0.000000500 | +0.000000 | PASS |
| prusa-sla | CaliCat_Platform.stl | on | 3.306901574 | 3.306902 | -0.000000426 | -0.000000426 | +0.000000 | PASS |
| prusa-sla | cap.stl | on | 69.224640804 | 69.224641 | -0.000000196 | -0.000000196 | +0.000000 | PASS |
| prusa-sla | 75mm_frances (1).stl | on | 3.523256703 | 3.523257 | -0.000000297 | -0.000000297 | +0.000000 | PASS |

## Why placement and CPU limits matter

Orca CLI initially rotated the asymmetric model during automatic arrangement, changing support geometry. Matching profiles alone therefore compared different print scenes.

With placement matched but CPU count unrestricted, the reference Orca export for `75mm_frances (1).stl` reported 7.54 g and 40 min 10 s, while the two-thread library reported 7.501293 g and 40 min 2.234131 s. Restricting the CLI to two CPUs produced 7.50 g and 40 min 2 s. Prusa SLA on the same model reported 3.521002 ml without that affinity limit, versus 3.523257 ml with it; the library reported 3.523256703 ml. These differences exceed file rounding and demonstrate thread-sensitive support generation in this reference environment. This audit does **not** establish invariance across thread counts or equivalent behavior on other builds.

## Reproduction

Use an installed 0.6.1 wheel and the matching reference executables. Run from the repository root:

```bash
comparison_cpus="$(python -c 'import os; print(",".join(map(str, sorted(os.sched_getaffinity(0))[:2])))')"
python scripts/compare_upstream.py --engine prusa-fdm --executable /path/to/prusa-slicer \
  --command-prefix "taskset -c $comparison_cpus" --output build/comparison/prusa-fdm \
  src/tests/test_data/raw_data/fdm_stls/CaliCat_Platform.stl \
  src/tests/test_data/raw_data/fdm_stls/cap.stl \
  "src/tests/test_data/raw_data/fdm_stls/75mm_frances (1).stl"
```

Repeat with `--supports`, and with `--engine prusa-sla` or `--engine orca` and its executable. For a containerized reference, use a prefix containing `docker run`, mounts for the input/profile/output paths, the reference image name, then `taskset -c ...`. The recorded commands used the existing Ubuntu 24.04 reference build environment. Generated `comparison.json` files include typed results, source/scene/executable/profile hashes, the full command, deltas and tolerances. The script exits nonzero for any failed comparison.

## Source identity

- PrusaSlicer 2.9.4: `69c8e569410efe82259e706cd09a05ea82da9359`.
- OrcaSlicer 2.3.1: `f2d10a0b5760c142e532e09f26fabd485579234c`.

| Reference executable | SHA-256 |
|---|---|
| orca | `5a3f8c0f2a8c93d3ea3155920f74cea966526a14a7e6cd072b40546027a0dba3` |
| prusa-fdm | `4f7932cf5b9eb573badc2a5e6b07f1ee5fca7322f6a180a2218fb7c6a158b679` |
| prusa-sla | `4f7932cf5b9eb573badc2a5e6b07f1ee5fca7322f6a180a2218fb7c6a158b679` |

| Original model | SHA-256 |
|---|---|
| 75mm_frances (1).stl | `b6a6553b317714bc9271d7194ae35b3a4dbd29ce387ccc8f8a9c20b94b577e14` |
| CaliCat_Platform.stl | `48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b` |
| cap.stl | `ac846489d96529e820d5f4e1618b8f191e68406bf763dcfad122f4a8269a33ae` |

Profile hashes below follow native load order: printer, print/process, material/filament. Orca support settings are included in the resolved process profile.

```json
{
  "orca, supports=False": [
    "dd29ddaa9705946c560c335aee7df0d011c5df7925d05f5a836210e449562f57",
    "976c7f735765d565aef9d019d85cecaa9adbde164ad698d4d93dff553b7e3e70",
    "345f868764218f95837f9432a160d69443d7626591899af0827989b16262106e"
  ],
  "orca, supports=True": [
    "dd29ddaa9705946c560c335aee7df0d011c5df7925d05f5a836210e449562f57",
    "90ed2fbc5d96f796922566ca7d02a73e9994fb456400db50c0942c6e8627c78b",
    "345f868764218f95837f9432a160d69443d7626591899af0827989b16262106e"
  ],
  "prusa-fdm, supports=False": [
    "e223af4955766e44dc91d264b9e1dc59fb239431c2933c6b937b9ce21a51bc49",
    "0722befefa848b7b6b26df8aa2493ac0275f087332164503027725421a8fb699",
    "63370518a0ed6aeb65192729a525e9dbcc9c0dcb0c000e9c3540bf138da45142"
  ],
  "prusa-fdm, supports=True": [
    "e223af4955766e44dc91d264b9e1dc59fb239431c2933c6b937b9ce21a51bc49",
    "0722befefa848b7b6b26df8aa2493ac0275f087332164503027725421a8fb699",
    "63370518a0ed6aeb65192729a525e9dbcc9c0dcb0c000e9c3540bf138da45142"
  ],
  "prusa-sla, supports=False": [
    "478dfedcada1bea6feb315264b93f79e6c2781cbcb2d81fb6ed1d702f6583fa8",
    "b38e839bbd68f363277c0ef9f68cec4a7f6bfd4079097c8a50b4ddf1cf94a243",
    "0ee2a483ec37d5bbb0541ac11a17ef5385844207e4c01525927cd84faa9ec895"
  ],
  "prusa-sla, supports=True": [
    "478dfedcada1bea6feb315264b93f79e6c2781cbcb2d81fb6ed1d702f6583fa8",
    "b38e839bbd68f363277c0ef9f68cec4a7f6bfd4079097c8a50b4ddf1cf94a243",
    "0ee2a483ec37d5bbb0541ac11a17ef5385844207e4c01525927cd84faa9ec895"
  ]
}
```

Raw audit records are under `.cache/settings-contract/matrix/<engine>-supports-<True|False>/<model-index>/`; each contains `comparison.json`, reference logs, profiles and full export files. The source models remain in the existing corpus. The comparison script and this report live in the repository; the raw cache is reproducible local output.

Python validation after the settings fixes: **97 tests, 100% library Python coverage**, installed-wheel Pyright **0 errors / 0 warnings**, Ruff and all seven import-layer contracts passed. Native artifact keys remain unchanged by these Python-only fixes.

macOS validation awaits [local execution](macos-validation.md). Physical-print measurements are outside the wrapper's release acceptance criteria. No physical or macOS validation is claimed by this report.
