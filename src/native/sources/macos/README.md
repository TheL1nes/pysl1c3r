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

The source distribution also includes the Open CASCADE source files, packed
together in `occt-sources.tar.xz` to avoid duplicating identical files. Prusa
uses [7.6.1](https://github.com/Open-Cascade-SAS/OCCT/archive/refs/tags/V7_6_1.zip)
(`b7cf65430d6f099adc9df1749473235de7941120b5b5dd356067d12d0909b1d3`);
Orca uses [8.0.1](https://github.com/Open-Cascade-SAS/OCCT/archive/refs/tags/V8_0_1.zip)
(`7c033d917ee8f040c0512d289dcc5f02c148889d5bac17c3e25639accb44f0da`).
The Prusa and Orca build recipes apply their respective upstream patches.
The source distribution includes those patches as `prusa-occt-toolkit.cmake`,
`orca-0001.patch` and `orca-0002.patch` alongside the source archive. The hashes
above identify the original archives verified before packing.

For example, the following rebuilds an Open CASCADE library from the extracted
source distribution and replaces it in a test environment. Choose `prusa` or
`orca` and the toolkit to rebuild. Use a clean directory for each backend.
On macOS 27 arm64, `TKernel` and `TKMath` were checked for both backends.
Other toolkits have not been verified.

```bash
set -euo pipefail
backend=orca
toolkit=TKernel
case "$backend" in
    prusa) version=7.6.1; archive=7_6_1; compiler=Ninja ;;
    orca) version=8.0.1; archive=8_0_1; compiler=clang ;;
    *) echo "Unknown backend: $backend" >&2; exit 1 ;;
esac
tar -xJf src/native/occt-sources/occt-sources.tar.xz
source_dir="OCCT-$archive"
if [ "$backend" = prusa ]; then
    cp src/native/occt-sources/prusa-occt-toolkit.cmake "$source_dir/adm/cmake/occt_toolkit.cmake"
else
    git -C "$source_dir" apply "$PWD/src/native/occt-sources/orca-0001.patch" \
        "$PWD/src/native/occt-sources/orca-0002.patch"
fi
# Modify the extracted source here if needed.
cmake -S "$source_dir" -B build-occt -G Ninja \
    -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_CXX_FLAGS_RELEASE='-O1 -DNDEBUG' \
    -DCMAKE_CXX_FLAGS=-fvisibility-inlines-hidden -DCMAKE_CXX_STANDARD=17 \
    -DCMAKE_OSX_ARCHITECTURES=arm64 \
    -DCMAKE_OSX_DEPLOYMENT_TARGET="$(sw_vers -productVersion | cut -d. -f1).0" \
    -DBUILD_LIBRARY_TYPE=Shared -DINSTALL_DIR_LAYOUT=Unix \
    -DUSE_TK=OFF -DUSE_TBB=OFF -DUSE_FREETYPE=OFF -DUSE_FFMPEG=OFF -DUSE_VTK=OFF \
    -DBUILD_MODULE_ApplicationFramework=OFF -DBUILD_MODULE_Draw=OFF \
    -DBUILD_MODULE_FoundationClasses=OFF -DBUILD_MODULE_ModelingAlgorithms=OFF \
    -DBUILD_MODULE_ModelingData=OFF -DBUILD_MODULE_Visualization=OFF
cmake --build build-occt --target "$toolkit" --parallel 1
libdir=$(python -c 'import sys; from importlib.metadata import distribution; print(distribution("pysl1c3r").locate_file("pysl1c3r/engines/" + sys.argv[1] + "_slicer/.dylibs"))' "$backend")
original="$libdir/lib$toolkit.$version.dylib"
rebuilt="build-occt/mac64/$compiler/lib/lib$toolkit.$version.dylib"
install_name_tool -id "$(otool -D "$original" | tail -1)" "$rebuilt"
otool -L "$rebuilt" | tail -n +3 | awk '{print $1}' | while read -r dependency; do
    case "$dependency" in
        */libTK*.dylib)
            name="${dependency##*/}"
            install_name_tool -change "$dependency" "@loader_path/${name%%.*}.$version.dylib" "$rebuilt"
            ;;
    esac
done
[ -e "$original.original" ] || cp -p "$original" "$original.original"
cp "$rebuilt" "$original"
```
