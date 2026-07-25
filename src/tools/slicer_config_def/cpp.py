"""Read OrcaSlicer C++ sources at a pinned revision and strip them to code.

Just enough lexing to read ``PrintConfig.cpp`` reliably -- not a C++ parser.
"""

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

__all__ = [
    "SourceTree",
    "join_string_literals",
    "strip_comments",
    "strip_disabled_regions",
]


@dataclass(frozen=True)
class SourceTree:
    """Reads files out of a slicer checkout at a fixed revision.

    Files are read with ``git show <rev>:<path>`` so the working tree of the
    upstream checkout is never touched and no build is needed.
    """

    repo: Path
    rev: str
    #: CMake variable in ``version.inc`` holding the release number. Orca
    #: renamed it when it forked; PrusaSlicer still uses ``SLIC3R_VERSION``.
    version_variable: str = "SLIC3R_VERSION"

    def read(self, path: str) -> str:
        result = subprocess.run(
            ["git", "show", f"{self.rev}:{path}"],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise FileNotFoundError(
                f"cannot read {path!r} at {self.rev!r} in {self.repo}: "
                f"{result.stderr.strip()}"
            )
        return result.stdout

    @property
    def version(self) -> str:
        """The ``SoftFever_VERSION`` declared by ``version.inc``."""
        marker = f'set({self.version_variable} "'
        for line in self.read("version.inc").splitlines():
            if line.strip().startswith(marker):
                return line.split('"')[1]
        raise ValueError(
            f"no {self.version_variable} in version.inc at {self.rev}"
        )

    @property
    def commit(self) -> str:
        result = subprocess.run(
            ["git", "rev-parse", self.rev],
            cwd=self.repo,
            capture_output=True,
            text=True,
            check=True,
        )
        return result.stdout.strip()


_STRING_LITERAL = re.compile(
    r"""(?:u8|U|L|u)?"((?:[^"\\]|\\.)*)"|(?:u8|U|L|u)?R"\(([\s\S]*?)\)\"""",
)

_ESCAPES = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    '"': '"',
    "'": "'",
    "\\": "\\",
    "0": "\0",
}


def strip_comments(text: str) -> str:
    """Remove ``//`` and ``/* */`` comments, preserving string literals.

    Newlines are kept so line numbers stay usable for diagnostics.
    """
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"' or ch == "'":
            quote = ch
            out.append(ch)
            i += 1
            while i < n:
                out.append(text[i])
                if text[i] == "\\":
                    if i + 1 < n:
                        out.append(text[i + 1])
                        i += 2
                        continue
                elif text[i] == quote:
                    i += 1
                    break
                i += 1
            continue
        if ch == "/" and i + 1 < n:
            nxt = text[i + 1]
            if nxt == "/":
                end = text.find("\n", i)
                i = n if end == -1 else end
                continue
            if nxt == "*":
                end = text.find("*/", i + 2)
                block = text[i : n if end == -1 else end + 2]
                out.append("\n" * block.count("\n"))
                i = n if end == -1 else end + 2
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def strip_disabled_regions(text: str) -> str:
    """Blank out ``#if 0`` ... (``#else`` | ``#endif``) regions.

    Nested ``#if``/``#ifdef`` inside a disabled region are tracked so the
    matching ``#endif`` is found correctly.
    """
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    depth = 0
    disabled_at: int | None = None
    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith("#if"):
            depth += 1
            if disabled_at is None and re.match(r"#if\s+0\b", stripped):
                disabled_at = depth
        keep = disabled_at is None
        if stripped.startswith("#else") and disabled_at == depth:
            disabled_at = None
            keep = False
        elif stripped.startswith("#endif"):
            if disabled_at == depth:
                disabled_at = None
                keep = False
            depth = max(0, depth - 1)
        out.append(line if keep else "\n" * line.count("\n"))
    return "".join(out)


def _unescape(raw: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch == "\\" and i + 1 < len(raw):
            nxt = raw[i + 1]
            if nxt == "u" and i + 5 < len(raw) + 1:
                try:
                    out.append(chr(int(raw[i + 2 : i + 6], 16)))
                    i += 6
                    continue
                except ValueError:
                    pass
            out.append(_ESCAPES.get(nxt, nxt))
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def join_string_literals(expr: str) -> str | None:
    """Concatenate every string literal in ``expr``, C-style.

    Handles ``L("a" "b")``, ``u8"\\u2103"`` and plain ``"mm"``. Returns
    ``None`` when the expression contains no literal at all.
    """
    parts = [
        _unescape(m.group(1) if m.group(1) is not None else m.group(2))
        for m in _STRING_LITERAL.finditer(expr)
    ]
    if not parts:
        return None
    return "".join(parts)
