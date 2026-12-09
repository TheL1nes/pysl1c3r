# Published macOS wheel: issue #5

The published 0.7.0 CPython 3.12 macOS 27 arm64 wheel has SHA-256
`e2a5fd4c662ffb68351214559429b0d9061e5f5b7b88c1f1b09a0c2becb494e9`.
Its eight native libraries were inspected with `lipo` and `otool` on macOS
27.2 arm64. All were arm64, and their loaded dependencies were system libraries
or files inside the wheel. One library contained an unused Homebrew `LC_RPATH`;
this inspection does not prove that every runtime path works on a clean host.

On that Mac, the published wheel read, estimated and sliced a 24 mm³ STEP box
with Prusa FDM, Prusa SLA and Orca. Each engine exported a 3MF project and
reported the same 24 mm³ volume when reading it back. The STEP file's SHA-256
was `1317fd9119c64858d077b792e70988ae983386aa0826d19cf0c1dfcdcc3f0b4d`.
The same operations passed on the published Linux x86_64 wheel; estimates
matched the macOS results within 1e-6 g for this model.

The candidate in [pipeline 4901](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/4901)
passed 485 tests with one Linux-only skip and 100% measured Python coverage on
macOS arm64. This is a candidate wheel, not the published 0.7.1 artifact.
The Mac has Homebrew installed, and neither a clean macOS host nor Intel macOS
was tested. This evidence does not establish support for Intel or prove all
native dependencies are self-contained in every execution path.
