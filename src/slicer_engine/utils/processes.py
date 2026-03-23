import asyncio
import os
from collections.abc import Awaitable, Callable
from os import PathLike
from pathlib import Path

from slicer_engine.core.schema.mixin import BaseSlicerSchema

__all__ = ["generate_cli_args_for_slicer", "monitor_process", "run_exec"]

type AfterReadLineFuncType = Callable[[str], Awaitable[None]]
type AfterStartFuncType = Callable[[], Awaitable[None]]
type AfterFinishFuncType = Callable[[int, str | None], Awaitable[None]]
type StrOrBytesPath = str | bytes | PathLike[str] | PathLike[bytes]


async def __after_readline_func(s: str):
    pass


async def __after_start_func():
    pass


async def __after_finish_func(status_code: int, stderr: str | None = None):
    pass


async def run_exec(
    path: StrOrBytesPath,
    *args: StrOrBytesPath,
    cwd: StrOrBytesPath | None = None,
):
    process = await asyncio.create_subprocess_exec(
        os.path.abspath(path),
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=cwd,
    )

    stdout, stderr = await process.communicate()
    return process.returncode, stdout.decode(), stderr.decode()


async def monitor_process(
    path: StrOrBytesPath,
    *args: StrOrBytesPath,
    handle_init_process: AfterStartFuncType = __after_start_func,
    handle_finish_process: AfterFinishFuncType = __after_finish_func,
    handle_readline: AfterReadLineFuncType = __after_readline_func,
    cwd: StrOrBytesPath | None = None,
):
    process = await asyncio.create_subprocess_exec(
        os.path.abspath(path),
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        cwd=cwd,
    )

    if process.stdout:
        # Read output line-by-line asynchronously
        await handle_init_process()
        async for line_bytes in process.stdout.__aiter__():
            line = (line_bytes).decode().strip()
            await handle_readline(line)

        process_status = await process.wait()

        await handle_finish_process(
            process_status,
            (await process.stderr.read()).decode().strip()
            if process.stderr
            else None,
        )

        return process_status


def generate_cli_args_for_slicer(*args: BaseSlicerSchema | Path):
    options = list(x for x in args if isinstance(x, BaseSlicerSchema))
    files = list(x for x in args if isinstance(x, Path))
    exists_files = list(
        os.path.abspath(x.as_posix()) for x in files if x.is_file()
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
