# PrusaSlicer static dependencies

The PrusaSlicer 2.9.7 build links the following libraries statically:

- heatshrink 0.4.1: `heatshrink/LICENSE` from the pinned dependency source.
- LibBGCode revision `167c8e19a26e74de42bbb3622480ee04a9420394`: `libbgcode/LICENSE` from the pinned dependency source.
- miniz: `miniz/LICENSE` from the bundled PrusaSlicer source.
- QOI: `qoi/LICENSE` from the bundled `qoi.h` header.
- semver.c: `semver/LICENSE` from [upstream revision bd1db234](https://github.com/h2non/semver.c/blob/bd1db234a68f305ed10268bd023df1ad672061d7/LICENSE). The bundled source identifies copyright 2015–2017 Tomas Aparicio.

These notices cover only these dependencies. They do not replace the PrusaSlicer license or an audit of its other dependencies.
Line endings and trailing whitespace in the license files are normalized.
