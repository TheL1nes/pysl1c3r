# OrcaSlicer 2.5.1 macOS shared-library prototype

A local OrcaSlicer 2.5.1 wheel was built on macOS 27 arm64 from revision
`eef7710cb102fdb51a9bcdbd9efd61047f44774a` with a separately supplied shared
GMP, MPFR and NLopt prefix. The wheel SHA-256 is
`240f8957d66e1b3c4d7fb6cbe2bb396ef4ee7d4ff59be2318abfaa0ae90f9bac`.
It was a prototype with custom build prefixes, not a clean build of this branch.

For a follow-up check, its Orca binding and bundled dylibs replaced the Orca
files in an isolated copy of the current installed 0.7.0 candidate. Prusa,
Dragonfruit, Python code and profiles came from that candidate. The Bambu P2S
and Elegoo OrangeStorm Giga estimate regressions, the Orca STEP import test and
the Orca painted-support test passed: four tests in total. The test run also
reported three unknown-marker warnings because its minimal test copy did not
include the project pytest configuration.

The process loaded `libgmp.10.dylib`, `libgmpxx.4.dylib`, `libmpfr.6.dylib`
and `libnlopt.0.9.0.dylib` from the isolated Orca package. A macOS sandbox
denied network access and reads from Homebrew and the original native build
directory; separate probes confirmed those denials. The host Python and macOS
system libraries remained available.

This experiment does not verify the automatic dependency build in the current
branch, another macOS version or architecture, or complete release licensing
and source arrangements. A clean build and installed-wheel CI remain necessary.

## Build from the branch

The current branch was then built on the same Mac with the pinned Orca source,
an externally supplied shared dependency prefix and a restored build cache.
The cached GMP and MPFR paths were cleared before reconfiguration because they
still pointed to static libraries. The resulting Orca wheel SHA-256 is
`582abec3fb6947564593a9b299afad8abeb5b583fd64d1e81753271fb7278eb7`.
Its four shared math dependencies use relative loader paths, and its 46 GMP,
MPFR and NLopt notice files match the branch source byte for byte.

The same four checks passed against this wheel in an isolated package overlay.
The sandbox again denied network access and reads from Homebrew and the original
build directory. A separate in-process loader check confirmed that all four math
libraries came from the wheel. This used an existing dependency prefix and
restored build cache; it does not verify a clean automatic dependency build.

Prusa was also built from the current branch with the same external prefix.
Its wheel SHA-256 is
`068765164ec018caae85d5bc958110402c7a0d2400a4d1fdffd527ba7326c00f`.
Both wheels contain the four shared math libraries with relative loader paths,
and each includes 46 matching GMP, MPFR and NLopt notice files. An isolated
overlay containing both bindings passed 11 checks, including Prusa FDM and SLA,
Orca, STEP import, painted supports and printer profiles, with network,
Homebrew and original build-directory reads denied.

The size, time and memory comparison with the previous static build is in
`docs/benchmarks/macos-shared-math.md`. The automatic dependency build and
combined installed-wheel CI remain to be verified.
