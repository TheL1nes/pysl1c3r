# PrusaSlicer static dependencies

The PrusaSlicer 2.9.7 build links the following libraries statically:

- heatshrink 0.4.1: `heatshrink/LICENSE` from the pinned dependency source.
- LibBGCode revision `167c8e19a26e74de42bbb3622480ee04a9420394`: `libbgcode/LICENSE` from the pinned dependency source.
- miniz: `miniz/LICENSE` from the bundled PrusaSlicer source.
- GLU tessellation: `glu-libtess/LICENSE` extracted from `bundled_deps/glu-libtess/src/mesh.c`.
- QOI: `qoi/LICENSE` extracted from `bundled_deps/qoi/qoi.h`.
- ankerl::unordered_dense: `unordered-dense/LICENSE` extracted from `bundled_deps/ankerl/ankerl/unordered_dense.h`.

These notices cover only these dependencies. They do not replace the PrusaSlicer license or an audit of its other dependencies.
Line endings and trailing whitespace in the license files are normalized.
