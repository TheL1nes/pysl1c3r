import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

from tests.fixtures.meshes import box_triangles

if TYPE_CHECKING:
    from pysl1c3r.engines.dragonfruit import bindings
else:
    import bindings

__all__: list[str] = []

settings = {
    "material_density_g_ml": 1.1,
    "exposure_time_s": 2.5,
    "bottom_exposure_time_s": 28,
    "bottom_layer_count": 5,
    "lift_distance_mm": 6,
    "lift_speed_mm_min": 60,
    "retract_speed_mm_min": 150,
    "wait_before_exposure_s": 0,
    "wait_after_exposure_s": 0,
    "layer_height_mm": 0.05,
    "build_width_mm": 218,
    "build_depth_mm": 122,
    "auto_supports": True,
    "object_elevation_mm": 5,
    "scan_pixel_size_mm": 0.3,
    "support_spacing_mm": 3,
    "support_pillar_diameter_mm": 1,
    "support_tip_diameter_mm": 0.4,
    "support_head_height_mm": 1,
    "support_base_diameter_mm": 3,
    "support_base_height_mm": 0.8,
    "threads": 2,
}
with TemporaryDirectory() as directory:
    model = Path(directory) / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    result = json.loads(bindings.estimate([model], json.dumps(settings)))
    assert result["material_g"] > 0
    assert result["estimated_print_time"] > 0
