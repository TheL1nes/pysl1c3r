# OrcaSlicer 2.5.0 comparison on macOS

On 2026-11-13, local headless OrcaSlicer 2.4.2 and 2.5.0 bindings were tested on an Apple M5 Max with 36 GiB RAM, macOS 27.0 arm64 and Python 3.12.16. Both used two slicer threads and their bundled default settings. Five estimates were run for each model in each fresh process using `scripts/benchmark_runtime.py`; no G-code was exported. Support usage was zero in these runs.

| Model | 2.4.2 median wall time | 2.5.0 median wall time | 2.4.2 median CPU time | 2.5.0 median CPU time |
|---|---:|---:|---:|---:|
| CaliCat_Platform.stl | 0.050 s | 0.048 s | 0.089 s | 0.088 s |
| cap.stl | 3.097 s | 2.105 s | 5.833 s | 3.979 s |

The peak RSS of each process across both models was 456.6 MiB for 2.4.2 and 398.5 MiB for 2.5.0. The uncompressed macOS binding was 54,219,368 bytes and 60,125,176 bytes respectively. These are not wheel sizes.

A separate fresh process ran 30 consecutive 2.5.0 estimates of `cap.stl` with memory release enabled. All completed; median RSS after the first five runs was 383.4 MiB, after the last five was 389.7 MiB, and peak RSS was 409.9 MiB. Median wall time was 2.097 s. This short run does not establish whether retained memory is a leak.

The two versions did not produce identical estimates: for `cap.stl`, 2.4.2 returned 48.09604 g and 5,723.20 s, while 2.5.0 returned 48.00963 g and 5,722.99 s. The sources and default configurations differ, so these measurements do not isolate the effect of the engine version or establish accuracy or general performance. Runs were not isolated from other machine activity.

For each build, run `python scripts/benchmark_runtime.py --engine orca --repeat 5 --threads 2 --output results.jsonl CaliCat_Platform.stl cap.stl` in a separate process with that build installed. These measurements predate the package rename; use the benchmark script from the corresponding pre-rename checkout with the original `slicer_engine` wheels.

Input SHA-256: `CaliCat_Platform.stl` `48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`; `cap.stl` `ac846489d96529e820d5f4e1618b8f191e68406bf763dcfad122f4a8269a33ae`. The 2.5.0 binding was a local test build, not a release artifact.
