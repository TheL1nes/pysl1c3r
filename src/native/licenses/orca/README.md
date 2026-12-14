# OrcaSlicer dependencies

These notices cover dependencies added by the OrcaSlicer integrations:

- CGAL 6.2.1: `cgal/LICENSE*` from the pinned CGAL source.
- Eigen 5.0.1: `eigen/COPYING.*` from the pinned Eigen source.
- Draco 1.5.7: `draco/LICENSE` and `draco/AUTHORS` from the pinned Draco source.
- Expat 2.10.0: `expat-2.10.0/COPYING` from the source archive pinned by OrcaSlicer 2.5.3 (SHA-256 `5466a341f9c692ef7a958a6881311be597f8e1ce345984cf78414f54793dea4c`).
- Assimp 5.4.3: `assimp/LICENSE` from the pinned Assimp release.
- OpenCV 4.14.0: `opencv/LICENSE` from the pinned OpenCV release.
- OpenSSL 1.1.1w (Windows): `openssl-1.1.1w/LICENSE` from the pinned OpenSSL source.
- OpenCascade 8.0.1: `occt/LICENSE_LGPL_21.txt` and `occt/OCCT_LGPL_EXCEPTION.txt` from the pinned source.
- libnoise 1.0: `libnoise/NOTICE` and `occt/LICENSE_LGPL_21.txt` for the pinned macOS source.
- Clipper2 2.0.1: `clipper2/LICENSE` and `clipper2/NOTICE`, based on the license and copyright notices in the bundled source files.
- MCUT 1.2.0: Copyright (c) 2021–2022 Floyd M. Chitalu. `mcut/LICENSE.txt`, `mcut/LICENSE.GPL.txt` and the bundled CDT license are copied from the OrcaSlicer source.

Additional notices for the pinned 2.5.0 source and the inspected Linux build:

- libnest2d: `libnest2d/LICENSE` from the bundled source and `libnest2d/GPL-3` for the GPL text incorporated by the LGPL. An earlier inspected Linux build linked `liblibnest2d.a` statically; the 1.0.0rc candidate in pipeline 4933 links a separate shared library.
- libnest2d benchmark header: `libnest2d/BENCHMARK-NOTICE` is copied from the bundled header, which refers to GPL version 2 or later; `admesh/COPYING` contains the GPL version 2 text. The header appears in an inspected macOS compile dependency, but that does not establish whether its code survives linking.
- miniz: `miniz/LICENSE` from the bundled source.
- NanoSVG, nlohmann/json, Hedley, GLU tessellation and QOI: notices extracted from their bundled source headers or implementation files.
- The bundled nlohmann/json also contains third-party code; `nlohmann-json/THIRD-PARTY` records its attributions and the associated Apache 2.0 text.
- ADMesh: `admesh/NOTICE` is extracted from the bundled `stl.h`; `admesh/COPYING` is the GPL version 2 text. The referenced `AUTHORS` file is absent from Orca's bundled source. `admesh/debian-copyright` is a supplementary Debian 0.98.5-1 record and does not establish the authorship of this exact bundled version.
- Anti-Grain Geometry 2.4: `agg/LICENSE` and `agg/AUTHORS` are copied from Orca's bundled source.
- semver.c: `semver/NOTICE` is extracted from the bundled source; `semver/LICENSE` is the MIT text from semver.c revision `bd1db234a68f305ed10268bd023df1ad672061d7`.
- fast_float and ankerl::unordered_dense 4.5.0: notices are extracted from their bundled headers.
- Shiny and stb_truetype: `shiny/NOTICE` and `stb-truetype/NOTICE` are extracted from the pinned Orca source headers listed in the inspected Linux compiler dependency log. Orca compiles the stb_truetype implementation in `Emboss.cpp`; this log alone does not establish which code survives final linking.
- libigl: `libigl/LICENSE.MPL2` is the Mozilla Public License 2.0 referenced by 119 of the 130 bundled files listed in the inspected Linux compiler dependency log. `libigl/TINYPLY-NOTICE` is extracted from the bundled tinyply 2.3.2 header, also listed in that log. Ten listed files have no license header in their first 35 lines; their Git blob hashes match the corresponding files in libigl v2.6.0, commit `40e7900ccbd767f1f360e0eb10f0f1a6432e0993`. That match establishes their source, not the license of each file. Orca's bundled PLY implementation is tinyply; it does not contain the `igl/ply.h` reviewed in the Prusa dependency audit. This does not establish the terms of every libigl file or complete the source-distribution review.
- zlib 1.2.13: `zlib/NOTICE` from the Assimp vendored source used for the inspected Linux static archive. Other builds may select a different source or version.

OrcaSlicer 2.5.1 retains the same 1,824 `deps_src` files as 2.5.0 outside the removed `deps_src/expat` directory and its top-level CMake file. The file comparison does not establish which dependencies are linked into a 2.5.1 build or resolve the remaining license questions above.

Compared with that 2.5.0 tree, OrcaSlicer 2.5.3 changes ADMesh and Clipper2 source and build files, and no longer vendors Expat. These notices do not establish which dependencies are linked in every build.

The copied and extracted notices have normalized trailing whitespace and final newlines. This directory does not replace the OrcaSlicer license or a review of the other bundled dependencies.
