# 3MF structure inspection

`inspect_3mf_structure` reads the root 3MF model and, when present, Bambu-style plate assignments. It returns typed objects, component references, build instances, raw 3MF transforms, the declared unit and names and parts recorded by PrusaSlicer or Bambu Studio without invoking a slicer.

```python
from pathlib import Path

from slicer_engine.utils.project_3mf import inspect_3mf_structure

project = inspect_3mf_structure(Path("project.3mf"))
print(project.application, project.unit, project.plates)
```

This first step does not calculate dimensions, interpret materials or read previews. A missing plate list means no supported plate metadata was found; it does not imply a single plate. Original transforms remain available. Placed objects include a composed transform that maps coordinates from the referenced model unit into the root model unit. Model geometry is skipped during structure inspection so the mesh is not retained in memory. Non-model metadata XML entries above 64 MiB are rejected. A model is also rejected if its retained structure exceeds 100,000 elements, 16 MiB of text, or 100,000 component placements. Do not use this partial result to validate a project for printing.

When a Bambu-compatible plate references an object and instance, `build_item_index` identifies the matching build item if it can be resolved uniquely. A missing or ambiguous reference is reported through `status`.
