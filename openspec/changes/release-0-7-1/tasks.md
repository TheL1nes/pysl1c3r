# Tasks

## 1. Reported defects

- [x] 1.1 Reproduce issues #1–#4 and #15 on the published wheels; fix confirmed defects and run targeted geometry and support regressions, or record evidence that each is resolved.
- [x] 1.2 Reproduce issue #14 on published wheels in a subprocess; fix confirmed process failures and test the original sequence on Linux and macOS.
- [x] 1.3 Fix Dragonfruit `info().number_of_parts` for disconnected meshes; test the count with multiple component layouts on Linux and macOS.
- [x] 1.4 Verify the published macOS arm64 wheel and STEP operations for issue #5; record the tested platform and remaining limits.
- [x] 1.5 Verify whether the UVTools failures in issues #7 and #13 apply to the published wheels and record the evidence and remaining limits.
- [x] 1.6 Verify the missing-checkout failure in issue #16 against the 0.7.0 release source distribution and record the later fix and its limits.

## 2. Continuous operation

- [x] 2.1 Run mixed FDM and SLA jobs, errors and recovery repeatedly on Linux and macOS; record peak and retained memory, process failures and workload details, and fix reproducible defects with regressions.
- [x] 2.2 Verify Prusa thread limits across jobs and under an existing TBB limit; fix persistent limits and initialization hangs with regressions.
- [x] 2.3 Recover interrupted native artifact downloads in CI and verify Linux and macOS pipelines.
- [x] 2.4 Fix Orca hangs when fewer TBB workers are available than requested; test slicing, estimation, and locale preservation.

## 3. Backend consistency

- [x] 3.1 Reproduce Prusa SLA estimate differences in issues #6 and #9 using matching settings; fix confirmed defects and document measured variability with regression tests.
- [x] 3.2 Compare Orca multi-plate estimates and exports across supported platforms and upstream for issue #11; fix confirmed defects and record settings, tolerances and regressions.
- [x] 3.3 Verify Dragonfruit CTB timing and resin fields for issue #12 against the format and compatible readers without adding UVTools; fix confirmed defects and test the resulting archive.
- [x] 3.4 Match the Orca CORE One 0.4 mm / 0.20 mm SPEED support threshold to the pinned backend and cover its effect on estimates with a regression.
- [x] 3.5 Resolve the remaining Orca CORE One and vendor-profile differences from issue #10, including inherited and included settings; preserve existing supported names and compare effective settings and output against upstream.
- [x] 3.6 Restore the five accepted Bambu AliZ filament profiles whose inherited base profiles are missing; verify each with a real estimate.
