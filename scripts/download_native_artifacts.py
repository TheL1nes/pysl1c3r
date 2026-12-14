import argparse
import http.client
import tarfile
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import BinaryIO

from scripts.native_artifacts import BACKENDS, artifact_request, download_native

__all__ = ["download", "download_range", "main"]


def download_range(
    request: urllib.request.Request,
    output: BinaryIO,
    offset: int,
    length: int,
    etag: str,
) -> int:
    part = urllib.request.Request(
        request.full_url,
        headers={
            **dict(request.header_items()),
            "Range": f"bytes={offset}-",
            "If-Match": etag,
        },
    )
    try:
        response = urllib.request.urlopen(part, timeout=120)
    except urllib.error.HTTPError:
        raise
    except OSError:
        return offset
    with response:
        expected = f"bytes {offset}-{length - 1}/{length}"
        if (
            response.status != 206
            or response.headers.get("Content-Range") != expected
            or response.headers.get("ETag") != etag
        ):
            raise ValueError("Invalid native artifact range response")
        while True:
            try:
                chunk = response.read(1024 * 1024)
            except http.client.IncompleteRead as error:
                chunk = error.partial
            except OSError:
                break
            if not chunk:
                break
            if len(chunk) > length - offset:
                raise ValueError("Native artifact exceeds declared length")
            output.write(chunk)
            offset += len(chunk)
    return offset


def download(request: urllib.request.Request, destination: Path) -> None:
    head = urllib.request.Request(
        request.full_url, headers=dict(request.header_items()), method="HEAD"
    )
    with urllib.request.urlopen(head, timeout=120) as response:
        length = int(response.headers["Content-Length"])
        etag = response.headers.get("ETag")
    if not etag or etag.startswith("W/"):
        raise ValueError("Native artifact requires a strong ETag for resuming")

    offset = 0
    failures = 0
    with destination.open("wb") as output:
        while offset < length:
            updated = download_range(request, output, offset, length, etag)
            failures = failures + 1 if updated == offset else 0
            if failures >= 12:
                raise OSError("Native artifact download repeatedly interrupted")
            offset = updated


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--target", choices=("host", "windows"), default="host")
    args = parser.parse_args()
    output = args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as directory:
        temp = Path(directory)
        result = temp / "extracted"
        result.mkdir()
        for backend in BACKENDS:
            archive = temp / "native.tar.gz"
            try:
                download(artifact_request(backend, target=args.target), archive)
                download_native(
                    urllib.request.Request(archive.as_uri()),
                    result,
                    backend,
                    args.target,
                )
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    raise SystemExit(
                        f"Native artifact for {backend} is missing"
                    ) from error
                raise
            except tarfile.TarError as error:
                raise ValueError(
                    f"Invalid native artifact for {backend}"
                ) from error
        result.replace(output)


if __name__ == "__main__":
    main()
