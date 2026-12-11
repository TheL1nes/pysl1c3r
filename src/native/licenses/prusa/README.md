# PrusaSlicer static dependencies

A previously inspected PrusaSlicer 2.9.7 build linked the following libraries statically. Other builds require separate verification:

- heatshrink 0.4.1: `heatshrink/LICENSE` from the pinned dependency source.
- LibBGCode revision `167c8e19a26e74de42bbb3622480ee04a9420394`: `libbgcode/LICENSE` from the pinned dependency source.
- miniz: `miniz/LICENSE` from the bundled PrusaSlicer source.
- ADMesh: `admesh/NOTICE` from the bundled `stl.h` and GPL version 2 in `admesh/COPYING`, copied from ADMesh revision `e1b296b575ba574cc91480587a9876a36bbe2c0d`. The bundled source refers to an `AUTHORS` file absent from the Prusa tree and this upstream revision. As supplementary provenance, `admesh/debian-copyright` is the Debian 0.98.5-1 copyright record; it does not establish the exact authorship of Prusa's bundled version.
- prusa-fdm-mixer: `prusa-fdm-mixer/NOTICE` from the bundled header and `prusa-fdm-mixer/LICENSE` from upstream revision `812b153cfbffb56f24c0d6deba59fb4b4e056458`.
- semver.c: `semver/NOTICE` from the bundled `semver.c` and MIT text in `semver/LICENSE`, copied from semver.c revision `bd1db234a68f305ed10268bd023df1ad672061d7`.
- CGAL 5.6.2: `cgal/LICENSE*` from the version specified in the Prusa dependency build. System and other platform builds may select a different version.
- Eigen 3.3.7: `eigen/COPYING.*` from tag 3.3.7 at mirror revision `cf794d3b741a6278df169e58461f8529f43bce5d`, corresponding to the version specified in the Prusa dependency build. System and other platform builds may select a different version.
- tcbspan: `tcbspan/NOTICE` from the bundled header and Boost Software License 1.0 in `tcbspan/LICENSE`.
- Clipper 6.4.2: `clipper/NOTICE` from `src/clipper/clipper.cpp` and Boost Software License 1.0 in `clipper/LICENSE`.
- fast_float 2.0.0: `fast-float/LICENSE` extracted from `bundled_deps/fast_float/fast_float.h`.
- GLU tessellation: `glu-libtess/LICENSE` extracted from `bundled_deps/glu-libtess/src/mesh.c`.
- Anti-Grain Geometry 2.4: `agg/LICENSE` and `agg/AUTHORS` from the bundled source.
- libnest2d: `libnest2d/LICENSE` from the bundled source; the accompanying GPL version 3 text is `cgal/LICENSE.GPL`.
- libigl: `libigl/LICENSE.MPL2` is the MPL 2.0 text referenced by the majority of bundled libigl files used in the Linux build. `libigl/PLY-NOTICE` is extracted from the bundled `igl/ply.h`, which is included while compiling `MeshBoolean.cpp` and states a condition concerning sale. No `igl::ply`, `igl::readPLY`, `igl::writePLY` or `guess_extension` symbols were found in the local object or dynamic symbol table; this does not establish whether any of that header's code is present in a final binary. Review the applicable terms and the remaining libigl files before release.
- QOI: `qoi/LICENSE` extracted from `bundled_deps/qoi/qoi.h`.
- ankerl::unordered_dense: `unordered-dense/LICENSE` extracted from `bundled_deps/ankerl/ankerl/unordered_dense.h`.

These notices cover only these dependencies. They do not replace the PrusaSlicer license or an audit of its other dependencies.
Line endings and trailing whitespace in the license files are normalized.
