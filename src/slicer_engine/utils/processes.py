import asyncio
import os
import signal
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
        start_new_session=True,
    )

    # The slicer can write more than a pipe's capacity to stderr while it is
    # still running. Drain it alongside stdout so neither pipe blocks it.
    stderr_read = (
        asyncio.create_task(process.stderr.read()) if process.stderr else None
    )
    try:
        await handle_init_process()
        if process.stdout:
            async for line_bytes in process.stdout:
                await handle_readline(line_bytes.decode().strip())

        process_status = await process.wait()
        stderr = (await stderr_read).decode().strip() if stderr_read else None
        await handle_finish_process(
            process_status,
            stderr,
        )
        return process_status
    except BaseException:
        # A timed-out calculation must not leave the native slicer running and
        # consuming the worker's CPU/RAM after its temporary files are removed.
        if process.returncode is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                await asyncio.wait_for(process.wait(), timeout=5)
            except TimeoutError:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                await process.wait()
        if stderr_read:
            await asyncio.gather(stderr_read, return_exceptions=True)
        raise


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
