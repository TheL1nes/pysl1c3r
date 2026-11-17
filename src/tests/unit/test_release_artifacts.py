import hashlib
import sys
import time
import urllib.error
import urllib.request
from email.message import Message
from io import BytesIO
from pathlib import Path

import pytest

from scripts.release_artifacts import main, transfer

__all__: list[str] = []


@pytest.mark.parametrize("status, expected_attempts", [(500, 3), (403, 1)])
def test_release_transfer_retries_only_transient_http_errors(
    status: int, expected_attempts: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    attempts = 0

    def urlopen(request: urllib.request.Request, timeout: int) -> BytesIO:
        nonlocal attempts
        attempts += 1
        raise urllib.error.HTTPError(
            request.full_url, status, "error", Message(), None
        )

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    with pytest.raises(urllib.error.HTTPError):
        transfer(urllib.request.Request("https://gitlab.invalid/package"))
    assert attempts == expected_attempts


@pytest.mark.parametrize(
    "error", [urllib.error.URLError("offline"), TimeoutError()]
)
def test_release_transfer_retries_connection_errors(
    error: Exception, monkeypatch: pytest.MonkeyPatch
) -> None:
    attempts = 0

    def urlopen(request: urllib.request.Request, timeout: int) -> BytesIO:
        nonlocal attempts
        attempts += 1
        raise error

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    with pytest.raises(type(error)):
        transfer(urllib.request.Request("https://gitlab.invalid/package"))
    assert attempts == 3


def test_release_transfer_checks_bytes_before_replacing_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for key, value in {
        "CI_API_V4_URL": "https://gitlab.invalid/api/v4",
        "CI_PROJECT_ID": "43",
        "CI_PIPELINE_ID": "123",
        "CI_JOB_TOKEN": "test-token",
    }.items():
        monkeypatch.setenv(key, value)
    stored: dict[str, bytes] = {}
    attempts = 0

    def urlopen(request: urllib.request.Request, timeout: int) -> BytesIO:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise urllib.error.HTTPError(
                request.full_url, 500, "error", Message(), None
            )
        if request.get_method() == "PUT":
            assert isinstance(request.data, bytes)
            stored[request.full_url] = request.data
            return BytesIO()
        return BytesIO(stored[request.full_url])

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    wheel = tmp_path / "pysl1c3r.whl"
    wheel.write_bytes(b"wheel bytes")
    manifest = tmp_path / "manifest.txt"
    monkeypatch.setattr(
        sys, "argv", ["release", "upload", str(manifest), str(wheel)]
    )
    main()
    assert attempts == 2
    assert manifest.read_text() == (
        f"{hashlib.sha256(wheel.read_bytes()).hexdigest()} {wheel.name}\n"
    )
    output = tmp_path / "downloaded"
    monkeypatch.setattr(
        sys, "argv", ["release", "download", str(manifest), str(output)]
    )
    main()
    assert (output / wheel.name).read_bytes() == wheel.read_bytes()
    stored[next(iter(stored))] = b"changed after upload"
    with pytest.raises(ValueError, match="checksum mismatch"):
        main()
    assert (output / wheel.name).read_bytes() == wheel.read_bytes()
    manifest.write_text(f"{'0' * 64} ../escape.whl\n")
    with pytest.raises(ValueError, match="Invalid distribution filename"):
        main()
    assert not (tmp_path / "escape.whl").exists()
