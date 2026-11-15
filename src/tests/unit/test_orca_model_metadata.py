import json

import pytest

from pysl1c3r.core.consts import ORCA_SLICER_SYSTEM_PATH

__all__: list[str] = []


@pytest.mark.parametrize(
    ("vendor", "model", "model_id"),
    [
        ("Prusa", "Prusa CORE One", "Prusa_CORE_One"),
        ("BBL", "Bambu Lab P2S", "N7"),
        ("Elegoo", "Elegoo Centauri 2", "Elegoo-C2"),
    ],
)
def test_orca_machine_model_metadata(vendor: str, model: str, model_id: str):
    manifest = json.loads(
        (ORCA_SLICER_SYSTEM_PATH / f"{vendor}.json").read_text()
    )
    entries = manifest["machine_model_list"]
    assert len({entry["name"] for entry in entries}) == len(entries)
    for entry in entries:
        metadata = json.loads(
            (ORCA_SLICER_SYSTEM_PATH / vendor / entry["sub_path"]).read_text()
        )
        assert metadata["type"] == "machine_model"
        assert metadata["name"] == entry["name"]
        if entry["name"] == model:
            assert metadata["model_id"] == model_id
    assert any(entry["name"] == model for entry in entries)
