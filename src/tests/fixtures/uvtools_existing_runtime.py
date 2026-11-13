import ctypes
import json
import os
import sys
from pathlib import Path

from pysl1c3r.engines.uvtools import IncompatibleRuntimeError, metadata

__all__: list[str] = []

LOAD_ASSEMBLY_AND_GET_FUNCTION_POINTER = 5


mode, runtime_dir, fixture, temporary = sys.argv[1:]
runtime = Path(runtime_dir)
config = runtime / "Probe.runtimeconfig.json"
dotnet = runtime / "dotnet"

if mode != "environment":
    if sys.platform == "linux":
        icu = [
            ctypes.CDLL(str(runtime / f"libicu{name}.so.72.1.0.3"))
            for name in ("data", "uc", "i18n")
        ]
        host = next((dotnet / "host/fxr").glob("*/libhostfxr.so"))
    else:
        host = next((dotnet / "host/fxr").glob("*/libhostfxr.dylib"))
    if mode not in (
        "same",
        "env_removed",
        "env_removed_permissive",
        "env_added",
    ):
        document = json.loads(config.read_text())
        properties = document["runtimeOptions"]["configProperties"]
        if mode == "invariant":
            properties["System.Globalization.Invariant"] = True
        else:
            properties[
                "System.Reflection.Metadata.MetadataUpdater.IsSupported"
            ] = True
        initial = Path(temporary) / "existing.runtimeconfig.json"
        initial.write_text(json.dumps(document))
    else:
        initial = config

    library = ctypes.CDLL(str(host))
    initialize = library.hostfxr_initialize_for_runtime_config
    initialize.argtypes = [
        ctypes.c_char_p,
        ctypes.c_void_p,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    initialize.restype = ctypes.c_int32
    get_delegate = library.hostfxr_get_runtime_delegate
    get_delegate.argtypes = [
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    get_delegate.restype = ctypes.c_int32
    close = library.hostfxr_close
    close.argtypes = [ctypes.c_void_p]
    close.restype = ctypes.c_int32
    context = ctypes.c_void_p()
    status = initialize(str(initial).encode(), None, ctypes.byref(context))
    if status != 0 or not context:
        raise RuntimeError(f"Failed to initialize external hostfxr: {status}")
    delegate = ctypes.c_void_p()
    status = get_delegate(
        context, LOAD_ASSEMBLY_AND_GET_FUNCTION_POINTER, ctypes.byref(delegate)
    )
    if status != 0 or not delegate:
        raise RuntimeError(f"Failed to load external runtime: {status}")
    close(context)

if mode in ("env_removed", "env_removed_permissive"):
    os.environ.pop("DOTNET_SYSTEM_GLOBALIZATION_INVARIANT", None)
elif mode == "env_added":
    os.environ["DOTNET_SYSTEM_GLOBALIZATION_INVARIANT"] = "1"

if mode in ("same", "env_added"):
    sys.stdout.write(f"{metadata(Path(fixture)).layers}\n")
else:
    try:
        metadata(Path(fixture))
    except IncompatibleRuntimeError as error:
        sys.stdout.write(f"{error}\n")
    else:
        raise AssertionError("An incompatible runtime was accepted")
