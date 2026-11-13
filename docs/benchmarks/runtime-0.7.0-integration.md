# Runtime measurements for the 0.7.0 integration

Measured on 2026-11-13 using the source and native bindings at integration revision `1ccc203`. These are local overlaid builds, not release wheels. The installed distribution metadata was `0.6.0` on Linux and unavailable on macOS; neither identifies the measured source. Linux used CPython 3.12.14 on an AMD Ryzen 7 5800H, Linux 7.0.0-43 and glibc 2.43. macOS used CPython 3.12.16 on an Apple M5 Max with macOS 27.0. Other processes were running, and CPU affinity and frequency were not controlled. Do not use these results to compare the machines or claim a performance improvement.

Each backend ran in a separate process, using its default profiles, two native threads and `release_memory=True`. Each of 30 cycles estimated Sappho, attempted a nonexistent file, then estimated the small box. Sappho is the binary `Sapphos_Head_Refined.stl` supplied in the workspace, SHA-256 `b113517899da91df29395a7736aaa1b0e49d623749e9f2c530ae200471b95959`. The 8 × 8 × 5 mm box was generated with `tests.fixtures.meshes.box_triangles`, SHA-256 `c22013f4f47918018ee46a8e9eabf621a46d1fd72c09ce0d9443c80908f2201d`. The same bytes were used on both machines. The Sappho STL is not distributed in this repository.

Every backend returned 30 successful estimates for each model and 30 expected `FileNotFoundError` records; the next box estimate succeeded after each error. The benchmark exits nonzero when any job fails, including these deliberate failures. The table reports wall and process CPU time for the first Sappho operation, median wall and process CPU time over its remaining 29 operations, median box wall time over 30 operations, and process-wide peak RSS. Times exclude Python startup, imports and engine construction. RSS is in MiB; peak RSS is the high-water mark for the entire process, not a per-model measurement.

| Platform | Backend | First Sappho wall s | First Sappho CPU s | Warm Sappho wall median s | Warm Sappho CPU median s | Box wall median s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Linux | Prusa FDM | 1.826 | 2.968 | 1.920 | 3.150 | 0.016 | 238.1 |
| Linux | Prusa SLA | 3.095 | 5.241 | 3.066 | 5.199 | 0.217 | 326.4 |
| Linux | Orca | 1.663 | 2.389 | 1.668 | 2.390 | 0.026 | 230.0 |
| Linux | Dragonfruit | 7.093 | 7.092 | 7.087 | 7.086 | 0.001 | 245.2 |
| macOS | Prusa FDM | 0.924 | 1.554 | 0.919 | 1.546 | 0.007 | 251.9 |
| macOS | Prusa SLA | 1.524 | 2.599 | 1.533 | 2.647 | 0.084 | 352.8 |
| macOS | Orca | 0.857 | 1.236 | 0.823 | 1.216 | 0.013 | 262.6 |
| macOS | Dragonfruit | 4.802 | 4.739 | 4.356 | 4.308 | 0.000 | 341.2 |

The median RSS after the small-box operation in the first five cycles versus the last five cycles was 123.2 → 124.1 MiB for Linux Prusa FDM, 144.3 → 146.7 for Linux Prusa SLA, 124.1 → 127.0 for Linux Orca and 116.8 → 116.8 for Linux Dragonfruit. On macOS the corresponding values were 230.9 → 229.7, 293.2 → 313.1, 221.9 → 247.3 and 223.9 → 234.3 MiB. These samples include allocator caching and other process state; 30 cycles do not establish whether memory growth is bounded or identify a leak. Longer measurements, multiple plates, parallel callers, hard limits and measurements of full process startup remain outstanding.

The command pattern was `python scripts/benchmark_runtime.py --engine ENGINE --repeat 30 --threads 2 --build-label 1ccc203 --output OUTPUT SAPPHO MISSING BOX`. `--output` records only JSON Lines, separately from native logging. Raw local records remain in the benchmark work directories and are not included in this report.

## Follow-up: allocator cleanup on macOS

A later macOS run used the same two files, workload and thread count for Prusa SLA and Orca with `--no-release-memory`. The source was `570c71d` with the subsequent cleanup-on-error change applied locally; the earlier runs used `1ccc203`. The successful-job cleanup behavior was unchanged between those revisions. These were single sequential runs under uncontrolled system load, not a controlled comparison.

| Backend | Cleanup | Median RSS after box, first five cycles MiB | Median RSS after box, last five cycles MiB | Process peak RSS MiB | Sappho wall median s |
| --- | --- | ---: | ---: | ---: | ---: |
| Prusa SLA | enabled | 293.2 | 313.1 | 352.8 | 1.533 |
| Prusa SLA | disabled | 338.4 | 337.7 | 353.6 | 1.485 |
| Orca | enabled | 221.9 | 247.3 | 262.6 | 0.823 |
| Orca | disabled | 238.6 | 234.0 | 239.4 | 0.775 |

Each run completed 60 valid estimates and recorded the 30 expected missing-file errors. The samples show different RSS patterns but do not establish a causal effect or a leak. A longer controlled run and allocator-level profiling are needed to interpret the retained memory.
