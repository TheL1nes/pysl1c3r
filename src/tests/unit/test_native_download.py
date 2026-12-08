import http.client
import urllib.request
import urllib.response
from email.message import Message
from io import BytesIO
from pathlib import Path
from typing import Literal

import pytest

from scripts.download_native_artifacts import download

__all__: list[str] = []


class InterruptedResponse(BytesIO):
    def read(self, size: int | None = -1) -> bytes:
        data = super().read(size)
        if data:
            raise http.client.IncompleteRead(data, 1)
        return data


@pytest.mark.parametrize("interruption", ["empty", "partial", "exception"])
def test_download_resumes_interrupted_response(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, interruption: str
) -> None:
    # given
    content = b"native artifact content"
    requests: list[str] = []

    def respond(request: urllib.request.Request, timeout: int):
        headers = Message()
        headers["ETag"] = '"v1"'
        if request.get_method() == "HEAD":
            headers["Content-Length"] = str(len(content))
            return urllib.response.addinfourl(
                BytesIO(), headers, request.full_url, 200
            )
        byte_range = request.get_header("Range")
        assert byte_range is not None
        assert request.get_header("If-match") == '"v1"'
        requests.append(byte_range)
        offset = int(byte_range.removeprefix("bytes=").removesuffix("-"))
        headers["Content-Range"] = (
            f"bytes {offset}-{len(content) - 1}/{len(content)}"
        )
        data = content[offset:]
        if len(requests) == 1:
            data = b"" if interruption == "empty" else data[:7]
            if interruption == "exception":
                return urllib.response.addinfourl(
                    InterruptedResponse(data), headers, request.full_url, 206
                )
        return urllib.response.addinfourl(
            BytesIO(data), headers, request.full_url, 206
        )

    monkeypatch.setattr(urllib.request, "urlopen", respond)
    output = tmp_path / "native.tar.gz"

    # when
    download(
        urllib.request.Request("https://registry.test/native.tar.gz"), output
    )

    # then
    assert output.read_bytes() == content
    assert requests == [
        "bytes=0-",
        "bytes=0-" if interruption == "empty" else "bytes=7-",
    ]


@pytest.mark.parametrize("problem", ["etag", "range"])
def test_download_rejects_changed_artifact(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    problem: Literal["etag", "range"],
) -> None:
    # given
    def respond(request: urllib.request.Request, timeout: int):
        headers = Message()
        headers["ETag"] = (
            '"v2"'
            if request.get_method() != "HEAD" and problem == "etag"
            else '"v1"'
        )
        headers["Content-Length"] = "4"
        headers["Content-Range"] = (
            "bytes 1-3/4" if problem == "range" else "bytes 0-3/4"
        )
        return urllib.response.addinfourl(
            BytesIO(b"data"),
            headers,
            request.full_url,
            200 if request.get_method() == "HEAD" else 206,
        )

    monkeypatch.setattr(urllib.request, "urlopen", respond)

    # when / then
    with pytest.raises(
        ValueError, match="Invalid native artifact range response"
    ):
        download(
            urllib.request.Request("https://registry.test/native.tar.gz"),
            tmp_path / "native.tar.gz",
        )


def test_download_stops_after_repeated_interruptions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    requests: list[str] = []

    def respond(request: urllib.request.Request, timeout: int):
        headers = Message()
        headers["ETag"] = '"v1"'
        headers["Content-Length"] = "4"
        headers["Content-Range"] = "bytes 0-3/4"
        requests.append(request.get_method())
        return urllib.response.addinfourl(
            BytesIO(),
            headers,
            request.full_url,
            200 if request.get_method() == "HEAD" else 206,
        )

    monkeypatch.setattr(urllib.request, "urlopen", respond)

    # when / then
    with pytest.raises(OSError, match="repeatedly interrupted"):
        download(
            urllib.request.Request("https://registry.test/native.tar.gz"),
            tmp_path / "native.tar.gz",
        )
    assert requests == ["HEAD", *["GET"] * 12]
