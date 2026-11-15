from pathlib import Path

import pytest

from pysl1c3r import OrcaSlicer
from pysl1c3r.core import ModelReadError

__all__: list[str] = []


@pytest.mark.native_slicer
def test_orca_rejects_excessive_amf_entity_expansion(tmp_path: Path) -> None:
    source = Path(__file__).parents[2] / "test_data/models/entity-expansion.amf"
    limited = tmp_path / "limited.amf"
    limited.write_text(
        source.read_text().replace("&e7;</metadata>", "&e5;</metadata>")
    )

    engine = OrcaSlicer()
    assert engine.info(limited)[0].volume == pytest.approx(1 / 6)
    with pytest.raises(ModelReadError):
        engine.info(source)
