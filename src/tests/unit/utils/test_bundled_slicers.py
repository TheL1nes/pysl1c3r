from pathlib import Path
from unittest.mock import Mock

import pytest

from slicer_engine.utils import orca_slicer_repo, prusa_slicer_repo


@pytest.mark.parametrize(
    ("module", "name"),
    [(prusa_slicer_repo, "prusa"), (orca_slicer_repo, "orca")],
)
def test_bundled_slicer_is_not_replaced_by_download(
    module, name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    constant = name.upper()
    monkeypatch.setattr(
        module, f"DEFAULT_{constant}_SLICER_PATH", str(tmp_path)
    )
    filename = getattr(
        module, f"EXECUTABLE_{constant}_SLICER_FILE_NAME"
    ).format(version="test")
    bundled = tmp_path / filename
    bundled.write_bytes(b"bundled native estimate extension")
    download = Mock(
        side_effect=AssertionError("Bundled slicer must be used offline")
    )
    monkeypatch.setattr(module, f"download_{name}_slicer_for_linux", download)
    assert (
        getattr(module, f"get_{name}_slicer")(
            version="test", dest=str(tmp_path)
        )
        == bundled
    )
    download.assert_not_called()


@pytest.mark.parametrize(
    ("module", "name"),
    [(prusa_slicer_repo, "prusa"), (orca_slicer_repo, "orca")],
)
def test_release_download_cache_and_errors(module, name, tmp_path, monkeypatch):
    import json
    from hashlib import sha256

    payload = b"executable contents"
    asset = tmp_path / "release.AppImage"
    asset.write_bytes(payload)
    release = {
        "name": "test-version",
        "tag_name": "test-version",
        "draft": False,
        "prerelease": False,
        "assets": [
            {
                "name": asset.name,
                "browser_download_url": asset.as_uri(),
                "digest": "sha256:" + sha256(payload).hexdigest(),
            }
        ],
    }
    manifest = tmp_path / "releases.json"
    manifest.write_text(json.dumps([release]))
    monkeypatch.setattr(
        module,
        f"DEFAULT_{name.upper()}_SLICER_REPO_LINK_FOR_LINUX",
        manifest.as_uri(),
    )
    get = getattr(module, f"get_{name}_slicer")
    download = getattr(module, f"download_{name}_slicer_for_linux")
    destination = str(tmp_path / "installed")
    output = get(version="test-version", dest=destination)
    assert output.read_bytes() == payload
    assert output.stat().st_mode & 0o100
    assert not list(output.parent.glob("*.tmp"))
    monkeypatch.setattr(
        module,
        "download_url",
        Mock(
            side_effect=AssertionError(
                "valid cached executable must not be downloaded"
            )
        ),
    )
    assert Path(download(version="test-version", dest=destination)) == output
    assert (
        module.check_if_executable_exists(
            dest=destination, version="test-version", digest_sha256="wrong"
        )
        is None
    )
    if name == "prusa":
        assert (
            module.get_release_information_for_linux()[0].name == "test-version"
        )
    with pytest.raises(FileNotFoundError, match="Not found release"):
        module.get_release_information_for_linux(version="missing")
    release["assets"] = []
    manifest.write_text(json.dumps([release]))
    with pytest.raises(FileNotFoundError, match="Available files"):
        module.get_release_information_for_linux(version="test-version")
    monkeypatch.setattr(module, "platform", "darwin")
    with pytest.raises(Exception, match="does not support"):
        download()
    monkeypatch.setattr(
        module,
        f"download_{name}_slicer_for_linux",
        lambda **kwargs: str(tmp_path / "missing.AppImage"),
    )
    with pytest.raises(FileNotFoundError, match="Not found"):
        get(version="nonexistent", dest=str(tmp_path / "missing"))


def test_dragonfruit_path_discovery_and_missing_binary(tmp_path, monkeypatch):
    from slicer_engine.utils import dragonfruit

    monkeypatch.setattr(dragonfruit, "PATH_TO_RESOURCES", tmp_path)
    executable = tmp_path / "dragonfruit-cli"
    executable.touch(mode=0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert dragonfruit.get_dragonfruit_slicer() == executable
    executable.unlink()
    with pytest.raises(FileNotFoundError, match="slicer_path"):
        dragonfruit.get_dragonfruit_slicer()
