import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

from tests.fixtures.meshes import box_triangles

if TYPE_CHECKING:
    from pysl1c3r.engines.prusa_slicer import prusa
else:
    import prusa

__all__: list[str] = []

with TemporaryDirectory() as directory:
    model = Path(directory) / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    assert prusa.info(str(model)).number_of_facets == 12
    step = (
        Path(__file__).resolve().parents[2]
        / "src/tests/test_data/models/box.step"
    )
    assert prusa.info(str(step)).number_of_facets > 0
    project = Path(directory) / "project.3mf"
    prusa.export_project([str(model)], str(project))
    assert project.is_file()

    fdm_settings = json.dumps({"filament_density": [1.24]})
    sla_settings = json.dumps({"material_density": 1.1})
    for technology, settings in (("fdm", fdm_settings), ("sla", sla_settings)):
        result = prusa.run(
            [str(model)], settings, [], "{}", technology, "", "", 1, False
        )
        assert result.estimate.material_g > 0
        assert result.estimate.estimated_print_time > 0
    result = prusa.run(
        [str(step)], fdm_settings, [], "{}", "fdm", "", "", 1, False
    )
    assert result.estimate.material_g > 0
    output = Path(directory) / "output.gcode"
    prusa.run(
        [str(model)], fdm_settings, [], "{}", "fdm", str(output), "", 1, False
    )
    assert output.is_file() and output.stat().st_size > 0
    output = Path(directory) / "resin"
    result = prusa.run(
        [str(model)], sla_settings, [], "{}", "sla", str(output), "", 1, False
    )
    assert Path(result.output_path).is_file()
