import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

from tests.fixtures.meshes import box_triangles

if TYPE_CHECKING:
    from pysl1c3r.engines.orca_slicer import orca
else:
    import orca

__all__: list[str] = []

with TemporaryDirectory() as directory:
    model = Path(directory) / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    assert orca.info(str(model)).number_of_facets == 12
    step = (
        Path(__file__).resolve().parents[2]
        / "src/tests/test_data/models/box.step"
    )
    assert orca.info(str(step)).number_of_facets > 0
    project = Path(directory) / "project.3mf"
    orca.export_project([str(model)], str(project))
    assert project.is_file()

    settings = json.dumps(
        {"filament_density": [1.24], "layer_change_gcode": "G92 E0"}
    )
    for input_model in (model, step):
        result = orca.run(
            [str(input_model)], settings, [], "{}", "fdm", "", "", 1, False
        )
        assert result.estimate.material_g > 0
        assert result.estimate.estimated_print_time > 0
    output = Path(directory) / "output.gcode"
    orca.run([str(model)], settings, [], "{}", "fdm", str(output), "", 1, False)
    assert output.is_file() and output.stat().st_size > 0
