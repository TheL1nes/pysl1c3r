import argparse
import hashlib
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Literal
from urllib.request import urlopen

__all__ = ["plan_update", "update_hashes"]

ROOT = Path(__file__).resolve().parents[1]
type Backend = Literal["prusa", "orca"]
DOWNLOAD = re.compile(r"file\(DOWNLOAD\s+(.*?)\s*\)", re.DOTALL)
URL = re.compile(
    r'"(https://(?:codeload\.github\.com|raw\.githubusercontent\.com)/[^"\s]+)"'
)
HASH = re.compile(r"(?<=EXPECTED_HASH SHA256=)[0-9a-f]{64}(?=\s)")


def update_hashes(cmake: Path, backend: Backend, revision: str) -> int:
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("The upstream revision must be a full Git commit hash")
    source = cmake.read_text()
    marker = f"${{{backend}_revision}}"
    found = 0

    def replace(match: re.Match[str]) -> str:
        nonlocal found
        block = match.group()
        if marker not in block:
            return block
        urls = URL.findall(block)
        hashes = HASH.findall(block)
        if len(urls) != 1 or len(hashes) != 1:
            raise ValueError(f"Invalid {backend} download in {cmake}")
        with urlopen(
            urls[0].replace(marker, revision), timeout=120
        ) as response:
            digest = hashlib.sha256()
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
        found += 1
        return HASH.sub(digest.hexdigest(), block, count=1)

    updated = DOWNLOAD.sub(replace, source)
    if not found:
        raise ValueError(f"No {backend} downloads found in {cmake}")
    if updated != source:
        cmake.write_text(updated)
    return found


def plan_update(
    root: Path, backend: Backend, current_revision: str, new_revision: str
) -> dict[str, str]:
    """Prepare one commit's revision and checksum changes without writing them."""
    revision_path = f"src/native/core/{backend}-revision.txt"
    if (root / revision_path).read_text().strip() != current_revision:
        raise ValueError("Pinned revision changed while preparing the update")
    if current_revision == new_revision:
        raise ValueError("The upstream revision is already pinned")
    original = (root / "CMakeLists.txt").read_bytes()
    with TemporaryDirectory(prefix="pysl1c3r-backend-") as temporary:
        cmake = Path(temporary) / "CMakeLists.txt"
        cmake.write_bytes(original)
        update_hashes(cmake, backend, new_revision)
        if (root / revision_path).read_text().strip() != current_revision or (
            root / "CMakeLists.txt"
        ).read_bytes() != original:
            raise ValueError("Source files changed while preparing the update")
        return {
            "CMakeLists.txt": cmake.read_text(),
            revision_path: f"{new_revision}\n",
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Update source archive checksums for a pinned slicer revision."
    )
    parser.add_argument("backend", choices=("prusa", "orca"))
    args = parser.parse_args()
    revision = (
        (ROOT / "src/native/core" / f"{args.backend}-revision.txt")
        .read_text()
        .strip()
    )
    sys.stdout.write(
        f"Updated {update_hashes(ROOT / 'CMakeLists.txt', args.backend, revision)} checksums\n"
    )
