# PrusaSlicer 2.9.7 estimate comparison

## Signed macOS release comparison

The macOS 27 arm64 candidate from [!218](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/merge_requests/218), including the default-tree routing change from !201, was also compared with an independently installed PrusaSlicer 2.9.7. The universal application passed `codesign --verify --deep --strict` with Developer ID `Prusa Research a.s.`; its executable SHA-256 was `3cd83fba86b4e4f1293412e907f4deede8bbe01600de0dde0a165bb57327495d`.

Both paths used `cap.stl` (SHA-256 `ac846489d96529e820d5f4e1618b8f191e68406bf763dcfad122f4a8269a33ae`), default supports and pad, a 256 × 256 SLA display, and center `(148.75, 82)` mm. The signed application used an isolated data directory. The exported `prusaslicer.ini` files were byte-identical (SHA-256 `dfcfd1e7d5edec102d59d109143c9357041c086d7fc3c3218f15e1e75f46e719`). Eleven nullable `material_ow_*` overrides absent from the saved INI had to be explicitly set to `nil` before loading it in the release application; otherwise its defaults changed the exported configuration.

| Export | Threads | Stored total (ml) | Stored time (s) |
|---|---:|---:|---:|
| Candidate binding | 2 | 69.540926 | 8966.450004 |
| Signed release | 1 | 69.540926 | 8966.450004 |
| Signed release | 2 | 69.554760 | 8966.450004 |
| Signed release, repeat | 2 | 69.554760 | 8966.450004 |

