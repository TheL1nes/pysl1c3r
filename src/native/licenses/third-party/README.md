# Additional native dependency notices

These notices supplement the backend licenses. This inventory covers specific examined artifacts and does not establish that all distribution obligations or all statically linked dependencies have been resolved.

The macOS notes in `macos/` were copied from Homebrew packages corresponding to versions observed in the 0.7.1 wheel. The executable code sections matched the packages inspected on the runner; this does not prove full build provenance.

The OpenSSL SEED notice is extracted from `crypto/seed/seed.c` in the upstream
3.5.10 source archive. The examined macOS `libcrypto` exports SEED functions.

The `objc2` upstream notice in `rust/` discusses the Apple SDK origin of its generated bindings and leaves associated distribution terms unresolved.

# Linux shared-library notices

These Ubuntu 24.04 package notices correspond to the listed libraries in the published 0.7.1 Linux wheel. The wheel files matched the package binaries by SHA-256. Other builds must be checked separately.

License texts referenced by the package notices through
`/usr/share/common-licenses` are included in [common-licenses](linux/common-licenses/),
copied from the Ubuntu 24.04 base image with whitespace normalized.

| Package | Version | Libraries | Notice |
| --- | --- | --- | --- |
| `libblosc1` | `1.21.5+ds-1build1` | `libblosc.so.1` | [libblosc1.copyright](linux/libblosc1.copyright) |
| `libboost-chrono1.83.0t64` | `1.83.0-2.1ubuntu3.3` | `libboost_chrono.so.1.83.0` | [libboost-chrono1.83.0t64.copyright](linux/libboost-chrono1.83.0t64.copyright) |
| `libboost-filesystem1.83.0` | `1.83.0-2.1ubuntu3.3` | `libboost_filesystem.so.1.83.0` | [libboost-chrono1.83.0t64.copyright](linux/libboost-chrono1.83.0t64.copyright) |
| `libboost-iostreams1.83.0` | `1.83.0-2.1ubuntu3.3` | `libboost_iostreams.so.1.83.0` | [libboost-chrono1.83.0t64.copyright](linux/libboost-chrono1.83.0t64.copyright) |
| `libboost-log1.83.0` | `1.83.0-2.1ubuntu3.3` | `libboost_log.so.1.83.0` | [libboost-chrono1.83.0t64.copyright](linux/libboost-chrono1.83.0t64.copyright) |
| `libboost-nowide1.83.0` | `1.83.0-2.1ubuntu3.3` | `libboost_nowide.so.1.83.0` | [libboost-chrono1.83.0t64.copyright](linux/libboost-chrono1.83.0t64.copyright) |
| `libboost-thread1.83.0` | `1.83.0-2.1ubuntu3.3` | `libboost_thread.so.1.83.0` | [libboost-chrono1.83.0t64.copyright](linux/libboost-chrono1.83.0t64.copyright) |
| `libbrotli1` | `1.1.0-2ubuntu0.1` | `libbrotlicommon.so.1`, `libbrotlidec.so.1` | [libbrotli1.copyright](linux/libbrotli1.copyright) |
| `libbsd0` | `0.12.1-1build1.1` | `libbsd.so.0` | [libbsd0.copyright](linux/libbsd0.copyright) |
| `libbz2-1.0` | `1.0.8-5.1ubuntu0.1` | `libbz2.so.1.0` | [libbz2-1.0.copyright](linux/libbz2-1.0.copyright) |
| `libdeflate0` | `1.19-1build1.1` | `libdeflate.so.0` | [libdeflate0.copyright](linux/libdeflate0.copyright) |
| `libexpat1` | `2.6.1-2ubuntu0.9` | `libexpat.so.1` | [libexpat1.copyright](linux/libexpat1.copyright) |
| `libfontconfig1` | `2.15.0-1.1ubuntu2` | `libfontconfig.so.1` | [libfontconfig1.copyright](linux/libfontconfig1.copyright) |
| `libfreeimage3` | `3.18.0+ds2-10build4` | `libfreeimage.so.3` | [libfreeimage3.copyright](linux/libfreeimage3.copyright) |
| `libfreetype6` | `2.13.2+dfsg-1ubuntu0.2` | `libfreetype.so.6` | [libfreetype6.copyright](linux/libfreetype6.copyright) |
| `libgcc-s1` | `14.2.0-4ubuntu2~24.04.1` | `libgcc_s.so.1` | [gcc-14-base.copyright](linux/gcc-14-base.copyright) |
| `libgmp10` | `2:6.3.0+dfsg-2ubuntu6.1` | `libgmp.so.10` | [libgmp10.copyright](linux/libgmp10.copyright) |
| `libgomp1` | `14.2.0-4ubuntu2~24.04.1` | `libgomp.so.1` | [gcc-14-base.copyright](linux/gcc-14-base.copyright) |
| `libimath-3-1-29t64` | `3.1.9-3.1ubuntu2` | `libImath-3_1.so.29` | [libimath-3-1-29t64.copyright](linux/libimath-3-1-29t64.copyright) |
| `libjbig0` | `2.1-6.1ubuntu2` | `libjbig.so.0` | [libjbig0.copyright](linux/libjbig0.copyright) |
| `libjpeg-turbo8` | `2.1.5-2ubuntu2` | `libjpeg.so.8` | [libjpeg-turbo8.copyright](linux/libjpeg-turbo8.copyright) |
| `libjxr0t64` | `1.2~git20170615.f752187-5.1ubuntu2` | `libjpegxr.so.0`, `libjxrglue.so.0` | [libjxr0t64.copyright](linux/libjxr0t64.copyright) |
| `liblcms2-2` | `2.14-2ubuntu0.1` | `liblcms2.so.2` | [liblcms2-2.copyright](linux/liblcms2-2.copyright) |
| `liblerc4` | `4.0.0+ds-4ubuntu2` | `libLerc.so.4` | [liblerc4.copyright](linux/liblerc4.copyright) |
| `liblog4cplus-2.0.5t64` | `2.0.8-1.1ubuntu3` | `liblog4cplus-2.0.so.3` | [liblog4cplus-2.0.5t64.copyright](linux/liblog4cplus-2.0.5t64.copyright) |
| `liblz4-1` | `1.9.4-1build1.1` | `liblz4.so.1` | [liblz4-1.copyright](linux/liblz4-1.copyright) |
| `liblzma5` | `5.6.1+really5.4.5-1ubuntu0.4` | `liblzma.so.5` | [liblzma5.copyright](linux/liblzma5.copyright) |
| `libmd0` | `1.1.0-2build1.1` | `libmd.so.0` | [libmd0.copyright](linux/libmd0.copyright) |
| `libmpfr6` | `4.2.1-1build1.1` | `libmpfr.so.6` | [libmpfr6.copyright](linux/libmpfr6.copyright) |
| `libnlopt0` | `2.7.1-5build2` | `libnlopt.so.0` | [libnlopt0.copyright](linux/libnlopt0.copyright) |
| `libnoise0` | `1.0.0+repack-1build1` | `libnoise.so.0` | [libnoise0.copyright](linux/libnoise0.copyright) |
| `libocct-data-exchange-7.6t64` | `7.6.3+dfsg1-7.1build1` | `libTKSTEP.so.7`, `libTKSTEP209.so.7`, `libTKSTEPAttr.so.7`, `libTKSTEPBase.so.7`, `libTKXCAF.so.7`, `libTKXDESTEP.so.7`, `libTKXSBase.so.7` | [libocct-data-exchange-7.6t64.copyright](linux/libocct-data-exchange-7.6t64.copyright) |
| `libocct-foundation-7.6t64` | `7.6.3+dfsg1-7.1build1` | `libTKMath.so.7`, `libTKernel.so.7` | [libocct-foundation-7.6t64.copyright](linux/libocct-foundation-7.6t64.copyright) |
| `libocct-modeling-algorithms-7.6t64` | `7.6.3+dfsg1-7.1build1` | `libTKBO.so.7`, `libTKGeomAlgo.so.7`, `libTKHLR.so.7`, `libTKMesh.so.7`, `libTKPrim.so.7`, `libTKShHealing.so.7`, `libTKTopAlgo.so.7` | [libocct-modeling-algorithms-7.6t64.copyright](linux/libocct-modeling-algorithms-7.6t64.copyright) |
| `libocct-modeling-data-7.6t64` | `7.6.3+dfsg1-7.1build1` | `libTKBRep.so.7`, `libTKG2d.so.7`, `libTKG3d.so.7`, `libTKGeomBase.so.7` | [libocct-modeling-data-7.6t64.copyright](linux/libocct-modeling-data-7.6t64.copyright) |
| `libocct-ocaf-7.6t64` | `7.6.3+dfsg1-7.1build1` | `libTKCAF.so.7`, `libTKCDF.so.7`, `libTKLCAF.so.7`, `libTKVCAF.so.7` | [libocct-ocaf-7.6t64.copyright](linux/libocct-ocaf-7.6t64.copyright) |
| `libocct-visualization-7.6t64` | `7.6.3+dfsg1-7.1build1` | `libTKService.so.7`, `libTKV3d.so.7` | [libocct-visualization-7.6t64.copyright](linux/libocct-visualization-7.6t64.copyright) |
| `libopenexr-3-1-30` | `3.1.5-5.1build3` | `libIex-3_1.so.30`, `libIlmThread-3_1.so.30`, `libOpenEXR-3_1.so.30` | [libopenexr-3-1-30.copyright](linux/libopenexr-3-1-30.copyright) |
| `libopenjp2-7` | `2.5.0-2ubuntu0.6` | `libopenjp2.so.7` | [libopenjp2-7.copyright](linux/libopenjp2-7.copyright) |
| `libopenvdb10.0t64` | `10.0.1-2.1build5` | `libopenvdb.so.10.0` | [libopenvdb10.0t64.copyright](linux/libopenvdb10.0t64.copyright) |
| `libpng16-16t64` | `1.6.43-5ubuntu0.7` | `libpng16.so.16` | [libpng16-16t64.copyright](linux/libpng16-16t64.copyright) |
| `libqhull-r8.0` | `2020.2-6build1` | `libqhull_r.so.8.0` | [libqhull-r8.0.copyright](linux/libqhull-r8.0.copyright) |
| `libqhullcpp8.0` | `2020.2-6build1` | `libqhullcpp.so.8.0` | [libqhullcpp8.0.copyright](linux/libqhullcpp8.0.copyright) |
| `libraw23t64` | `0.21.2-2.1ubuntu0.24.04.2` | `libraw.so.23` | [libraw23t64.copyright](linux/libraw23t64.copyright) |
| `libsharpyuv0` | `1.3.2-0.4build3` | `libsharpyuv.so.0` | [libsharpyuv0.copyright](linux/libsharpyuv0.copyright) |
| `libsnappy1v5` | `1.1.10-1build1` | `libsnappy.so.1` | [libsnappy1v5.copyright](linux/libsnappy1v5.copyright) |
| `libssl3t64` | `3.0.13-0ubuntu3.18` | `libcrypto.so.3` | [libssl3t64.copyright](linux/libssl3t64.copyright) |
| `libstdc++6` | `14.2.0-4ubuntu2~24.04.1` | `libstdc++.so.6` | [gcc-14-base.copyright](linux/gcc-14-base.copyright) |
| `libtbb12` | `2021.11.0-2ubuntu2` | `libtbb.so.12` | [libtbb12.copyright](linux/libtbb12.copyright) |
| `libtbbmalloc2` | `2021.11.0-2ubuntu2` | `libtbbmalloc.so.2` | [libtbbmalloc2.copyright](linux/libtbbmalloc2.copyright) |
| `libtiff6` | `4.5.1+git230720-4ubuntu2.7` | `libtiff.so.6` | [libtiff6.copyright](linux/libtiff6.copyright) |
| `libwebp7` | `1.3.2-0.4build3` | `libwebp.so.7` | [libwebp7.copyright](linux/libwebp7.copyright) |
| `libwebpmux3` | `1.3.2-0.4build3` | `libwebpmux.so.3` | [libwebpmux3.copyright](linux/libwebpmux3.copyright) |
| `libx11-6` | `2:1.8.7-1ubuntu0.1` | `libX11.so.6` | [libx11-6.copyright](linux/libx11-6.copyright) |
| `libxau6` | `1:1.0.9-1build6` | `libXau.so.6` | [libxau6.copyright](linux/libxau6.copyright) |
| `libxcb1` | `1.15-1ubuntu2` | `libxcb.so.1` | [libxcb1.copyright](linux/libxcb1.copyright) |
| `libxdmcp6` | `1:1.1.3-0ubuntu6` | `libXdmcp.so.6` | [libxdmcp6.copyright](linux/libxdmcp6.copyright) |
| `libz3-4` | `4.8.12-3.1build1` | `libz3.so.4` | [libz3-4.copyright](linux/libz3-4.copyright) |
| `libzstd1` | `1.5.5+dfsg2-2build1.1` | `libzstd.so.1` | [libzstd1.copyright](linux/libzstd1.copyright) |
| `zlib1g` | `1:1.3.dfsg-3.1ubuntu2.3` | `libz.so.1` | [zlib1g.copyright](linux/zlib1g.copyright) |

