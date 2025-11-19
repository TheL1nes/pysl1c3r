import asyncio
from collections.abc import Awaitable, Callable

__all__ = ["monitor_process", "run_exec"]

AfterReadLineFuncType = Callable[[str], Awaitable[None]]


async def __after_readline_fund(s: str):
    pass


async def run_exec(path: str, *args: str):
    process = await asyncio.create_subprocess_exec(
        path,
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    stdout, stderr = await process.communicate()
    return process.returncode, stdout.decode(), stderr.decode()


async def monitor_process(
    path: str,
    *args: str,
    handle_after_readline: AfterReadLineFuncType = __after_readline_fund,
):
    process = await asyncio.create_subprocess_exec(
        path,
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    if process.stdout:
        # Read output line-by-line asynchronously
        while True:
            line = (await process.stdout.readline()).decode()
            if not line:
                break
            await handle_after_readline(line)

        process_status = await process.wait()
        return process_status
