# 3MF structure inspection

`inspect_3mf_structure` reads the root 3MF model and, when present, Bambu-style plate assignments. It returns typed objects, component references, build instances, raw 3MF transforms, the declared unit, names and parts recorded by PrusaSlicer or Bambu Studio, and material slots and printer information from Bambu-compatible and PrusaSlicer project settings without invoking a slicer.

```python
from pathlib import Path

from slicer_engine.utils.project_3mf import inspect_3mf_structure

project = inspect_3mf_structure(Path("project.3mf"))
print(project.application, project.unit, project.plates)
```

This first step does not calculate dimensions, resolve visual colors or read previews. A missing plate list means no supported plate metadata was found; it does not imply a single plate. Original transforms remain available. Placed objects include a composed transform when all model files on their component path use the root unit; mixed-unit paths report no composed transform. Model geometry is skipped during structure inspection so the mesh is not retained in memory. Non-model metadata XML entries above 64 MiB are rejected. A model is also rejected if its retained structure exceeds 100,000 elements, 16 MiB of text, or 100,000 component placements. Do not use this partial result to validate a project for printing.

Material slots and printer details are values saved in the project, not the live state of a printer or feeder. Missing values remain absent. If both settings formats occur, their printer profiles and material slots are retained separately with their source. PrusaSlicer stores `filament_vendor` as a project-wide value; the reader does not infer a manufacturer for individual slots.
