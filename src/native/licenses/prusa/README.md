# PrusaSlicer static dependencies

The PrusaSlicer 2.9.7 build links the following libraries statically:

- heatshrink 0.4.1: `heatshrink/LICENSE` from the pinned dependency source.
- LibBGCode revision `167c8e19a26e74de42bbb3622480ee04a9420394`: `libbgcode/LICENSE` from the pinned dependency source.
- miniz: `miniz/LICENSE` from the bundled PrusaSlicer source.
- QOI: `qoi/LICENSE` from the bundled `qoi.h` header.
- semver.c: `semver/LICENSE` from [upstream revision bd1db234](https://github.com/h2non/semver.c/blob/bd1db234a68f305ed10268bd023df1ad672061d7/LICENSE). The bundled source identifies copyright 2015–2017 Tomas Aparicio.
- AGG: `agg/LICENSE` from the bundled source's `agg/copying`.
- GLU tessellator: `glu-libtess/LICENSE` from the bundled `tess.c` header.
- ankerl::unordered_dense 3.1.1: `ankerl/LICENSE` from the bundled header.
- libnest2d: `libnest2d/LICENSE` from the bundled source. `libnest2d/GPL-3` is the GNU GPL text incorporated by the LGPL.
- libigl: `libigl/MPL-2.0` is the license referenced by the bundled `random_points_on_mesh.h` and other source files.
- ADMesh: `admesh/NOTICE` preserves the notice from the bundled source and `admesh/COPYING` provides GPL-2.0-or-later terms.
- Clipper 6.4.2: `clipper/NOTICE` preserves the bundled source notice and `clipper/LICENSE` provides the Boost Software License 1.0.
- NanoSVG: `nanosvg/NOTICE` preserves the license notice from the dependency header.
- tcb::span: `tcbspan/NOTICE` preserves the bundled header notice. Its Boost Software License 1.0 is included in `clipper/LICENSE`.

The GPL and MPL texts come from `/usr/share/common-licenses`. The Linux binding contains symbols from these libraries, but the notices do not establish the exact linked source or complete the audit. Source distribution and relinking for libnest2d remain to be reviewed.

The checked Ubuntu 24.04 Linux rebuild also used `libeigen3-dev` 3.4.0-4build0.1, `nlohmann-json3-dev` 3.11.3-1 and `libcereal-dev` 1.3.2+dfsg-5. Their package copyright files are in `eigen-linux`, `nlohmann-json-linux` and `cereal-linux`; `libigl/MPL-2.0` supplies the referenced MPL text. Other dependency prefixes and macOS may use different versions and need separate verification.

These notices do not replace the PrusaSlicer license or an audit of its other dependencies.
Line endings and trailing whitespace in the license files are normalized.
