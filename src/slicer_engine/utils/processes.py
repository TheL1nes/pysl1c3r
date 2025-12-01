import asyncio
from collections.abc import Awaitable, Callable
from os import PathLike

__all__ = ["monitor_process", "run_exec"]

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


async def run_exec(path: StrOrBytesPath, *args: StrOrBytesPath):
    process = await asyncio.create_subprocess_exec(
        path,
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    stdout, stderr = await process.communicate()
    return process.returncode, stdout.decode(), stderr.decode()


async def monitor_process(
    path: StrOrBytesPath,
    *args: StrOrBytesPath,
    handle_init_process: AfterStartFuncType = __after_start_func,
    handle_finish_process: AfterFinishFuncType = __after_finish_func,
    handle_readline: AfterReadLineFuncType = __after_readline_func,
):
    process = await asyncio.create_subprocess_exec(
        path,
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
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
