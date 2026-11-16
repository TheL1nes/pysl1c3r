# OrcaSlicer 2.5.1 estimate comparison

The Linux x86_64 binding was compared with full G-code exports from the official OrcaSlicer 2.5.1 release, commit `eef7710cb102fdb51a9bcdbd9efd61047f44774a`. The release AppImage SHA-256 was `073b8105c928356141db0ddbce88b81d52c7a9e2442f9baae0a9089c89ff04eb`; the extracted `bin/orca-slicer` SHA-256 was `695ded3f52ed8d73586a6f4faee1dcc3630bf755bff283d7c4001868834401f6`. The official executable was used only as a reference.

The three-model comparison uses the same settings, centered scenes and method as [the 2.5.0 comparison](orca-2.5.0-estimate-comparison.md). The binding estimates without writing G-code; the official executable exports it. Deltas are binding minus reference, with tolerances of 0.0051 g, 0.0051 ml and 1.01 s for footer rounding.

| Model | Supports | Δ g | Δ ml | Δ seconds |
|---|---|---:|---:|---:|
| CaliCat_Platform.stl | off | -0.002792241 | +0.000482363 | +0.821232 |
| cap.stl | off | -0.000676900 | +0.002637669 | +0.653095 |
| 75mm_frances (1).stl | off | -0.004835352 | +0.004257670 | +0.124470 |
| CaliCat_Platform.stl | on | -0.002792241 | +0.000482363 | +0.821232 |
| cap.stl | on | -0.004024342 | +0.001092089 | +0.625431 |
| 75mm_frances (1).stl | on | -0.001137895 | -0.002014158 | +0.535355 |

All six comparisons passed. Parsing positive XY extrusion from the support-enabled exports using their feature markers and relative extrusion yielded a largest difference of 0.000002282 ml for model material and 0.000000239 ml for support material. The cap and figure produced supports; CaliCat did not. This role check depends on the output markers and does not establish physical print accuracy.

The two-filament overhang and both plates of `kuwait-multiplate.3mf` were also compared using the settings and overrides described in the 2.5.0 report. The temporary 3MF used by the official CLI has SHA-256 `1033a17d4d7a3483d0f9e80c884479d157bed86dbfa7f84d019d71ef09c424fe`; the centered overhang STL has SHA-256 `8b565927116269a03a2a33cfacc397de57f3200b0ad905b45edb4850ca3a93aa`. The original test fixture was not modified.

| Case | Official time | macOS 27 arm64 binding time |
|---|---:|---:|
| Two-filament overhang | 2887 s | 2887.326 s |
| Kuwait, plate 1 | 6634 s | 6634.800 s |
| Kuwait, plate 2 | 6904 s | 6903.215 s |

The official CLI ran in an offline Ubuntu container. The macOS binding was built from the upgraded source in a local test overlay that also included the separate shared-library changes; it is not the final CI artifact. The two-filament and both multi-plate regressions passed on Linux and macOS against the 2.5.1 footer values and their existing per-material assertions. These cases do not establish a general time or material error bound; the previously observed second-plate path variability remains tracked in [issue #11](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/11).

For plate 2, the Linux binding returned 6904.837436 s with one, two and four threads. The macOS overlay returned 6903.215381 s with two threads. Both values are within 1.01 s of the official 6904 s footer, but they differ from each other by about 1.622 s. This check does not isolate the cause or establish results for other models.

To repeat the three-model check, use `scripts/compare_upstream.py --engine orca --executable /path/to/extracted/AppRun --output /path/to/results` with the models listed above, first normally and then with `--supports`. The script records profile hashes, translated scene hashes, the reference command and deltas in `comparison.json`. The reference container needs the upstream runtime dependencies described in the 2.5.0 report.

## Fuzzy-skin cross-platform check

With `CaliCat_Platform.stl` (SHA-256 `48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`), the Bambu Lab P1P 0.4 mm, 0.20 mm Standard and Generic PLA profiles, external fuzzy skin and one thread, the Linux and macOS 27 arm64 bindings returned identical serialized settings. Estimated times in seconds were 705.550 / 705.586 for Perlin, 709.769 / 709.918 for Billow, 707.477 / 707.260 for RidgedMulti, and 712.099 / 720.619 for Voronoi. Three other runs using default thread settings gave 711.868–712.056 s on Linux and 720.316–721.583 s on macOS for Voronoi. These results cover one model and do not establish a general error bound.

As a separate experiment, the libnoise 1.0 source pinned by Orca was built as a shared library on both platforms. The source archive SHA-256 was `96ffd6cc47898dd8147aab53d7d1b1911b507d9dbaecd5613ca2649468afd8b6`. GCC's signed-integer-overflow sanitizer reported overflow in `IntValueNoise3D`; 10,000 Voronoi samples from the default Linux and macOS prototype builds differed. Building both prototypes with `-fwrapv` made those samples identical. Substituting only the Linux shared library with its `-fwrapv` prototype changed three Voronoi estimates to 706.650–707.299 s; the unmodified macOS binding returned 720.619 s in the one-thread run. This does not establish the cause of the binding difference or validate a production fix. Neither shipped binding was rebuilt for this experiment.
