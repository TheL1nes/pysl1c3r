import asyncio
import os
import sys

import pytest

from slicer_engine.utils.processes import monitor_process


@pytest.mark.asyncio
async def test_monitor_process_drains_stderr_while_stdout_is_open() -> None:
    lines: list[str] = []
    errors: list[str | None] = []

    async def read_line(line: str) -> None:
        lines.append(line)

    async def finish(status: int, stderr: str | None) -> None:
        assert status == 0
        errors.append(stderr)

    status = await asyncio.wait_for(
        monitor_process(
            sys.executable,
            "-c",
            "import os; os.write(2, b'x' * 1048576); print('finished')",
            handle_readline=read_line,
            handle_finish_process=finish,
        ),
        timeout=5,
    )

    assert status == 0
    assert lines == ["finished"]
    assert errors == ["x" * 1048576]


@pytest.mark.asyncio
async def test_monitor_process_stops_child_when_cancelled() -> None:
    started = asyncio.Event()
    child_pid = 0

    async def read_line(line: str) -> None:
        nonlocal child_pid
        child_pid = int(line)
        started.set()

    task = asyncio.create_task(
        monitor_process(
            sys.executable,
            "-c",
            "import os, time; print(os.getpid(), flush=True); time.sleep(60)",
            handle_readline=read_line,
        )
    )
    try:
        await asyncio.wait_for(started.wait(), timeout=5)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, timeout=10)
        with pytest.raises(ProcessLookupError):
            os.kill(child_pid, 0)
    finally:
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
