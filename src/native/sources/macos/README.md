# macOS native dependency sources

These are the unmodified source archives pinned by the default macOS Prusa and
Orca builds. If supplying prebuilt libraries or a custom dependency prefix,
verify and distribute the corresponding sources separately. The source
distribution contains the build recipes and patches. The script
`scripts/build_wheel.sh` applies `src/native/core/macos-dynamic-dependencies.patch`
to the Prusa recipes. `src/native/deps/CMakeLists.txt` builds libnoise as a
shared library for Orca.

| Archive | SHA-256 |
| --- | --- |
| `gmp-6.2.1.tar.bz2` | `eae9326beb4158c386e39a356818031bd28f3124cf915f8c5b1dc4c7a36b4d7c` |
| `mpfr-4.2.1.tar.bz2` | `b9df93635b20e4089c29623b19420c4ac848a1b29df1cfd59f26cab0d2666aa0` |
| `nlopt-2.5.0.tar.gz` | `c6dd7a5701fff8ad5ebb45a3dc8e757e61d52658de3918e38bab233e7fd3b4ae` |
| `libnoise-1.0.zip` | `96ffd6cc47898dd8147aab53d7d1b1911b507d9dbaecd5613ca2649468afd8b6` |

Their license texts are included under `pysl1c3r/licenses/prusa` and
`pysl1c3r/licenses/orca`.
