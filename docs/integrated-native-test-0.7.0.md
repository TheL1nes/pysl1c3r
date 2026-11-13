# Integrated native test for 0.7.0

On 2026-11-13, an integration wheel was assembled on Linux x86_64 from locally built PrusaSlicer 2.9.7, OrcaSlicer 2.4.2, DragonFruit 0.2.2 and UVTools bindings. It was built from the `fix/installed-wheel-ascii-stl-test` branch using a locally assembled native directory. The package still reports version 0.6.5: it is a test build, not a 0.7.0 release artifact.

The wheel was 158 MiB and its SHA-256 was `e0a501658e21fd1e64efb419a30be7bc70077f3a63133c19c64269a584cbe4e7`. Installing it into a separate Python 3.12 environment and running `scripts/run_local_tests.sh` passed 496 tests with 100% Python coverage and no Pyright errors. This included the UVTools archive test. The test script excluded the large raw STL directories; small project and archive fixtures were included. `ldd` resolved the four extension modules without missing libraries on this host; this does not prove compatibility with other Linux distributions.

A separate `ubuntu:24.04` container without system ICU passed the four slicer lifecycle tests but terminated the Python process on UVTools diagnostics. The .NET runtime reported missing ICU; the same single diagnostic call succeeded with globalization-invariant mode enabled. That experiment does not establish that invariant mode is suitable for UVTools. See [issue #7](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/7).

On macOS arm64, the same four backends were loaded together from a local native overlay. Four lifecycle cases and the UVTools archive test passed, as did the four ASCII STL regression cases. This was not an installed wheel or a clean-system test. The local Orca binary referenced Homebrew libraries, so these results do not verify wheel dependency bundling.

Release verification still requires correctly delocated macOS artifacts, clean-environment tests on both platforms, full license review, a solution for the missing-ICU failure and the unresolved upstream comparison in [issue #6](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/6). The comprehensive per-platform and real-model release tasks remain open.
