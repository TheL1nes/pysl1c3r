# OrcaSlicer 2.5.0 estimate comparison

On 2026-11-13, the Linux x86_64 native binding was compared with full G-code exports from the [official OrcaSlicer 2.5.0 release](https://github.com/OrcaSlicer/OrcaSlicer/releases/tag/v2.5.0), commit `40ecc66f78ed72dc368e0c1ebe40d77f00cc8a19`. The release AppImage SHA-256 was `d13eb0a9cd618ed080ab6b82c64c0a60c4501aac91e88d5ac2c3b526fb141a7c`, matching its GitHub release asset digest. The extracted `bin/orca-slicer` SHA-256 was `14c1d568f8d116882d59048b0d3bfe16b96f37b643f679980f1db075648b6e10`. The official binary was used solely as a reference and is not part of the Python package.

The comparison follows [the 0.6.1 method](upstream-comparison-0.6.1.md): three existing STL models, the same Bambu X1C printer, process and filament settings passed to both paths, placement centered on the bed, and auto-arrangement and orientation disabled. The reference was restricted to two CPUs in an Ubuntu 24.04.5 container; the binding used two native threads. The reference exported G-code; the binding estimated without writing G-code. Support generation was tested both enabled and disabled. Mass and volume tolerances are 0.0051 g and 0.0051 ml for the G-code footer's two-decimal rounding; time tolerance is 1.01 s for whole-second output. Deltas are binding minus reference.

| Model | Supports | Δ g | Δ ml | Δ seconds | Result |
|---|---|---:|---:|---:|---|
| CaliCat_Platform.stl | off | -0.002792241 | +0.000482363 | +0.355941 | pass |
| cap.stl | off | -0.000676900 | +0.002637669 | +0.071201 | pass |
| 75mm_frances (1).stl | off | -0.004835352 | +0.004257670 | +0.497285 | pass |
| CaliCat_Platform.stl | on | -0.002792241 | +0.000482363 | +0.355941 | pass |
| cap.stl | on | -0.004024342 | +0.001092089 | +0.066221 | pass |
| 75mm_frances (1).stl | on | -0.001137895 | -0.002014158 | +0.668594 | pass |

With supports enabled, estimated support usage was 0 ml for CaliCat, 1.108454 ml for the cap and 4.155030 ml for the figure. The G-code footer provides total material, so this comparison does not independently verify model/support attribution. It also does not establish physical print accuracy, multi-material accuracy, or behavior for other profiles or models.

The original input SHA-256 values are listed in the 0.6.1 comparison. The printer and filament profile hashes were respectively `dd29ddaa9705946c560c335aee7df0d011c5df7925d05f5a836210e449562f57` and `345f868764218f95837f9432a160d69443d7626591899af0827989b16262106e`; the process profile hashes were `976c7f735765d565aef9d019d85cecaa9adbde164ad698d4d93dff553b7e3e70` without supports and `90ed2fbc5d96f796922566ca7d02a73e9994fb456400db50c0942c6e8627c78b` with supports. The translated input scene and full reference command are recorded by `scripts/compare_upstream.py` in each `comparison.json`.

To reproduce, install a wheel built from the Orca 2.5.0 branch and extract the verified release AppImage in a directory accessible to the reference environment. Use `scripts/compare_upstream.py --engine orca --executable /path/to/extracted/AppRun --output /path/to/results` with the three models named above, once normally and once with `--supports`. Set `--command-prefix` to run the reference in the prepared container with `taskset` restricted to two allowed CPUs, as in the 0.6.1 instructions. The container used Ubuntu 24.04, the repository's `scripts/install_build_dependencies.sh orca` and the `libwebkit2gtk-4.1-0`, `xvfb` and `xauth` packages. Rebuilding that environment later can resolve newer distribution package revisions.
