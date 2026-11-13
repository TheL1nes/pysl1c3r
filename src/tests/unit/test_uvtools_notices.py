import json
from pathlib import Path

import pytest

from scripts.uvtools.copy_licenses import copy_licenses

__all__: list[str] = []


def test_collects_declared_licenses_and_packaged_notices(tmp_path: Path):
    packages = tmp_path / "packages"
    expression = packages / "expression" / "1.0"
    expression.mkdir(parents=True)
    (expression / "expression.nuspec").write_text(
        '<package xmlns="urn:nuget"><metadata><license type="expression">MIT</license></metadata></package>'
    )
    (expression / "THIRD-PARTY-NOTICES.txt").write_text("third party terms")
    licensed = packages / "licensed" / "2.0"
    licensed.mkdir(parents=True)
    (licensed / "licensed.nuspec").write_text(
        '<package xmlns="urn:nuget"><metadata><license type="file">LICENSE.txt</license></metadata></package>'
    )
    (licensed / "LICENSE.txt").write_text("package terms")
    assets = tmp_path / "project.assets.json"
    assets.write_text(
        json.dumps(
            {
                "packageFolders": {str(packages): {}},
                "libraries": {
                    "Expression/1.0": {
                        "type": "package",
                        "path": "expression/1.0",
                    },
                    "Licensed/2.0": {"type": "package", "path": "licensed/2.0"},
                    "Project/1.0": {"type": "project"},
                },
            }
        )
    )
    output = tmp_path / "notices"
    copy_licenses(assets, output)
    notice = (output / "NUGet-NOTICES.md").read_text()
    assert "Expression/1.0: expression: MIT" in notice
    assert "Licensed/2.0: file: Licensed-2.0/LICENSE.txt" in notice
    assert "Project/1.0" not in notice
    assert (
        output / "Expression-1.0/THIRD-PARTY-NOTICES.txt"
    ).read_text() == "third party terms"
    assert (output / "Licensed-2.0/LICENSE.txt").read_text() == "package terms"


@pytest.mark.parametrize("package_path", ["../outside", "/etc"])
def test_rejects_unsafe_package_paths(tmp_path: Path, package_path: str):
    assets = tmp_path / "project.assets.json"
    assets.write_text(
        json.dumps(
            {
                "packageFolders": {str(tmp_path): {}},
                "libraries": {
                    "Package/1.0": {"type": "package", "path": package_path}
                },
            }
        )
    )
    with pytest.raises(ValueError, match="Unsafe NuGet package path"):
        copy_licenses(assets, tmp_path / "output")


def test_rejects_license_file_outside_package(tmp_path: Path):
    package = tmp_path / "package"
    package.mkdir()
    (package / "package.nuspec").write_text(
        '<package><metadata><license type="file">../private.txt</license></metadata></package>'
    )
    (tmp_path / "private.txt").write_text("not a license")
    assets = tmp_path / "project.assets.json"
    assets.write_text(
        json.dumps(
            {
                "packageFolders": {str(tmp_path): {}},
                "libraries": {
                    "Package/1.0": {"type": "package", "path": "package"}
                },
            }
        )
    )
    with pytest.raises(ValueError, match="Missing or unsafe license file"):
        copy_licenses(assets, tmp_path / "output")
