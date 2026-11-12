# 3MF structure inspection

`inspect_3mf_structure` reads the root 3MF model and, when present, Bambu-style plate assignments. It returns typed objects, component references, build instances, raw 3MF transforms, the declared unit and names and parts recorded by PrusaSlicer or Bambu Studio without invoking a slicer.

```python
from pathlib import Path

from slicer_engine.utils.project_3mf import inspect_3mf_structure

project = inspect_3mf_structure(Path("project.3mf"))
print(project.application, project.unit, project.plates)
```

This first step does not calculate dimensions, interpret materials or read previews. A missing plate list means no supported plate metadata was found; it does not imply a single plate. Transforms are the original 12 values, not composed world transforms. Model geometry is skipped during structure inspection so the mesh is not retained in memory. Non-model metadata XML entries above 64 MiB are rejected. A model is also rejected if its retained structure exceeds 100,000 elements or 16 MiB of text. Do not use this partial result to validate a project for printing.
