import asyncio
import os
import subprocess
from collections.abc import Awaitable, Callable, Mapping
from os import PathLike
from pathlib import Path

from slicer_engine.core import OSFamilyEnum, UnsupportedPlatformError
from slicer_engine.core.schema.mixin import BaseSlicerSchema

__all__ = [
    "generate_cli_args_for_slicer",
    "is_appimage",
    "monitor_process",
    "run_exec",
]

type AfterReadLineFuncType = Callable[[str], Awaitable[None]]
type AfterStartFuncType = Callable[[], Awaitable[None]]
type AfterFinishFuncType = Callable[[int, str | None], Awaitable[None]]
type StrOrBytesPath = str | bytes | PathLike[str] | PathLike[bytes]

_FORCED_CHILD_ENV = {"LC_ALL": "C", "LANG": "C"}

_APPIMAGE_SUFFIX = ".AppImage"
_ELF_MAGIC = b"\x7fELF"
_APPIMAGE_MAGICS = (b"AI\x01", b"AI\x02")


async def __after_readline_func(s: str):
    pass


async def __after_start_func():
    pass


async def __after_finish_func(status_code: int, stderr: str | None = None):
    pass


def _decode(raw: bytes) -> str:
    return raw.decode("utf-8", errors="replace")


def _fuse_available() -> bool:
    return Path("/dev/fuse").exists()


def is_appimage(path: StrOrBytesPath) -> bool:
    raw = os.fspath(path)
    name = (
        raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else raw
    )
    if name.endswith(_APPIMAGE_SUFFIX):
        return True
    if not os.path.isfile(name):
        return False
    with open(name, "rb") as handle:
        head = handle.read(len(_ELF_MAGIC) + 7)
    return head[:4] == _ELF_MAGIC and head[8:11] in _APPIMAGE_MAGICS


def _child_env(path: StrOrBytesPath) -> Mapping[str, str]:
    env = {**os.environ, **_FORCED_CHILD_ENV}
    if not _fuse_available() and is_appimage(path):
        env.setdefault("APPIMAGE_EXTRACT_AND_RUN", "1")
    return env


def _creation_flags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0


async def _spawn(
    path: StrOrBytesPath,
    *args: StrOrBytesPath,
    cwd: StrOrBytesPath | None = None,
) -> asyncio.subprocess.Process:
    try:
        return await asyncio.create_subprocess_exec(
            os.path.abspath(path),
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd,
            env=_child_env(path),
            creationflags=_creation_flags(),
        )
    except NotImplementedError as exc:
        raise UnsupportedPlatformError(
            os_family=OSFamilyEnum.WINDOWS,
            reason=(
                "This event loop cannot start subprocesses with pipes. On "
                "Windows slicer-engine needs the default Proactor loop; "
                "remove any asyncio.set_event_loop_policy("
                "WindowsSelectorEventLoopPolicy()) call."
            ),
        ) from exc


async def run_exec(
    path: StrOrBytesPath,
    *args: StrOrBytesPath,
    cwd: StrOrBytesPath | None = None,
):
    process = await _spawn(path, *args, cwd=cwd)
    stdout, stderr = await process.communicate()
    return process.returncode, _decode(stdout), _decode(stderr)


async def monitor_process(
    path: StrOrBytesPath,
    *args: StrOrBytesPath,
    handle_init_process: AfterStartFuncType = __after_start_func,
    handle_finish_process: AfterFinishFuncType = __after_finish_func,
    handle_readline: AfterReadLineFuncType = __after_readline_func,
    cwd: StrOrBytesPath | None = None,
):
    process = await _spawn(path, *args, cwd=cwd)

    if process.stdout:
        # Read output line-by-line asynchronously
        await handle_init_process()
        async for line_bytes in process.stdout.__aiter__():
            line = _decode(line_bytes).strip()
            await handle_readline(line)

        process_status = await process.wait()

        await handle_finish_process(
            process_status,
            _decode(await process.stderr.read()).strip()
            if process.stderr
            else None,
        )

        return process_status


def generate_cli_args_for_slicer(*args: BaseSlicerSchema | Path):
    options = list(x for x in args if isinstance(x, BaseSlicerSchema))
    files = list(x for x in args if isinstance(x, Path))
    exists_files = list(
        os.path.abspath(os.fspath(x)) for x in files if x.is_file()
    )
    if len(exists_files) != len(files):
        raise Exception(
            f"Not exists some files: {[x for x in files if not x.is_file()]}"
        )

    sorted_options = sorted(
        options, key=lambda x: x.params_priority_, reverse=False
    )
    list_of_args: list[str] = []

    for option in sorted_options:
        list_of_args.extend(option.convert_to_cli_args())

    return list_of_args + exists_files
