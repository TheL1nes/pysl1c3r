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
