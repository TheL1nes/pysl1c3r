import json
from pathlib import Path

import pytest

from scripts.rust_native_notices import (
    CargoMetadata,
    CargoPackage,
    copy_notices,
)

__all__: list[str] = []


def test_cargo_notices_use_crate_files_and_versioned_fallback(
    tmp_path: Path,
) -> None:
    crate = tmp_path / "crate"
    crate.mkdir()
    (crate / "Cargo.toml").write_text('[package]\nname = "example"\n')
    (crate / "LICENSE-MIT").write_text("upstream license\n")
    missing = tmp_path / "missing"
    missing.mkdir()
    (missing / "Cargo.toml").write_text('[package]\nname = "fallback"\n')
    fallback = tmp_path / "fallback"
    (fallback / "fallback-2.0").mkdir(parents=True)
    (fallback / "fallback-2.0" / "LICENSE").write_text("pinned license\n")
    first = CargoPackage(
        name="example",
        version="1.0",
        source="registry+https://github.com/rust-lang/crates.io-index",
        manifest_path=str(crate / "Cargo.toml"),
        license="MIT",
        license_file=None,
        repository=None,
        authors=["Author"],
    )
    second = CargoPackage(
        name="fallback",
        version="2.0",
        source="registry+https://github.com/rust-lang/crates.io-index",
        manifest_path=str(missing / "Cargo.toml"),
        license="MIT",
        license_file=None,
        repository=None,
        authors=[],
    )
    output = tmp_path / "output"
    copy_notices(CargoMetadata(packages=[second, first]), fallback, output)
    copy_notices(CargoMetadata(packages=[second, first]), fallback, output)
    assert (
        output / "example-1.0" / "LICENSE-MIT"
    ).read_text() == "upstream license\n"
    assert (
        output / "fallback-2.0" / "LICENSE"
    ).read_text() == "pinned license\n"
    entries = json.loads((output / "crates.json").read_text())
    assert [(entry["name"], entry["source"]) for entry in entries] == [
        ("example", "crate"),
        ("fallback", "pinned upstream"),
    ]

    with pytest.raises(ValueError, match="Duplicate crate name and version"):
        copy_notices(
            CargoMetadata(packages=[first, first]),
            fallback,
            tmp_path / "duplicate",
        )

    second["source"] = "git+https://example.com/other-repository"
    with pytest.raises(ValueError, match="Missing license files"):
        copy_notices(
            CargoMetadata(packages=[second]),
            fallback,
            tmp_path / "other-source",
        )
    second["source"] = "registry+https://github.com/rust-lang/crates.io-index"
    second["version"] = "2.1"
    with pytest.raises(
        ValueError, match=r"Missing license files for fallback 2\.1"
    ):
        copy_notices(
            CargoMetadata(packages=[second]), fallback, tmp_path / "failed"
        )

    first["license_file"] = "missing-license"
    with pytest.raises(ValueError, match="Missing declared license"):
        copy_notices(
            CargoMetadata(packages=[first]), fallback, tmp_path / "declared"
        )
