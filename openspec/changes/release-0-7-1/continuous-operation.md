# Continuous operation on published 0.7.0

The published Linux x86-64 wheel SHA-256 was
`92a8f37e5110fa217d4cc2e95d89b0b440fc4b71aa766fa84ac865230dd41393`;
the macOS 27 arm64 wheel SHA-256 was
`e2a5fd4c662ffb68351214559429b0d9061e5f5b7b88c1f1b09a0c2becb494e9`.
RSS values below are KiB; the peak is process `ru_maxrss`.

A single process kept one instance each of Prusa FDM, Orca FDM, Prusa SLA and
Dragonfruit. In each cycle, every engine rejected a malformed STL with
`ModelReadError` before estimating a valid model. The real-model run alternated
`CaliCat_Platform.stl` (SHA-256
`48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`)
and `75mm_frances (1).stl` (SHA-256
`b6a6553b317714bc9271d7194ae35b3a4dbd29ce387ccc8f8a9c20b94b577e14`).
Dragonfruit rejected the Frances mesh as not closed and consistently oriented;
its next estimate used CaliCat. The other engines processed Frances.

| Workload | Platform | Cycles | Initial RSS | Final RSS | Peak RSS |
| --- | --- | ---: | ---: | ---: | ---: |
| Alternating real models, default memory release | Linux | 100 | 96,372 | 221,432 | 353,560 |
| Alternating real models, default memory release | macOS | 100 | 82,480 | 412,224 | 484,960 |
| Alternating real models, memory release disabled | Linux | 30 | 96,228 | 312,732 | 358,772 |
| Alternating real models, memory release disabled | macOS | 30 | 82,672 | 394,288 | 443,872 |
| Generated 10 × 10 × 5 mm box | Linux | 1,000 | 96,172 | 131,668 | 158,232 |
| Generated 10 × 10 × 5 mm box | macOS | 1,000 | 82,288 | 187,856 | 192,208 |

Memory release was disabled for Prusa FDM, Prusa SLA and Orca in the relevant
runs; Dragonfruit has no corresponding setting. Each 100-cycle run completed
400 successful estimates and recovered from 400 malformed inputs, plus 50
expected Dragonfruit Frances rejections. Each box run completed 4,000
successful estimates and recovered from 4,000 malformed inputs. No slicer
crash occurred in these runs. These are isolated samples, not a benchmark or
proof that memory remains bounded for arbitrary inputs.

A separate test launched a Dragonfruit estimate in a child process, deliberately
caused a native invalid-memory read after the estimate, and then ran another
estimate in a new child. On both platforms the first child ended with SIGSEGV
and the next succeeded. The fault and subprocess isolation came from the test;
the library does not supervise or recover from a native crash in its caller.

The integration suite also exercises mixed engines after invalid inputs in one
process, in addition to existing per-engine recovery and concurrent-estimate
tests. Long-running measurements and forced crashes are not part of CI.
[Pipeline 4833](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/4833)
passed 449 tests with 100% Python coverage on each platform.

## Orca with restricted CPU affinity

On Linux, the published 0.7.0 wheel did not complete either an estimate or a
slice of a generated box within 30 seconds when its process was restricted to
one CPU and used the default two threads. Both operations completed with one
configured thread. Orca's thread initialization waits for the configured arena
concurrency even when TBB cannot supply that many workers.

The regression runs estimate and slice in a child process restricted to one CPU;
its timeout prevents a native deadlock from hanging the test runner. The CPU
affinity check is Linux-specific. Locale restoration is also tested on macOS.
As in upstream Orca, a TBB worker retains its C numeric locale between jobs.
oneTBB may disable the observer before every worker leaves the arena, so this
does not claim to restore another library's worker locale after each job.

[Pipeline 4890](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/4890)
tested the patched wheels: Linux passed 480 tests; macOS passed 479 and skipped
the Linux-only affinity test. Both reported 100% Python coverage. Installed-wheel
Pyright checks reported no errors and one missing-module-source warning; the
source quality job reported no errors and 28 such warnings.

## Published 0.7.1 wheels

The same 100-cycle alternating-model workload was repeated with the published
0.7.1 wheels. Their SHA-256 values were
`5d34e847be6145ecbb3df1a7f0568bc29876e202f168c9df4dfa1c1ef8b86a98`
on Linux and
`4a917a5f03c12b7a180b4ac5bc2fbde93be651923c1248ba105877c8ec9d1f26`
on macOS. Each run completed 400 estimates after 400 malformed inputs and 50
expected Dragonfruit Frances rejections.

| Platform | Initial RSS, KiB | Final RSS, KiB | Peak RSS, KiB |
| --- | ---: | ---: | ---: |
| Linux x86-64 | 94,940 | 221,972 | 356,768 |
| macOS 27 arm64 | 82,224 | 423,280 | 517,360 |

The separate forced native fault and subsequent estimate also behaved as
described above on both 0.7.1 wheels. The test supplied process isolation;
the library itself did not recover from the fault.