# Dragonfruit Rust dependency notices

These crates occur in the normal dependency trees for the Linux and macOS targets, resolved from the 0.7.1 `Cargo.lock` with the build features. Inclusion in the dependency tree does not prove that code from every crate survives linking. Their licenses were copied from the crates.io source archives; the two `objc2` notices are from the upstream revision recorded by the crates.

| Crate | Version | Declared license | Notices |
| --- | --- | --- | --- |
| `adler2` | `2.0.1` | 0BSD OR MIT OR Apache-2.0 | [LICENSE-0BSD](rust/adler2-2.0.1/LICENSE-0BSD), [LICENSE-APACHE](rust/adler2-2.0.1/LICENSE-APACHE), [LICENSE-MIT](rust/adler2-2.0.1/LICENSE-MIT) |
| `aead` | `0.5.2` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/aead-0.5.2/LICENSE-APACHE), [LICENSE-MIT](rust/aead-0.5.2/LICENSE-MIT) |
| `aes` | `0.8.4` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/aes-0.8.4/LICENSE-APACHE), [LICENSE-MIT](rust/aes-0.8.4/LICENSE-MIT) |
| `aes-gcm` | `0.10.3` | Apache-2.0 OR MIT | [LICENSE-APACHE](rust/aes-gcm-0.10.3/LICENSE-APACHE), [LICENSE-MIT](rust/aes-gcm-0.10.3/LICENSE-MIT) |
| `aes-kw` | `0.2.1` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/aes-kw-0.2.1/LICENSE-APACHE), [LICENSE-MIT](rust/aes-kw-0.2.1/LICENSE-MIT) |
| `argon2` | `0.5.3` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/argon2-0.5.3/LICENSE-APACHE), [LICENSE-MIT](rust/argon2-0.5.3/LICENSE-MIT) |
| `base64` | `0.22.1` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/base64-0.22.1/LICENSE-APACHE), [LICENSE-MIT](rust/base64-0.22.1/LICENSE-MIT) |
| `base64ct` | `1.8.3` | Apache-2.0 OR MIT | [LICENSE-APACHE](rust/base64ct-1.8.3/LICENSE-APACHE), [LICENSE-MIT](rust/base64ct-1.8.3/LICENSE-MIT) |
| `bitflags` | `1.3.2` | MIT/Apache-2.0 | [LICENSE-APACHE](rust/bitflags-1.3.2/LICENSE-APACHE), [LICENSE-MIT](rust/bitflags-1.3.2/LICENSE-MIT) |
| `bitflags` | `2.13.2` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/bitflags-2.13.2/LICENSE-APACHE), [LICENSE-MIT](rust/bitflags-2.13.2/LICENSE-MIT) |
| `blake2` | `0.10.6` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/blake2-0.10.6/LICENSE-APACHE), [LICENSE-MIT](rust/blake2-0.10.6/LICENSE-MIT) |
| `block-buffer` | `0.10.4` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/block-buffer-0.10.4/LICENSE-APACHE), [LICENSE-MIT](rust/block-buffer-0.10.4/LICENSE-MIT) |
| `block-padding` | `0.3.3` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/block-padding-0.3.3/LICENSE-APACHE), [LICENSE-MIT](rust/block-padding-0.3.3/LICENSE-MIT) |
| `bumpalo` | `3.20.3` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/bumpalo-3.20.3/LICENSE-APACHE), [LICENSE-MIT](rust/bumpalo-3.20.3/LICENSE-MIT) |
| `byteorder` | `1.5.0` | Unlicense OR MIT | [COPYING](rust/byteorder-1.5.0/COPYING), [LICENSE-MIT](rust/byteorder-1.5.0/LICENSE-MIT), [UNLICENSE](rust/byteorder-1.5.0/UNLICENSE) |
| `cbc` | `0.1.2` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/cbc-0.1.2/LICENSE-APACHE), [LICENSE-MIT](rust/cbc-0.1.2/LICENSE-MIT) |
| `cfg-if` | `1.0.5` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/cfg-if-1.0.5/LICENSE-APACHE), [LICENSE-MIT](rust/cfg-if-1.0.5/LICENSE-MIT) |
| `chacha20` | `0.9.1` | Apache-2.0 OR MIT | [LICENSE-APACHE](rust/chacha20-0.9.1/LICENSE-APACHE), [LICENSE-MIT](rust/chacha20-0.9.1/LICENSE-MIT) |
| `chacha20poly1305` | `0.10.1` | Apache-2.0 OR MIT | [LICENSE-APACHE](rust/chacha20poly1305-0.10.1/LICENSE-APACHE), [LICENSE-MIT](rust/chacha20poly1305-0.10.1/LICENSE-MIT) |
| `cipher` | `0.4.4` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/cipher-0.4.4/LICENSE-APACHE), [LICENSE-MIT](rust/cipher-0.4.4/LICENSE-MIT) |
| `cpufeatures` | `0.2.17` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/cpufeatures-0.2.17/LICENSE-APACHE), [LICENSE-MIT](rust/cpufeatures-0.2.17/LICENSE-MIT) |
| `crc32c` | `0.6.9` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/crc32c-0.6.9/LICENSE-APACHE), [LICENSE-MIT](rust/crc32c-0.6.9/LICENSE-MIT) |
| `crc32fast` | `1.5.4` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/crc32fast-1.5.4/LICENSE-APACHE), [LICENSE-MIT](rust/crc32fast-1.5.4/LICENSE-MIT) |
| `crossbeam-channel` | `0.5.17` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/crossbeam-channel-0.5.17/LICENSE-APACHE), [LICENSE-MIT](rust/crossbeam-channel-0.5.17/LICENSE-MIT), [LICENSE-THIRD-PARTY](rust/crossbeam-channel-0.5.17/LICENSE-THIRD-PARTY) |
| `crossbeam-deque` | `0.8.8` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/crossbeam-deque-0.8.8/LICENSE-APACHE), [LICENSE-MIT](rust/crossbeam-deque-0.8.8/LICENSE-MIT) |
| `crossbeam-epoch` | `0.9.21` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/crossbeam-epoch-0.9.21/LICENSE-APACHE), [LICENSE-MIT](rust/crossbeam-epoch-0.9.21/LICENSE-MIT) |
| `crossbeam-utils` | `0.8.23` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/crossbeam-utils-0.8.23/LICENSE-APACHE), [LICENSE-MIT](rust/crossbeam-utils-0.8.23/LICENSE-MIT) |
| `crypto-common` | `0.1.7` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/crypto-common-0.1.7/LICENSE-APACHE), [LICENSE-MIT](rust/crypto-common-0.1.7/LICENSE-MIT) |
| `ctr` | `0.9.2` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/ctr-0.9.2/LICENSE-APACHE), [LICENSE-MIT](rust/ctr-0.9.2/LICENSE-MIT) |
| `curve25519-dalek` | `4.1.3` | BSD-3-Clause | [LICENSE](rust/curve25519-dalek-4.1.3/LICENSE) |
| `curve25519-dalek-derive` | `0.1.1` | MIT/Apache-2.0 | [LICENSE-APACHE](rust/curve25519-dalek-derive-0.1.1/LICENSE-APACHE), [LICENSE-MIT](rust/curve25519-dalek-derive-0.1.1/LICENSE-MIT) |
| `deranged` | `0.5.9` | MIT OR Apache-2.0 | [LICENSE-Apache](rust/deranged-0.5.9/LICENSE-Apache), [LICENSE-MIT](rust/deranged-0.5.9/LICENSE-MIT) |
| `digest` | `0.10.7` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/digest-0.10.7/LICENSE-APACHE), [LICENSE-MIT](rust/digest-0.10.7/LICENSE-MIT) |
| `either` | `1.19.0` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/either-1.19.0/LICENSE-APACHE), [LICENSE-MIT](rust/either-1.19.0/LICENSE-MIT) |
| `equivalent` | `1.0.3` | Apache-2.0 OR MIT | [LICENSE-APACHE](rust/equivalent-1.0.3/LICENSE-APACHE), [LICENSE-MIT](rust/equivalent-1.0.3/LICENSE-MIT) |
| `fdeflate` | `0.3.7` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/fdeflate-0.3.7/LICENSE-APACHE), [LICENSE-MIT](rust/fdeflate-0.3.7/LICENSE-MIT) |
| `flate2` | `1.1.10` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/flate2-1.1.10/LICENSE-APACHE), [LICENSE-MIT](rust/flate2-1.1.10/LICENSE-MIT) |
| `generic-array` | `0.14.7` | MIT | [LICENSE](rust/generic-array-0.14.7/LICENSE) |
| `getrandom` | `0.2.17` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/getrandom-0.2.17/LICENSE-APACHE), [LICENSE-MIT](rust/getrandom-0.2.17/LICENSE-MIT) |
| `getrandom` | `0.4.3` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/getrandom-0.4.3/LICENSE-APACHE), [LICENSE-MIT](rust/getrandom-0.4.3/LICENSE-MIT) |
| `ghash` | `0.5.1` | Apache-2.0 OR MIT | [LICENSE-APACHE](rust/ghash-0.5.1/LICENSE-APACHE), [LICENSE-MIT](rust/ghash-0.5.1/LICENSE-MIT) |
| `hashbrown` | `0.17.1` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/hashbrown-0.17.1/LICENSE-APACHE), [LICENSE-MIT](rust/hashbrown-0.17.1/LICENSE-MIT) |
| `heck` | `0.5.0` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/heck-0.5.0/LICENSE-APACHE), [LICENSE-MIT](rust/heck-0.5.0/LICENSE-MIT) |
| `hkdf` | `0.12.4` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/hkdf-0.12.4/LICENSE-APACHE), [LICENSE-MIT](rust/hkdf-0.12.4/LICENSE-MIT) |
| `hmac` | `0.12.1` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/hmac-0.12.1/LICENSE-APACHE), [LICENSE-MIT](rust/hmac-0.12.1/LICENSE-MIT) |
| `i_float` | `5.0.0` | MIT | [LICENSE](rust/i_float-5.0.0/LICENSE) |
| `i_key_sort` | `0.12.0` | MIT | Existing Dragonfruit plugin notice: `LICENSE-i_key_sort-0.12.0` |
| `i_overlay` | `9.1.0` | MIT OR Apache-2.0 | Existing Dragonfruit plugin notice: `LICENSE-i_overlay-9.1.0` |
| `i_shape` | `5.0.0` | MIT | [LICENSE](rust/i_shape-5.0.0/LICENSE) |
| `i_tree` | `0.20.0` | MIT | [LICENSE](rust/i_tree-0.20.0/LICENSE) |
| `indexmap` | `2.14.2` | Apache-2.0 OR MIT | [LICENSE-APACHE](rust/indexmap-2.14.2/LICENSE-APACHE), [LICENSE-MIT](rust/indexmap-2.14.2/LICENSE-MIT) |
| `indoc` | `2.0.8` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/indoc-2.0.8/LICENSE-APACHE), [LICENSE-MIT](rust/indoc-2.0.8/LICENSE-MIT) |
| `inout` | `0.1.4` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/inout-0.1.4/LICENSE-APACHE), [LICENSE-MIT](rust/inout-0.1.4/LICENSE-MIT) |
| `itoa` | `1.0.18` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/itoa-1.0.18/LICENSE-APACHE), [LICENSE-MIT](rust/itoa-1.0.18/LICENSE-MIT) |
| `libc` | `0.2.191` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/libc-0.2.191/LICENSE-APACHE), [LICENSE-MIT](rust/libc-0.2.191/LICENSE-MIT) |
| `libdeflate-sys` | `1.26.1` | Apache-2.0 | [LICENSE](rust/libdeflate-sys-1.26.1/LICENSE) |
| `libdeflater` | `1.26.1` | Apache-2.0 | [LICENSE](rust/libdeflater-1.26.1/LICENSE) |
| `libm` | `0.2.16` | MIT | [LICENSE.txt](rust/libm-0.2.16/LICENSE.txt) |
| `log` | `0.4.35` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/log-0.4.35/LICENSE-APACHE), [LICENSE-MIT](rust/log-0.4.35/LICENSE-MIT) |
| `md-5` | `0.10.6` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/md-5-0.10.6/LICENSE-APACHE), [LICENSE-MIT](rust/md-5-0.10.6/LICENSE-MIT) |
| `memchr` | `2.8.3` | Unlicense OR MIT | [COPYING](rust/memchr-2.8.3/COPYING), [LICENSE-MIT](rust/memchr-2.8.3/LICENSE-MIT), [UNLICENSE](rust/memchr-2.8.3/UNLICENSE) |
| `memoffset` | `0.9.1` | MIT | [LICENSE](rust/memoffset-0.9.1/LICENSE) |
| `miniz_oxide` | `0.8.9` | MIT OR Zlib OR Apache-2.0 | [LICENSE](rust/miniz_oxide-0.8.9/LICENSE), [LICENSE-APACHE.md](rust/miniz_oxide-0.8.9/LICENSE-APACHE.md), [LICENSE-MIT.md](rust/miniz_oxide-0.8.9/LICENSE-MIT.md), [LICENSE-ZLIB.md](rust/miniz_oxide-0.8.9/LICENSE-ZLIB.md) |
| `miniz_oxide` | `0.9.1` | MIT OR Zlib OR Apache-2.0 | [LICENSE](rust/miniz_oxide-0.9.1/LICENSE), [LICENSE-APACHE.md](rust/miniz_oxide-0.9.1/LICENSE-APACHE.md), [LICENSE-MIT.md](rust/miniz_oxide-0.9.1/LICENSE-MIT.md), [LICENSE-ZLIB.md](rust/miniz_oxide-0.9.1/LICENSE-ZLIB.md) |
| `nix` | `0.31.3` | MIT | [LICENSE](rust/nix-0.31.3/LICENSE) |
| `num-conv` | `0.2.2` | MIT OR Apache-2.0 | [LICENSE-Apache](rust/num-conv-0.2.2/LICENSE-Apache), [LICENSE-MIT](rust/num-conv-0.2.2/LICENSE-MIT) |
| `objc2-core-foundation` | `0.3.2` | Zlib OR Apache-2.0 OR MIT | [LICENSE-APACHE](rust/objc2-core-foundation-0.3.2/LICENSE-APACHE), [LICENSE.md](rust/objc2-core-foundation-0.3.2/LICENSE.md) |
| `objc2-io-kit` | `0.3.2` | Zlib OR Apache-2.0 OR MIT | [LICENSE-APACHE](rust/objc2-io-kit-0.3.2/LICENSE-APACHE), [LICENSE.md](rust/objc2-io-kit-0.3.2/LICENSE.md) |
| `once_cell` | `1.21.4` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/once_cell-1.21.4/LICENSE-APACHE), [LICENSE-MIT](rust/once_cell-1.21.4/LICENSE-MIT) |
| `opaque-debug` | `0.3.1` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/opaque-debug-0.3.1/LICENSE-APACHE), [LICENSE-MIT](rust/opaque-debug-0.3.1/LICENSE-MIT) |
| `password-hash` | `0.5.0` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/password-hash-0.5.0/LICENSE-APACHE), [LICENSE-MIT](rust/password-hash-0.5.0/LICENSE-MIT) |
| `png` | `0.17.16` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/png-0.17.16/LICENSE-APACHE), [LICENSE-MIT](rust/png-0.17.16/LICENSE-MIT) |
| `poly1305` | `0.8.0` | Apache-2.0 OR MIT | [LICENSE-APACHE](rust/poly1305-0.8.0/LICENSE-APACHE), [LICENSE-MIT](rust/poly1305-0.8.0/LICENSE-MIT) |
| `polyval` | `0.6.2` | Apache-2.0 OR MIT | [LICENSE-APACHE](rust/polyval-0.6.2/LICENSE-APACHE), [LICENSE-MIT](rust/polyval-0.6.2/LICENSE-MIT) |
| `powerfmt` | `0.2.1` | MIT OR Apache-2.0 | [LICENSE-Apache](rust/powerfmt-0.2.1/LICENSE-Apache), [LICENSE-MIT](rust/powerfmt-0.2.1/LICENSE-MIT) |
| `ppv-lite86` | `0.2.21` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/ppv-lite86-0.2.21/LICENSE-APACHE), [LICENSE-MIT](rust/ppv-lite86-0.2.21/LICENSE-MIT) |
| `proc-macro2` | `1.0.107` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/proc-macro2-1.0.107/LICENSE-APACHE), [LICENSE-MIT](rust/proc-macro2-1.0.107/LICENSE-MIT) |
| `pyo3` | `0.27.2` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/pyo3-0.27.2/LICENSE-APACHE), [LICENSE-MIT](rust/pyo3-0.27.2/LICENSE-MIT) |
| `pyo3-build-config` | `0.27.2` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/pyo3-build-config-0.27.2/LICENSE-APACHE), [LICENSE-MIT](rust/pyo3-build-config-0.27.2/LICENSE-MIT) |
| `pyo3-ffi` | `0.27.2` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/pyo3-ffi-0.27.2/LICENSE-APACHE), [LICENSE-MIT](rust/pyo3-ffi-0.27.2/LICENSE-MIT) |
| `pyo3-macros` | `0.27.2` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/pyo3-macros-0.27.2/LICENSE-APACHE), [LICENSE-MIT](rust/pyo3-macros-0.27.2/LICENSE-MIT) |
| `pyo3-macros-backend` | `0.27.2` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/pyo3-macros-backend-0.27.2/LICENSE-APACHE), [LICENSE-MIT](rust/pyo3-macros-backend-0.27.2/LICENSE-MIT) |
| `quote` | `1.0.47` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/quote-1.0.47/LICENSE-APACHE), [LICENSE-MIT](rust/quote-1.0.47/LICENSE-MIT) |
| `rand` | `0.8.8` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/rand-0.8.8/LICENSE-APACHE), [LICENSE-MIT](rust/rand-0.8.8/LICENSE-MIT) |
| `rand_chacha` | `0.3.1` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/rand_chacha-0.3.1/LICENSE-APACHE), [LICENSE-MIT](rust/rand_chacha-0.3.1/LICENSE-MIT) |
| `rand_core` | `0.6.4` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/rand_core-0.6.4/LICENSE-APACHE), [LICENSE-MIT](rust/rand_core-0.6.4/LICENSE-MIT) |
| `rayon` | `1.12.0` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/rayon-1.12.0/LICENSE-APACHE), [LICENSE-MIT](rust/rayon-1.12.0/LICENSE-MIT) |
| `rayon-core` | `1.13.0` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/rayon-core-1.13.0/LICENSE-APACHE), [LICENSE-MIT](rust/rayon-core-1.13.0/LICENSE-MIT) |
| `serde` | `1.0.229` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/serde-1.0.229/LICENSE-APACHE), [LICENSE-MIT](rust/serde-1.0.229/LICENSE-MIT) |
| `serde_core` | `1.0.229` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/serde_core-1.0.229/LICENSE-APACHE), [LICENSE-MIT](rust/serde_core-1.0.229/LICENSE-MIT) |
| `serde_derive` | `1.0.229` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/serde_derive-1.0.229/LICENSE-APACHE), [LICENSE-MIT](rust/serde_derive-1.0.229/LICENSE-MIT) |
| `serde_json` | `1.0.154` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/serde_json-1.0.154/LICENSE-APACHE), [LICENSE-MIT](rust/serde_json-1.0.154/LICENSE-MIT) |
| `sha2` | `0.10.9` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/sha2-0.10.9/LICENSE-APACHE), [LICENSE-MIT](rust/sha2-0.10.9/LICENSE-MIT) |
| `simd-adler32` | `0.3.10` | MIT | [LICENSE.md](rust/simd-adler32-0.3.10/LICENSE.md) |
| `subtle` | `2.6.1` | BSD-3-Clause | [LICENSE](rust/subtle-2.6.1/LICENSE) |
| `syn` | `2.0.119` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/syn-2.0.119/LICENSE-APACHE), [LICENSE-MIT](rust/syn-2.0.119/LICENSE-MIT) |
| `syn` | `3.0.9` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/syn-3.0.9/LICENSE-APACHE), [LICENSE-MIT](rust/syn-3.0.9/LICENSE-MIT) |
| `sysinfo` | `0.38.4` | MIT | [LICENSE](rust/sysinfo-0.38.4/LICENSE) |
| `target-lexicon` | `0.13.5` | Apache-2.0 WITH LLVM-exception | [LICENSE](rust/target-lexicon-0.13.5/LICENSE) |
| `thiserror` | `1.0.69` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/thiserror-1.0.69/LICENSE-APACHE), [LICENSE-MIT](rust/thiserror-1.0.69/LICENSE-MIT) |
| `thiserror-impl` | `1.0.69` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/thiserror-impl-1.0.69/LICENSE-APACHE), [LICENSE-MIT](rust/thiserror-impl-1.0.69/LICENSE-MIT) |
| `time` | `0.3.47` | MIT OR Apache-2.0 | [LICENSE-Apache](rust/time-0.3.47/LICENSE-Apache), [LICENSE-MIT](rust/time-0.3.47/LICENSE-MIT) |
| `time-core` | `0.1.8` | MIT OR Apache-2.0 | [LICENSE-Apache](rust/time-core-0.1.8/LICENSE-Apache), [LICENSE-MIT](rust/time-core-0.1.8/LICENSE-MIT) |
| `typed-path` | `0.13.0` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/typed-path-0.13.0/LICENSE-APACHE), [LICENSE-MIT](rust/typed-path-0.13.0/LICENSE-MIT) |
| `typenum` | `1.20.1` | MIT OR Apache-2.0 | [LICENSE](rust/typenum-1.20.1/LICENSE), [LICENSE-APACHE](rust/typenum-1.20.1/LICENSE-APACHE), [LICENSE-MIT](rust/typenum-1.20.1/LICENSE-MIT) |
| `unicode-ident` | `1.0.27` | (MIT OR Apache-2.0) AND Unicode-3.0 | [LICENSE-APACHE](rust/unicode-ident-1.0.27/LICENSE-APACHE), [LICENSE-MIT](rust/unicode-ident-1.0.27/LICENSE-MIT), [LICENSE-UNICODE](rust/unicode-ident-1.0.27/LICENSE-UNICODE) |
| `unindent` | `0.2.4` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/unindent-0.2.4/LICENSE-APACHE), [LICENSE-MIT](rust/unindent-0.2.4/LICENSE-MIT) |
| `universal-hash` | `0.5.1` | MIT OR Apache-2.0 | [LICENSE-APACHE](rust/universal-hash-0.5.1/LICENSE-APACHE), [LICENSE-MIT](rust/universal-hash-0.5.1/LICENSE-MIT) |
| `x25519-dalek` | `2.0.1` | BSD-3-Clause | [LICENSE](rust/x25519-dalek-2.0.1/LICENSE) |
| `zerocopy` | `0.8.63` | BSD-2-Clause OR Apache-2.0 OR MIT | [LICENSE-APACHE](rust/zerocopy-0.8.63/LICENSE-APACHE), [LICENSE-BSD](rust/zerocopy-0.8.63/LICENSE-BSD), [LICENSE-MIT](rust/zerocopy-0.8.63/LICENSE-MIT) |
| `zeroize` | `1.9.1` | Apache-2.0 OR MIT | [LICENSE-APACHE](rust/zeroize-1.9.1/LICENSE-APACHE), [LICENSE-MIT](rust/zeroize-1.9.1/LICENSE-MIT) |
| `zeroize_derive` | `1.5.0` | Apache-2.0 OR MIT | [LICENSE-APACHE](rust/zeroize_derive-1.5.0/LICENSE-APACHE), [LICENSE-MIT](rust/zeroize_derive-1.5.0/LICENSE-MIT) |
| `zip` | `0.6.6` | MIT | [LICENSE](rust/zip-0.6.6/LICENSE) |
| `zip` | `9.1.3` | MIT | [LICENSE](rust/zip-9.1.3/LICENSE) |
| `zlib-rs` | `0.6.8` | Zlib | [LICENSE](rust/zlib-rs-0.6.8/LICENSE) |
| `zmij` | `1.0.23` | MIT | [LICENSE-MIT](rust/zmij-1.0.23/LICENSE-MIT) |
| `zopfli` | `0.8.4` | Apache-2.0 | [COPYING](rust/zopfli-0.8.4/COPYING) |
| `zstd` | `0.13.4` | BSD-3-Clause | [LICENSE](rust/zstd-0.13.4/LICENSE) |
| `zstd-safe` | `7.4.0` | BSD-3-Clause | [LICENSE](rust/zstd-safe-7.4.0/LICENSE) |
| `zstd-sys` | `2.1.2+zstd.1.5.7` | BSD-3-Clause | [LICENSE](rust/zstd-sys-2.1.2+zstd.1.5.7/LICENSE), [LICENSE.BSD-3-Clause](rust/zstd-sys-2.1.2+zstd.1.5.7/LICENSE.BSD-3-Clause) |
