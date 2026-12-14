from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pysl1c3r.engines.orca_slicer import orca
    from pysl1c3r.engines.prusa_slicer import prusa
else:
    import orca
    import prusa

__all__: list[str] = []

step = (
    Path(__file__).resolve().parents[2] / "src/tests/test_data/models/box.step"
)
assert orca.info(str(step)).number_of_facets == 12
assert prusa.info(str(step)).number_of_facets == 12
