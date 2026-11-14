import hashlib
import sys
import urllib.request
from io import BytesIO
from pathlib import Path

import pytest

from scripts.release_artifacts import main

__all__: list[str] = []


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

    def urlopen(request: urllib.request.Request, timeout: int) -> BytesIO:
        if request.get_method() == "PUT":
            assert isinstance(request.data, bytes)
            stored[request.full_url] = request.data
            return BytesIO()
        return BytesIO(stored[request.full_url])

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    wheel = tmp_path / "pysl1c3r.whl"
    wheel.write_bytes(b"wheel bytes")
    manifest = tmp_path / "manifest.txt"
    monkeypatch.setattr(
        sys, "argv", ["release", "upload", str(manifest), str(wheel)]
    )
    main()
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
