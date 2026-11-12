# 3MF structure inspection

`inspect_3mf_structure` reads the root 3MF model and, when present, Bambu-style plate assignments. It returns typed objects, component references, build instances, raw 3MF transforms and the declared unit without invoking a slicer.

```python
from pathlib import Path

from slicer_engine.utils.project_3mf import inspect_3mf_structure

project = inspect_3mf_structure(Path("project.3mf"))
print(project.application, project.unit, project.plates)
```

This first step does not calculate dimensions, traverse external component models, resolve slicer-specific object names, interpret materials or read previews. A missing plate list means no supported plate metadata was found; it does not imply a single plate. Transforms are the original 12 values, not composed world transforms. XML entries above 64 MiB are currently rejected; streaming large models is pending. Do not use this partial result to validate a project for printing.
