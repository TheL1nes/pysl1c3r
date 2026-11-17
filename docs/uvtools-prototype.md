# UVTools in-process prototype

The UVTools integration is experimental and included only in wheels built with its native bundle. It pins UVtools 7.1.2 source revision [`c2d984c50a80409ec9ca11775e3687e9f3719caa`](https://github.com/sn4k3/UVtools/tree/c2d984c50a80409ec9ca11775e3687e9f3719caa) and uses .NET 10.0.15. It exposes metadata, thumbnails, layers, diagnostics, conversion and empty-layer removal; error classification and distribution are not yet complete. A reported zero is the value returned by UVTools, not proof that material or time is known.

The selected approach is an in-process .NET host using `hostfxr` and pybind11. The unmodified Native AOT builds tested below could not open archives because required dynamic serialization was unavailable. The wheel bundle supplies `hostfxr`, CoreCLR, UVTools and its managed and native dependencies; users do not need a separate .NET SDK or CLI. Linux bundles preload their `libssl.so.3` before starting .NET and require a compatible `libcrypto.so.3`. A missing or incompatible `libssl` raises `SslRuntimeError`; incompatible libraries already loaded into the process may still affect other native code. Linux also needs compatible system libraries, including glibc, libstdc++ and zlib; macOS uses system libraries and frameworks required by Emgu CV. The integration was exercised with CPython 3.12 on Linux x86_64 and macOS 27 arm64. These tests do not establish a minimum OS version or compatibility with every distribution; release CI and the dependency license review remain outstanding.

If .NET is already running, the bridge rejects incompatible runtime configurations and checks that culture data is available. It raises `IncompatibleRuntimeError` when these checks fail, including globalization-invariant mode. Reusing a runtime with matching settings was tested with .NET 10.0.15; compatibility with other runtime hosts is not established.

Build with a checkout at the pinned revision, a .NET 10 SDK, Python, pybind11, Pydantic, a C++ compiler and platform dependencies for Emgu CV:

```sh
UVTOOLS_SOURCE=/path/to/UVtools DOTNET_ROOT=/path/to/dotnet \
  PYTHON=/path/to/python scripts/uvtools/build_prototype.sh hostfxr
```

The output defaults to `build/uvtools-prototype`; set `UVTOOLS_PROTOTYPE_OUTPUT` to change it. This builds a pybind11 module and a managed bridge. The module loads `hostfxr`, obtains an unmanaged entry point, and calls UVTools inside the Python process.

`scripts/uvtools/build_bundle.sh NEW_OUTPUT_DIRECTORY` builds an experimental relocatable directory containing the bridge, UVTools dependencies and the matching .NET 10 host and runtime. It requires the same `UVTOOLS_SOURCE`, `DOTNET_ROOT` and build prerequisites as above; SDK and runtime versions are pinned in `scripts/uvtools/dotnet-version.txt`. `PYTHON=/path/to/python scripts/uvtools/check_bundle.sh NEW_OUTPUT_DIRECTORY` copies it to a temporary directory and tests SL1 and CTB operations with .NET and library-path environment overrides removed. The tested uncompressed directories occupy approximately 161 MiB on Linux x86_64 and 130 MiB on macOS arm64. They contain the UVTools and .NET license files, but the full third-party license and dependency audit, system compatibility, CI verification and distribution policy remain open. These are experimental bundles, not release artifacts.

The bundle also includes NuGet package license metadata and available license and notice files under `licenses/nuget`. The list comes from the restore graph and includes packages not necessarily distributed on the selected platform. Some packages, including KdTree and Portable.BouncyCastle in the tested graph, supply only a license URL in their package metadata. Emgu CV and ImageSharp provide their own license texts. These records do not constitute a completed license or distribution audit.

For an experimental wheel, set `SLICER_ENGINE_UVTOOLS_BUNDLE` to the absolute bundle path when running `scripts/build_wheel.sh`. The installed `pysl1c3r.engines.uvtools` module exposes typed `metadata`, `thumbnails`, `preview_layers`, `diagnostics`, `convert` and `remove_empty_layers` functions; preview ranges are zero-based and half-open. Diagnostic issue ranges are zero-based and inclusive. A wheel built without the bundle does not include the UVTools binding. The repair result sets `other_changes` to `"unknown"` because it does not report every modification or unresolved issue.

Metadata exposes `stored_seconds` and `stored_milliliters` before UVTools decodes or sanitizes its temporary copy. For SL1 and SL1S they come from `printTime` and `usedMaterial` in `config.ini`; for Chitubox CTB, CBDDLP and Photon files they come from the header and print parameters. For encrypted CTB they come from the decrypted settings block. The build applies a small patch to a temporary copy of the pinned UVTools source to expose this bounded read using its existing decoder; the supplied checkout is not modified. These fields are separate from UVTools' `seconds` and `milliliters`, which may be recalculated or rounded. Missing, ambiguous, invalid or negative values are `None`. A stored zero remains zero and does not establish that the estimate is known. Other formats return `None`; these values are archive metadata, not measurements of a physical print.

For example, a Prusa SL1 export of `cap.stl` recorded 8,966.450004 seconds and 69.540926 ml; UVTools returned those stored values but calculated 11,753.889648 seconds separately. This archive lacks the custom motion keys recognized by UVTools, so its [SL1 reader](https://github.com/sn4k3/UVtools/blob/c2d984c50a80409ec9ca11775e3687e9f3719caa/UVtools.Core/FileFormats/SL1File.cs#L719-L724) uses default lift and retract settings. Those settings, the archive's layers and exposures, and the [300-second allowance](https://github.com/sn4k3/UVtools/blob/c2d984c50a80409ec9ca11775e3687e9f3719caa/UVtools.Core/FileFormats/FileFormat.cs#L759) account for approximately 11,753.8 seconds in this example. Use the stored fields when reading the slicer's recorded estimate; neither calculation measures the physical print. The settings, archive hash and limits of this comparison are recorded in [issue #6](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/6).

CI's manual `native-build-uvtools` and `native-build-uvtools-macos-arm64` jobs build and upload platform-specific artifacts. The regular test jobs download them alongside the slicer backends and include them in the wheel, so the manual jobs must be run after the UVTools native inputs change. A third-party license audit and broader system compatibility checks remain required before release.

For example, using absolute paths:

```python
import uvtools_probe

metadata = uvtools_probe.metadata(
    "/absolute/path/to/Probe.runtimeconfig.json",
    "/absolute/path/to/Probe.dll",
    "/absolute/path/to/dotnet",
    "/absolute/path/to/model.ctb",
)
print(metadata.layers, metadata.seconds, metadata.milliliters)
full = uvtools_probe.metadata(
    "/absolute/path/to/Probe.runtimeconfig.json",
    "/absolute/path/to/Probe.dll",
    "/absolute/path/to/dotnet",
    "/absolute/path/to/model.ctb",
    full=True,
)
print(full.image_volume_ml)
print(full.recalculated_material_ml)
images = uvtools_probe.preview_layers(
    "/absolute/path/to/Probe.runtimeconfig.json",
    "/absolute/path/to/Probe.dll",
    "/absolute/path/to/dotnet",
    "/absolute/path/to/model.ctb",
    0,
    2,
)
thumbnails = uvtools_probe.thumbnails(
    "/absolute/path/to/Probe.runtimeconfig.json",
    "/absolute/path/to/Probe.dll",
    "/absolute/path/to/dotnet",
    "/absolute/path/to/model.ctb",
)
```

Each returned thumbnail has PNG `data`, `width`, `height`, `processing="uvtools"` and `source="unknown"`. UVTools may resize, modify or generate thumbnails during partial decoding, so the prototype cannot claim that a returned image was embedded in the original archive.

`diagnostics(runtime_config, assembly, dotnet_root, source)` runs UVTools' default issue detection on a fully decoded temporary copy. It returns typed issues with a type, inclusive zero-based layer range, pixel bounding rectangle and pixel count. UVTools uses its default thresholds for islands, overhangs, resin traps, suction cups, touching bounds and empty layers. Print height is checked only when UVTools reports a positive machine Z; `print_height_checked` reports whether that condition was met. An empty issue list does not guarantee a printable file. Full decoding and detection can consume substantial memory; the prototype has no resource limits or cancellation support. `scripts/uvtools/check_diagnostics.py` tests a known island, an intentionally empty layer and unchanged input archives.

`remove_empty_layers(runtime_config, assembly, dotnet_root, source, destination)` explicitly invokes UVTools' empty-layer repair and writes a separate archive of the same extension without overwriting existing files. The result reports zero-based indices of removed layers in the decoded source, layer count, print height and estimated seconds before and after. Values may be affected by UVTools sanitization of its temporary source copy; time and height may be unavailable. Removing layers shifts later Z positions and can change print geometry, bottom-layer settings and time. UVTools retains one layer when every layer is empty. Other modifications and unresolved issues are not reported, so callers must inspect the output before printing. The experiment tests an intentionally empty layer in SL1 and a CTB converted from it, selected remaining images and source preservation. It also checks unchanged layer counts and selected images for a separate CTB fixture without empty layers. These samples do not establish support for all CTB variants or other formats.

`convert(runtime_config, assembly, dotnet_root, source, destination)` uses UVTools' conversion API, writes a separate destination without overwriting an existing file and leaves the source unchanged. It chooses the first UVTools format registered for the destination extension; an extension shared by multiple formats does not uniquely identify printer compatibility. The prototype compares decoded grayscale layers from a temporary source copy and the reopened result. `changed_layers` counts layers with different pixels, `changed_pixels` sums changed pixel occurrences across layers, and `max_difference` is the largest absolute difference on the 8-bit grayscale scale (0–255). All three are `None` if the layers cannot be compared. The `losses` field is always `"unknown"`: this comparison does not account for changes to settings, time, materials, thumbnails or unsupported format features. Source and result are fully decoded, so conversion can use substantial memory. Some formats may require adjacent files; this has not been verified.

`scripts/uvtools/check_conversion.py` tests the included SL1 fixture converted to CTB, source preservation, existing destinations, dangling symlinks, concurrent attempts and invalid archives. For this fixture, conversion changed 1,679 pixel occurrences across all 45 layers, with a maximum intensity difference of 1/255. This does not establish print quality, lossless conversion or printer compatibility.

UVTools may sanitize and save an archive while opening it. Each prototype read therefore operates on a temporary copy and deletes that copy afterward. Returned values can reflect UVTools' sanitization rather than the original archive's raw metadata. This requires enough temporary disk space for the archive; the prototype has not been verified for formats requiring adjacent files.

`scripts/uvtools/check_source_preservation.py` creates a modified copy of the included SL1 fixture that triggers UVTools' automatic sanitization, then checks that partial metadata, full metadata and layer previews leave that input byte-for-byte unchanged. Pass the runtime configuration, managed assembly, .NET root and fixture path as for `check_prototype.py`.

For the standalone prototype, place its output directory on `PYTHONPATH` and supply paths to a compatible .NET runtime. The experimental wheel instead bundles the runtime and native libraries. Exception handling, cancellation, supported formats, licensing and release deployment need further work before production use.

`scripts/uvtools/check_prototype.py` exercises partial and full metadata, two PNG layers, an empty range and an out-of-range request against a supplied archive. Pass the runtime configuration, managed assembly, .NET root, archive path and expected layer count; place the built module on `PYTHONPATH`.

The prototype raises `FileNotFoundError` for missing input, `PermissionError` for access denied by the operating system, `UnsupportedArchiveError` for an unknown extension, `UnrecognizedArchiveError` when no UVTools reader recognizes the contents of a file with a known extension, `InvalidArchiveError` for some data rejected by a selected reader, and `IndexError` for a layer beyond the archive. An unrecognized file may be damaged or use a variant UVTools does not support; the exception does not distinguish them. Other UVTools errors raise `RuntimeError` with the managed error message. These exceptions are not yet part of the library's error hierarchy.

Metadata, thumbnail and preview calls release the Python GIL while executing UVTools. The managed bridge serializes these operations because UVTools' shared state has not been established as safe for parallel calls. `check_prototype.py` also runs these reads and a failing request concurrently, then verifies that subsequent reads still work. This does not establish a safe way to cancel an active native call.

The concurrent and error checks pass on Linux x86_64 and macOS arm64 with Python 3.12. On the tested macOS environment, a generic C++ `std::runtime_error` reached Python as an unknown exception; the bridge now sets Python's `RuntimeError` directly so its message is preserved. This check covers missing hostfxr, invalid archives and filesystem errors as well as successful reads.

Passing `aot` instead builds the same bridge with Native AOT. AOT was tested on Linux x86_64 and macOS arm64: both builds produced shared libraries (approximately 16 MiB and 15 MiB), but opening a CTB failed during UVTools format initialization because trimming removed types used by `BinarySerializer`. Setting `UVTOOLS_PRESERVE_DYNAMIC_TYPES=true` roots all of `BinarySerializer` and `UVtools.Core`; this produced a roughly 54 MiB Linux library but still failed when dynamically constructing generic methods. The compiler also emitted AOT and trimming warnings for other formats. These results do not prove that every possible patched AOT implementation is impossible; they rule out the unmodified builds tested here. [Microsoft documents the Native AOT restrictions on dynamic code and reflection.](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/)

`scripts/uvtools/build_aot_probe.sh OUTPUT_DIRECTORY` additionally builds a small pybind11 client for the AOT C ABI. On Linux x86_64 and macOS 27 arm64, this client failed to open the included 45-layer SL1 with a type-initializer error. Three separate Python processes with warm files took 0.03–0.07 seconds and 27,868–28,408 KiB peak RSS on Linux, and 0.02–0.49 seconds and 28,819,456–28,966,912 bytes peak RSS on macOS. These timings measure failed reads, not successful archive access. Experimental compressed tarballs containing the AOT library, pybind11 module, Emgu CV and compression libraries measured 33,992,266 bytes on Linux and 17,013,973 bytes on macOS; they are not distributable wheels and do not establish a complete runtime or license bundle.

The hostfxr bridge opened a Dragonfruit-generated Sappho CTB containing 463 layers on both Ubuntu 24.04 x86_64 and macOS arm64, returning 463 layers and 9321.35 seconds. Both returned zero material in partial mode; full decoding yields the different values described below. Single process measurements on warm machines were 0.37 s and 119604 KiB peak RSS on Linux, and 0.14 s and 104497152 bytes peak RSS on macOS. These are exploratory measurements, not cross-platform benchmarks. The unoptimized Linux build output occupied 138 MiB plus a 79 MiB shared .NET runtime; the macOS output occupied 112 MiB plus an 83 MiB runtime. These directories include build artifacts and native libraries for other platforms and are not release package sizes.

`preview_layers` takes a zero-based half-open range and returns PNG bytes. For CTB, CBDDLP and Photon files handled by UVTools' `ChituboxFile`, it reads the encoded data for selected layers and invokes UVTools' layer decoder. For SL1 and SL1S, it reads selected PNG entries using UVTools' filename convention and decodes them to grayscale as UVTools does. Other formats still require full archive decoding for nonempty ranges. Empty ranges use metadata-only decoding while checking that the requested position is valid. The bridge copies the original archive before reading and has no production resource limits. This experimental numbering differs from Dragonfruit's existing one-based preview API.

`scripts/uvtools/check_ctb_ranges.py` checks the included 80-layer synthetic cube CTB (SHA-256 `3f757e31e022a01a6f1cd9b802bcf7b856c2b50616139c9c186e750bbb1f08f8`). Its selected PNGs are compared with output from UVTools 7.1.2 full decoding. The check also verifies empty and invalid ranges, source preservation and rejection of out-of-bounds layer data without reading an unrequested damaged layer. The fixture does not establish compatibility for every CTB version, encryption or antialiasing mode.

`scripts/uvtools/check_sl1_ranges.py` compares first, middle and last layers of the included Prusa SL1 fixture with UVTools 7.1.2 full-decoding output. It also checks source preservation, invalid ranges and a damaged PNG without decoding unrequested images. SL1 metadata loading still checks that all expected layer entries exist.

One Linux x86_64 cold-process comparison used a synthetic 80-layer 1024×1024 CTB and requested one middle layer. Full decoding took 0.282 s with 104,956 KiB peak RSS; selected-layer decoding took 0.249 s with 87,844 KiB peak RSS. These single runs include runtime initialization and are not a general performance guarantee.

For the Sappho CTB, partial decoding returned 0 ml, while full decoding returned approximately 0.452 ml. Full decoding also reported approximately 0.451442 ml from UVTools' `Volume` calculation; this uses raster pixels and the archive's display dimensions and layer heights. The two outputs use different UVTools calculations and rounding. `image_volume_ml` is unavailable when full decoding is not requested or required display dimensions, resolution or layer height are missing. Neither value independently verifies the actual printed material.

`recalculated_material_ml` asks UVTools to sum its per-layer material values again after full decoding; it is unavailable under the same conditions as `image_volume_ml`. The original `milliliters` value remains separate. UVTools rounds per-layer material and its global sum, whereas `image_volume_ml` uses its geometric volume calculation, so these values can differ.

The first UVTools PNG and Dragonfruit's first preview both had 128×128 pixels and 1,478 nonzero pixels in the same positions. Their nonzero grayscale values differed: UVTools returned 255 and Dragonfruit returned 254. The source of this difference has not been resolved; the images are not byte-for-byte or intensity-identical.

On the warm macOS arm64 test process, partial metadata took 0.1341 s including runtime initialization, full metadata 0.0455 s, and a subsequent two-layer preview 0.0381 s. Peak process RSS after the preview was 116506624 bytes. These single-run numbers use the small 128×128 Sappho archive and do not predict large-printer workloads.

An additional Linux x86_64 check used [a Prusa SL1 fixture](../src/tests/test_data/models/sla/prusa-native-estimate.sl1) (SHA-256 `bc70f0bd68529c678c375bf7c38bda9e508e756f2487dd4e22281bd51108808c`). The archive contains 45 layer PNGs; full UVTools decoding returned 45 layers and produced previews for layers 0 and 1. Its `config.ini` records `printTime = 750.000001` and `usedMaterial = 0.194062`. UVTools returned 1124 seconds, approximately 0.171 ml for `MaterialMilliliters`, and approximately 0.223086 ml for the pixel-derived volume. These are distinct values; this test does not establish why they differ or which better predicts a physical print. A production API must identify their source and calculation rather than silently treating them as interchangeable.

In ten consecutive full reads of that SL1 on Linux, UVTools' initial `MaterialMilliliters` ranged from approximately 0.171 to 0.222 ml; `recalculated_material_ml` remained approximately 0.223 ml and `image_volume_ml` approximately 0.223086 ml in every read. UVTools decodes layers in parallel and each layer can update the shared material total, which is consistent with a race; this observation does not establish the cause for every format. The regression also checks repeated recalculation on an SL1 that triggers sanitization. These results do not establish physical accuracy or reliability for other archives.

A separate 80-layer CTB (SHA-256 `3f757e31e022a01a6f1cd9b802bcf7b856c2b50616139c9c186e750bbb1f08f8`) returned approximately 21.156 ml initially, 21.424 ml after recalculation and 21.426565 ml from pixel-derived volume in each of five Linux reads. The sample was local to the experiment and is not included as a fixture.

The same SL1 also failed during UVTools initialization through a NuGet `UVtools.Core` 7.1.2 Native AOT build on Linux. Rooting `BinarySerializer` and `UVtools.Core` preserved more reflection metadata but did not make dynamically constructed generic methods AOT-compatible. This is consistent with the earlier CTB experiment and does not exclude a future patched implementation.