The two candidate estimates and its SL1 export also agreed before archive rounding: 60.76682869430499 ml of model, 8.77409704054694 ml of supports and pad, and 8966.450004310096 seconds. The SL1 metadata records only total material; it cannot independently verify that split. These runs cover one model and configuration and do not establish the cause of the difference, a general error bound, or physical print quality. The artifact hashes and additional investigation are recorded in [issue #6](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/6).

## Box material split against the signed release

A 10 × 10 × 5 mm solid box (STL SHA-256 `a9054df1a3a5110eac45eaed4678332518641b2fba19b2a500dea194e5579a12`) was estimated without an archive and exported separately with the signed PrusaSlicer 2.9.7 macOS application above. Both paths used one thread, 0.05 mm layers, a 256 × 256 display, default supports with 5 mm elevation, no pad or hollowing, and zero elephant-foot compensation. A second run disabled supports. The selected settings were checked against both exported `prusaslicer.ini` files.

The official archives recorded 0.500000 ml without supports and 0.538581 ml with supports. The solid box has an analytic volume of 0.500000 ml; subtracting it from the supported total gives 0.038581 ml attributable to supports in this setup. The binding reported 0.500000007 ml for the model in both runs and 0.038580934 ml for supports. The official archives recorded 1091.800000 s and 1836.800001 s; the binding returned 1091.800000373 s and 1836.800000745 s. Its Linux and macOS estimates agreed to the displayed precision. The official archives' SHA-256 values were `832e4bf89598a0f2dc7360741d31b0190514ebb4be6c2810004afd8954ad3285` without supports and `318b4323050d2b9b2e9aaa1f85b58c23944bee3ceeb223c8693f1719e2b0e825` with supports. This verifies one simple configuration; it does not independently establish attribution for hollowed models or variable support trees.

With the pad enabled for the same box and supports, the official export recorded 0.784142 ml and 1985.800001 s; the binding estimated 0.784141664 ml and 1985.800001 s. The model remained 0.500000007 ml and the binding attributed 0.284141656 ml to supports and pad. Subtracting the analytic box volume from the official total gives 0.284142 ml. The exported settings confirmed the pad and supports were enabled and hollowing disabled. The official archive SHA-256 was `caaca29ce768e17f8288518931d419e2331522da8003bd852f5e975fa7819d1d`. This comparison does not independently distinguish pad from supports or cover hollowing.

A separate 20 × 20 × 20 mm box (STL SHA-256 `bd896cc3419f2a7a7547f63686cbaf7e66128e2d7ce69d5a4e8de084aee60efa`) used the same layer and display settings with hollowing enabled, 1.5 mm minimum wall thickness, 2 mm closing distance and no pad. The official export recorded 3.351861 ml without supports and 3.451218 ml with supports, giving 0.099357 ml for supports. The macOS binding estimated 3.351860875 ml for the model and 0.099357317 ml for supports; the Linux binding estimated 3.351874418 ml and 0.099357272 ml respectively. Official and binding times were 4071.800002 s for the supported model. Both exports confirmed the hollowing and support settings. Their SHA-256 values were `b6c8cf4d83e98ec3d2120041b9b063d230845c85187856be545f8dcd9a56692c` and `47bc00cf8c747a53ea5b1a2a6d5d551d945662b2703ee33de662c4dbac84eb82`. The test permits 0.00002 ml for the measured model-volume difference and 0.000001 ml for supports. This checks one closed hollow volume, not drain holes or physical resin use.

## Patched Linux reference comparisons

On 2026-11-13, the Linux x86_64 binding was compared with a full PrusaSlicer 2.9.7 export for three existing STL models, with supports off and on. The fast estimate itself did not export G-code or rasterized layers. The reference executable was built from revision `450d70dd81c9b8990bc6bc8e690e31f82ddceb11` with the repository's patches applied; it is not a pristine release binary. Its SHA-256 was `f653352b17894208d87ef95a74b1767823daffe8c3fafb41b95ed70cdf3fa5a8`.

The setup follows [the 0.6.1 comparison](upstream-comparison-0.6.1.md): the same three models and bundled profiles, two native threads, FDM G-code and SL1 references, a 256 × 256 SLA display, and enabled pad when supports are on. Reference processes were restricted to two CPUs. The input and profile hashes match the 0.6.1 report. Deltas below are fast estimate minus full export. FDM tolerances are 0.0051 g, 0.0051 ml and 1.01 s; SLA tolerances are 0.00001 g, 0.00001 ml and 0.00001 s. They were not changed to make these results pass.

| Engine | Model | Supports | Δ g | Δ ml | Δ seconds | Result |
|---|---|---|---:|---:|---:|---|
| FDM | CaliCat_Platform.stl | off | +0.002906038 | +0.000085514 | +0.502197 | pass |
| FDM | cap.stl | off | -0.001302497 | -0.003308465 | +0.883301 | pass |
| FDM | 75mm_frances (1).stl | off | -0.000992998 | -0.001768546 | +0.724121 | pass |
| FDM | CaliCat_Platform.stl | on | +0.002906038 | +0.000085514 | +0.502197 | pass |
| FDM | cap.stl | on | -0.004444502 | -0.004874599 | +0.316406 | pass |
| FDM | 75mm_frances (1).stl | on | -0.002104988 | -0.003955636 | +0.519165 | pass |
| SLA | CaliCat_Platform.stl | off | -0.000000061 | -0.000000061 | +0.000000 | pass |
| SLA | cap.stl | off | +0.000000004 | +0.000000004 | -0.000000 | pass |
| SLA | 75mm_frances (1).stl | off | +0.000000218 | +0.000000218 | -0.000000 | pass |
| SLA | CaliCat_Platform.stl | on | -0.000000150 | -0.000000150 | -0.000000 | pass |
| SLA | cap.stl | on | -0.015144721 | -0.015144721 | +0.000000 | **fail** |
| SLA | 75mm_frances (1).stl | on | +0.000000215 | +0.000000215 | +0.000000 | pass |

For the failing `cap.stl` case, three additional two-CPU comparisons produced native estimates of 69.549956, 69.550568 and 69.549956 ml and reference values of 69.562561, 69.562561 and 69.565101 ml. A separate one-CPU comparison produced 69.550207 ml and 69.531554 ml respectively. In one process, three fast estimates produced 69.550568, 69.550568 and 69.549956 ml; a full binding slice produced 69.550568 ml. The exported `prusaslicer.ini` files for the original reference and binding slice had identical settings. With hollowing disabled, the native result was 89.238240 ml and the reference was 89.266025 ml. With the pad disabled, the native result was 62.405078 ml and the reference was 62.421016 ml. The discrepancy therefore persisted in both cases. An experimental binding that loaded the single input directly, without copying its objects into a new model, produced 69.550033 ml versus 69.562561 ml in the reference; it did not resolve the discrepancy. The underlying cause of the differences is not established. These results do not establish a general error bound or physical print accuracy.

### Comparison using the same sliced geometry

An additional diagnostic Linux binding first ran the fast estimate, then re-enabled rasterization and called `process()` again on the same `SLAPrint` instance without changing the model or settings. This retained the completed object steps and used the same sliced geometry for both calculations. The test used the same three fixtures and SLA settings as above, with supports and pad enabled and two threads. Each model was run twice. In all six runs, model volume, support volume and print time were identical before and after rasterization at the precision shown by `%.17g`:

| Model | Model volume (ml) | Support volume (ml) | Time (s) |
|---|---:|---:|---:|
| cap.stl | 60.766855996818565 | 8.783100282537884 / 8.783100282538042 | 8966.450004310096 |
| CaliCat_Platform.stl | 1.872081588178017 | 1.505525261552550 | 1836.800000745066 |
| 75mm_frances (1).stl | 1.646435678943982 | 1.978778535644460 | 4921.100002287268 |

The two `cap.stl` support values are from separate runs; each matched its own rasterized result. The temporary diagnostic binding was built from the same patched Prusa revision, with a local change to `sla()` that saved `print_statistics()` after the fast run, called `finalize()`, `set_task(PrintBase::TaskParams{})` and `process()`, and then compared the resulting statistics. Its SHA-256 was `c88873e10336d0e375eca196a477143bf6adc74659d22e53989fd48e3a492919`. It did not change the production binding or export an archive. Both paths call Prusa's `printlayerfn` and `create_sla_statistics`; this experiment supports agreement for these geometries but does not explain the difference between independent runs or establish agreement for all inputs.

For one separate `cap.stl` reference run, a diagnostic build of the same patched Prusa CLI logged the model and support statistics immediately before writing the SL1 archive. The only source change printed `objects_used_material`, `support_used_material` and `estimated_print_time` in `SL1.cpp`; the executable SHA-256 was `1562cc1ef07264ff42d273b87148b53da869b6d872e30bd159cd70ee91befe80`. Using the same configuration as the first repeated comparison above, the reference reported 60.766855996818565 ml of model and 8.795704516798269 ml of supports, versus 60.766855996818565 ml and 8.783100282537884 ml in the diagnostic binding. Both reported 8966.450004310096 seconds. The resulting SL1 recorded 69.562561 ml, consistent with the sum rounded to six decimal places. This run locates the 0.012604234 ml difference in the support statistic; it does not establish why the independently generated supports differ.

Two further diagnostic builds logged the support points in their original order and the resulting meshes. In one `cap.stl` run of each build, all 452 support points matched, including their positions, contact radii and types at nine significant digits. The binding's support tree had 1,185,402 vertices, 2,391,390 triangles and an `its_volume` of 2008.23877 mm³; the CLI's had 1,184,100 vertices, 2,388,780 triangles and 2027.51367 mm³. Each pad had 2,016 vertices, 4,028 triangles and an `its_volume` of 7054.32861 mm³; these aggregate values alone do not prove the pad meshes are identical. Their sliced support statistics were 8.78371233511822 ml and 8.79824516581993 ml respectively. The diagnostic binding and CLI hashes were `d65f648c7b7f4997c9cb6281488f1ca030cfe5e8c637a0632cca10858516eeb3` and `b4811892459e9b0a6e770adc845dbb932563d08b60fe0d7731d343b76a24825a`. The differing tree meshes show where to investigate next; these observations do not establish whether parallel scheduling, input geometry or another factor caused the difference.

The same two diagnostic builds were then run once each with their thread setting set to one and each process restricted to a single CPU. All 452 support points matched in order. Both reported 1,182,809 support-tree vertices, 2,386,170 triangles and an `its_volume` of 2009.03235 mm³; the pad aggregates also matched. Their model and support statistics matched at 60.766855996818565 ml and 8.76469790284603 ml, as did their time of 8966.450004310096 seconds. The fast and rasterized statistics also matched within the binding. Prusa's support-tree implementation contains parallel operations, so scheduling is a possible cause of the earlier differences, but this single pair does not prove it or establish repeatability for other models.

To isolate a parallel step, another diagnostic build changed only `DefaultSupportTree::routing_to_model()` from its parallel `execution::for_each` to a sequential loop over the same indices, preserving the branch order. The rest of slicing remained configured for two threads. Two binding runs and two independent CLI exports of `cap.stl` each produced the same 452 ordered support points at nine significant digits, the same tree and pad aggregates as the single-threaded pair above, and exactly the same model, support and time statistics. The fast and rasterized values also matched in both binding runs. The binding and CLI SHA-256 values were `ef68570cdcd60caaab9c5a5266f56b03aaec363ad537c31b0bec26d1da6e2d1d` and `5bf37482eac97671319944153378a4af60e07bc0a61fda3595148f851f6d13ee`. This links the observed variability to that step for this case, but does not establish its exact mechanism or whether serializing it is a suitable production fix. These experimental changes were not applied to the production library.

The `routing_to_model()` step processes 164 of the 452 support points in the diagnostic `cap.stl` run. The proposed binding applies the existing sequential execution policy to that step only, retaining the configured thread count for other work. The benchmark below uses the earlier experimental sequential loop, which visits the same indices in the same order; it does not measure the final binding directly. On Linux x86_64, these exploratory measurements timed `estimate()` without export in fresh processes restricted to the same two CPUs. Peak RSS covers the entire process. The `cap.stl` order was parallel, sequential, sequential, parallel; other models were measured once per variant.

| Model | Variant | Elapsed seconds | Peak RSS MiB | Support ml |
|---|---|---:|---:|---:|
| cap.stl | Parallel | 55.159 / 55.963 | 954.9 / 883.2 | 8.798245166 / 8.798245166 |
| cap.stl | Sequential routing | 56.058 / 55.985 | 976.1 / 934.4 | 8.764697903 / 8.764697903 |
| CaliCat_Platform.stl | Parallel | 1.645 | 188.9 | 1.505525262 |
| CaliCat_Platform.stl | Sequential routing | 1.632 | 187.9 | 1.505525262 |
| 75mm_frances (1).stl | Parallel | 18.749 | 279.3 | 1.978778536 |
| 75mm_frances (1).stl | Sequential routing | 18.574 | 271.8 | 1.976537858 |

These are a few local samples, not a general performance or memory bound. The two strategies can generate different valid support trees; agreement with a single-threaded run does not establish physical print quality.

The change only affects Prusa's `default` support tree. In a Linux process, three consecutive estimates of `75mm_frances (1).stl` with `support_tree_type=branching`, one thread, supports and pad enabled produced 1.626963533970600, 1.615827622197421 and 1.614785834022666 ml of supports. The model volume and estimated print time matched. The branching implementation samples random points on the mesh and bed through libigl, which is a possible source of variability; the experiment does not isolate the cause. Branching-tree repeatability is not addressed by this change.

In an isolated diagnostic process, resetting the C library random generator to seed 123 immediately before each of three estimates produced 1.612075303413611 ml each time; seed 456 produced 1.639575010488376 ml. In a second process, seed 123 followed by 0, 10,000 and 0 calls to C `rand()` before estimation produced 1.612075303413611, 1.615387892187257 and 1.612075303413611 ml respectively. A separate run with one preceding `rand()` call did not change the measured result. The tested Eigen implementation uses `std::rand()` for the libigl random sampler. These results show that the process-wide C random state can affect this model's branching estimate; they do not quantify the effect for other models or verify physical support quality. Resetting global random state was used only in these isolated tests and is not a library recommendation.

A subsequent patch replaces the sampler's use of the process-wide generator with a locally seeded `std::mt19937_64`, retaining area-weighted triangle selection and barycentric sampling. The only call in the pinned Prusa source is branching support sampling. This changes the chosen support points and does not reproduce a particular upstream random sequence. With one thread on Linux, the same model produced 1.630591314 ml of supports for three estimates after seeds 123, 456 and 123; the SL1 export reported the same value. In one isolated run the estimate left the next C `rand()` value unchanged. The estimate/export regression failed on the unpatched binding and passed on the patched binding on Linux and macOS 27. Different standard-library implementations or other models may still produce different results; this does not establish cross-platform identity or physical support quality.

After applying the default-tree change, three Linux SLA models with supports and pad enabled and the same three with both disabled were compared to full SL1 exports from a diagnostic Prusa 2.9.7 CLI with the same sequential routing. All six passed the existing 0.00001 ml and 0.00001 s tolerances; the largest absolute volume delta was 0.000000464 ml. The comparison CLI is a patched build, not an independent official release.

Reproduce a case with `scripts/compare_upstream.py` and an independently built reference executable, as described in the 0.6.1 report. This executable is used only for comparison and is not a runtime dependency of the package. OrcaSlicer 2.4.2 and DragonFruit comparisons against independent references remain outstanding.
