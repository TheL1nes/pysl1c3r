from pathlib import Path

import aiofiles

__all__ = ["reverse_readline"]


async def reverse_readline(filename: Path | str, chunk_size=4096):
    """Generate the lines of a file in reverse order without loading it all."""
    async with aiofiles.open(filename, "rb") as f:
        await f.seek(0, 2)  # Move to end of file
        file_size = await f.tell()
        buffer = b""
        offset = 0

        while offset < file_size:
            read_size = min(chunk_size, file_size - offset)
            offset += read_size
            await f.seek(file_size - offset)
            chunk = await f.read(read_size)

            # Split by newline
            parts = chunk.split(b"\n")
            # The first part belongs to the previous buffer
            parts[-1] += buffer
            buffer = parts[0]

            # Emit lines from the end (reverse order)
            for line in reversed(parts[1:]):
                yield line.decode("utf-8")

        # Emit the last line
        if buffer:
            yield buffer.decode("utf-8")
