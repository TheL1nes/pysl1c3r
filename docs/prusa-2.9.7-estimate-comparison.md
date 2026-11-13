# PrusaSlicer 2.9.7 estimate comparison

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

Reproduce a case with `scripts/compare_upstream.py` and an independently built reference executable, as described in the 0.6.1 report. This executable is used only for comparison and is not a runtime dependency of the package. OrcaSlicer 2.4.2 and DragonFruit comparisons against independent references remain outstanding.
