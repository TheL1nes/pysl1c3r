# Dragonfruit regression verification

The original cases in GitLab issues #1–#4 and #15 were exercised on the published 0.7.0 Linux x86-64 and macOS 27 arm64 wheels. Their SHA-256 values were respectively `92a8f37e5110fa217d4cc2e95d89b0b440fc4b71aa766fa84ac865230dd41393` and `e2a5fd4c662ffb68351214559429b0d9061e5f5b7b88c1f1b09a0c2becb494e9`.

- #1: Two disconnected boxes with opposite winding were rejected with `ModelReadError` on both platforms. A 10 mm cube with an inverted 6 mm cavity produced 0.784 ml on Linux.
- #2: The connected arch received two supports with tips on both sides on both platforms. The native suite also tests a connected arch.
- #3: The nearby-box case estimated 0.00915879 ml of support on both platforms. Integrating the first 5 mm of exported geometry at 0.025 mm layer height over an 8 × 8 mm area yielded 0.01002246, 0.00955996 and 0.00933886 ml at 256, 512 and 1024 pixels per axis. The 1.93% difference at 1024 pixels is a raster approximation; it does not establish exact equality. Native tests independently check overlapping support unions.
- #4: The case with a 0.05 mm wide component beside a larger box produced two supports with a tip over the small component on both platforms. Native tests also check support coverage for subpixel components.
- #15: Both published wheels returned `manifold=True` for two closed cubes touching at one vertex. The fix checks the connected link of every vertex; Python regressions cover a closed cube, the touching-cubes case and a connected pinched mesh. Geometric self-intersections remain outside this check.

The touching-cubes case also reported 13 parts rather than two on both published wheels. For two separated cubes, the count was 13 with grouped triangles and two with interleaved triangles. The fix counts distinct component identifiers; the regression checks one to three cubes in both orders and the touching-cubes case.

[Pipeline 4831](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/4831) passed 448 tests on each platform. Eight targeted checks also passed against each extracted CI wheel: Linux SHA-256 `9ad534dbe7b8d1c3f86a3c39fd3fe7b54295afd46acbc39581ba7cd426e1b8d2` and macOS SHA-256 `ed50216834e1b183f0a8524826ffb26e82aee4f671975c3e24e0febd2adb7ad6`. These are CI candidates, not published 0.7.1 wheels.

On macOS 27 arm64, three separate processes read the 498,018-triangle Sappho model using `info()`. The published wheel took 0.124–0.126 s per call with a 230.6–230.9 MiB peak process RSS; the optimized local binding took 0.346–0.347 s with 278.9–279.0 MiB peak RSS. These are observations on one machine, not performance guarantees.

[Pipeline 4822](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/4822) built and tested the fix on Linux x86-64 and macOS 27 arm64. The macOS Rust library suite also passed 23 tests locally.

## Published 0.7.1 wheels

The published Python 3.12 wheels were checked on Linux x86-64 and macOS 27
arm64. Their SHA-256 values were
`5d34e847be6145ecbb3df1a7f0568bc29876e202f168c9df4dfa1c1ef8b86a98`
and `4a917a5f03c12b7a180b4ac5bc2fbde93be651923c1248ba105877c8ec9d1f26`.
Both rejected the inconsistently oriented shells (#1), supported both sides
of the connected arch (#2), and supported the narrow component (#4). The
nearby boxes (#3) received two supports and returned 0.00915879 ml of support
material on both platforms; the raster comparison above remains approximate.

For #15, both wheels reported two vertex-touching boxes as two parts and
non-manifold. One, two and three separated boxes returned the corresponding
part counts; grouped and interleaved triangle orders both returned two parts
for the two-box case. The connected pinched mesh returned one part and was
non-manifold on both platforms. These controls do not establish support
quality for every model or detect geometric self-intersections.
