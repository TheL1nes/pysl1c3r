# UVTools in-process prototype

This is an experiment, not part of the installed package or its public API. It pins UVtools 7.1.2 source revision [`c2d984c50a80409ec9ca11775e3687e9f3719caa`](https://github.com/sn4k3/UVtools/tree/c2d984c50a80409ec9ca11775e3687e9f3719caa) and uses .NET 10.0.15. It only reads raw archive metadata in partial decode mode; it does not implement layer access, diagnostics, conversion, repair or error reporting suitable for the library. A reported zero is the value returned by UVTools, not proof that material or time is known.

Build with a checkout at the pinned revision, a .NET 10 SDK, Python, pybind11, a C++ compiler and platform dependencies for Emgu CV:

```sh
UVTOOLS_SOURCE=/path/to/UVtools DOTNET_ROOT=/path/to/dotnet \
  PYTHON=/path/to/python scripts/uvtools/build_prototype.sh hostfxr
```

The output defaults to `build/uvtools-prototype`; set `UVTOOLS_PROTOTYPE_OUTPUT` to change it. This builds a pybind11 module and a managed bridge. The module loads `hostfxr`, obtains an unmanaged entry point, and calls UVTools inside the Python process. For example, using absolute paths:

```python
import uvtools_probe

metadata = uvtools_probe.metadata(
    "/absolute/path/to/Probe.runtimeconfig.json",
    "/absolute/path/to/Probe.dll",
    "/absolute/path/to/dotnet",
    "/absolute/path/to/model.ctb",
)
print(metadata.layers, metadata.seconds, metadata.milliliters)
```

Place the output directory on `PYTHONPATH`. On Linux the OpenCV runtime and its system libraries must also be available to the dynamic loader. The tested UVtools build includes Emgu CV, image codecs, compression and many other dependencies. The prototype relies on a compatible .NET runtime and has not been integrated into wheel builds. Its exception handling, concurrency, runtime lifetime, supported formats, licensing and deployment need further work before production use.

Passing `aot` instead builds the same bridge with Native AOT. AOT was tested on Linux x86_64 and macOS arm64: both builds produced shared libraries (approximately 16 MiB and 15 MiB), but opening a CTB failed during UVTools format initialization because trimming removed types used by `BinarySerializer`. Setting `UVTOOLS_PRESERVE_DYNAMIC_TYPES=true` roots all of `BinarySerializer` and `UVtools.Core`; this produced a roughly 54 MiB Linux library but still failed when dynamically constructing generic methods. The compiler also emitted AOT and trimming warnings for other formats. These results do not prove that every possible patched AOT implementation is impossible; they rule out the unmodified builds tested here. [Microsoft documents the Native AOT restrictions on dynamic code and reflection.](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/)

The hostfxr bridge opened a Dragonfruit-generated Sappho CTB containing 463 layers on both Ubuntu 24.04 x86_64 and macOS arm64, returning 463 layers and 9321.35 seconds. Both returned zero material; the prototype does not establish whether that is a saved zero or unavailable data. Single process measurements on warm machines were 0.37 s and 119604 KiB peak RSS on Linux, and 0.14 s and 104497152 bytes peak RSS on macOS. These are exploratory measurements, not cross-platform benchmarks. The unoptimized Linux build output occupied 138 MiB plus a 79 MiB shared .NET runtime; the macOS output occupied 112 MiB plus an 83 MiB runtime. These directories include build artifacts and native libraries for other platforms and are not release package sizes.
