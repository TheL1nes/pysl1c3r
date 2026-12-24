from pathlib import Path

import pytest

from scripts.verify_backend_update import verify_backend_update

__all__: list[str] = []


@pytest.mark.parametrize("regenerated", ["v2", "v1"])
def test_verify_requires_completed_regeneration(
    regenerated: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "backend_versions.txt").write_text(
        f"orca SoftFever/OrcaSlicer v2 {regenerated}\n"
    )
    monkeypatch.setattr(
        "scripts.verify_backend_update.current_revision", lambda *args: "a" * 40
    )
    monkeypatch.setattr(
        "scripts.verify_backend_update.tag_revision", lambda *args: "a" * 40
    )

    # when and then
    if regenerated == "v2":
        verify_backend_update("orca", tmp_path)
    else:
        with pytest.raises(ValueError, match="not fully regenerated"):
            verify_backend_update("orca", tmp_path)


def test_verify_rejects_mismatched_release_revision(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # given
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "backend_versions.txt").write_text(
        "orca SoftFever/OrcaSlicer v2 v2\n"
    )
    monkeypatch.setattr(
        "scripts.verify_backend_update.current_revision", lambda *args: "a" * 40
    )
    monkeypatch.setattr(
        "scripts.verify_backend_update.tag_revision", lambda *args: "b" * 40
    )

    # when and then
    with pytest.raises(ValueError, match="does not match"):
        verify_backend_update("orca", tmp_path)
