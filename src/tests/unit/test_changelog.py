import subprocess
from pathlib import Path

import pytest

from scripts.changelog import changelog

__all__: list[str] = []


def test_changelog(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # given
    monkeypatch.chdir(tmp_path)
    for args in (
        ["init", "-b", "main"],
        ["config", "user.name", "Test"],
        ["config", "user.email", "test@example.org"],
        ["commit", "--allow-empty", "-m", "Earlier change"],
        ["tag", "0.7.1"],
        ["commit", "--allow-empty", "-m", "First stable version"],
        ["tag", "1.0.0"],
        ["switch", "-c", "fix"],
        ["commit", "--allow-empty", "-m", "Internal commit"],
        ["tag", "1.0.1rc1"],
        ["switch", "main"],
        [
            "merge",
            "--no-ff",
            "fix",
            "-m",
            "Merge branch 'fix' into 'main'",
            "-m",
            "Fix previews",
            "-m",
            "See merge request l1nes/slicer-engine!42",
        ],
        ["tag", "-a", "1.0.1", "-m", "Release"],
        ["commit", "--allow-empty", "-m", "Unreleased"],
    ):
        subprocess.run(["git", *args], check=True)

    # when
    result = changelog()

    # then
    assert result == changelog()
    assert result.index("## 1.0.1") < result.index("## 1.0.0")
    assert result.count("- Fix previews (!42)") == 1
    assert "- First stable version" in result
    assert "rc1" not in result
    assert "Earlier change" not in result
    assert "Unreleased" not in result
