import json
import runpy
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

from tests.fixtures.meshes import box_triangles

if TYPE_CHECKING:
    from pysl1c3r.engines.dragonfruit import bindings
    from pysl1c3r.engines.orca_slicer import orca
    from pysl1c3r.engines.prusa_slicer import prusa
else:
    import bindings
    import orca
    import prusa

__all__: list[str] = []

with TemporaryDirectory() as directory:
    folder = Path(directory) / "zażółć_日本"
    folder.mkdir()
    model = folder / "model_ś.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    step = folder / "model_ś.step"
    step.write_bytes(
        (
            Path(__file__).resolve().parents[2]
            / "src/tests/test_data/models/box.step"
        ).read_bytes()
    )
    missing = folder / "missing.stl"

    for slicer in (orca, prusa):
        try:
            slicer.info(str(missing))
        except ValueError:
            pass
        else:
            raise AssertionError("Missing model must fail")
        assert slicer.info(str(model)).number_of_facets == 12
        assert slicer.info(str(step)).number_of_facets == 12

    try:
        bindings.info(missing)
    except ValueError:
        pass
    else:
        raise AssertionError("Missing model must fail")
    assert json.loads(bindings.info(model))

for test in ("test_prusa.py", "test_orca.py", "test_dragonfruit.py"):
    runpy.run_path(str(Path(__file__).with_name(test)))
