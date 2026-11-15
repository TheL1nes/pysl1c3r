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
