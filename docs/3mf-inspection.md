# 3MF structure inspection

`inspect_3mf_structure` reads the root 3MF model and, when present, Bambu-style plate assignments. It returns typed objects, component references, build instances, raw 3MF transforms, the declared unit, names and parts recorded by PrusaSlicer or Bambu Studio, material slots and printer information from Bambu-compatible and PrusaSlicer project settings, and embedded PNG or JPEG previews without invoking a slicer.

```python
from pathlib import Path

from pysl1c3r.utils.project_3mf import inspect_3mf_structure
from pysl1c3r.utils.project_3mf_preview import read_3mf_preview

project = inspect_3mf_structure(Path("project.3mf"))
print(project.application, project.unit, project.plates)
if project.previews:
    image_bytes = read_3mf_preview(project, project.previews[0])
```

This first step does not calculate dimensions or resolve visual colors. A missing plate list means no supported plate metadata was found; it does not imply a single plate. Original transforms remain available. Placed objects include a composed transform that maps coordinates from the referenced model unit into the root model unit. Model geometry is skipped during structure inspection so the mesh is not retained in memory. Non-model metadata XML entries above 64 MiB are rejected. A model is also rejected if its retained structure exceeds 100,000 elements, 16 MiB of text, or 100,000 component placements. Do not use this partial result to validate a project for printing.

Material slots and printer details are values saved in the project, not the live state of a printer or feeder. Missing values remain absent. If both settings formats occur, their printer profiles and material slots are retained separately with their source. PrusaSlicer stores `filament_vendor` as a project-wide value; the reader does not infer a manufacturer for individual slots.

Previews identify whether they belong to the project, a plate or an object. Their format is identified by the file signature; the reader does not decode or generate images. Preview contents are read only when requested and are limited to 16 MiB.

`saved_estimates` contains previously saved Bambu-compatible slice results by plate when present. Times are in seconds, weights in grams and filament lengths in meters. They are historical project metadata, not a new estimate; absent values remain absent and no model/support split is inferred.

Slicer object and part metadata expose a declared extruder number when one is saved. A saved `0` remains `0`; the reader does not infer an effective feeder slot or apply inheritance.

XML files read during inspection reject DTD declarations. Object identifiers must be unique within each model file; the same identifier may be used in different model files. This is not complete 3MF schema validation.

The root model path comes from the package's 3D model relationship. For archives without that relationship, inspection falls back to `3D/3dmodel.model`; this compatibility fallback does not certify that the archive conforms to the 3MF packaging specification.

Standard 3MF base material groups retain their model path, group ID, names and `displaycolor`. Objects retain the property group and index declared in the model. `displaycolor` is a rendering color and is not treated as a physical filament assignment; triangle-level properties and material extensions are not yet read.

Color groups from the 3MF Materials Extension are reported separately from base material display colors and saved filament-slot colors. Their colors represent model color properties; the reader does not infer a physical feeder mapping from them.

`iter_3mf_triangle_properties(project, model_path)` streams explicitly declared standard 3MF triangle property indices. Triangles without overrides are omitted; omitted fields on returned triangles remain absent and can be interpreted alongside the object's declared properties. Slicer-specific face-paint encodings are not yet decoded.

`iter_3mf_mesh_bounds(project, model_path)` reports bounds in millimeters for the triangle mesh of each placed leaf object. It applies the recorded component and build transforms and ignores unused vertices. These are raw mesh bounds: modifier and negative volumes have not been combined or subtracted, so they are not guaranteed to equal the printable model bounds. Geometry is read on demand; up to 5,000,000 vertices are held in a compact buffer per mesh by default, and `max_vertices` can change that explicit limit.

When a Bambu-compatible plate references an object and instance, `build_item_index` identifies the matching build item if it can be resolved uniquely. A missing or ambiguous reference is reported through `status` and has no inferred build-item index.

`iter_3mf_resolved_triangle_properties(project, model_path)` streams every triangle with the 3MF object and triangle property defaults applied. Its status distinguishes missing properties, unknown groups, invalid indices and invalid base-material gradients. Base-material display colors and Materials Extension model colors remain separate; no filament assignment is inferred. As with other on-demand reads, the archive must not be modified between inspection and iteration.

`iter_3mf_prusa_part_bounds(project, model_path)` reports bounds in millimeters for each placed PrusaSlicer part whose triangle range is recorded. It retains the part metadata and reports a missing range explicitly. Model parts, negative volumes and modifiers are measured separately; the results do not apply Boolean subtraction or calculate the final printable shape. Per-part vertex bitmaps are limited to 64 MiB per mesh in addition to the vertex limit.

`iter_3mf_bambu_part_references(project)` resolves each Bambu-compatible part ID to a direct component of its object and preserves the component's model path and transform. Missing IDs, missing components and ambiguous IDs have explicit statuses; no component is selected when a part or component ID is duplicated. These references describe the saved structure and do not calculate Boolean results or infer filament assignments.

`OrcaSlicer.info_plate(path, plate_id=...)` reads geometry for one Bambu-compatible project plate, using its one-based saved ID. Copies of the same object are selected individually. The result includes the plate ID and does not slice, estimate material or check printability. The selected plate must exist, contain instances and resolve each reference. Duplicate or nonconsecutive plate IDs, repeated instances and instances assigned to multiple plates are rejected. The native Orca importer is patched to filter instances as well as objects. A thumbnail reference whose target is absent is omitted from `previews`; the saved reference remains in the plate metadata.

Set `plate_id` on Orca slicer or slice settings to estimate or slice one plate of a 3MF project. The result includes the selected ID and per-filament usage for that plate: `estimate.filaments` or `slice_result.estimate.filaments`. Supplied printer, process and filament profiles apply. Saved filament colors, purge matrix and multipliers are used when present unless explicitly overridden; other project settings are not imported automatically. Plate selection accepts one project at a time. See the [README](../README.md) for material-setting conflicts and limitations.

Prusa FDM and SLA settings also accept a one-based `plate_id`. Prusa determines plate membership from object positions and the configured bed shape, so use the same printer profile as the project. Projects identified as created by PrusaSlicer before 2.9 use its legacy plate layout conversion. A missing or empty plate raises `PlateNotFoundError`. Plate selection does not support the `merge` arrangement option and raises `PlateArrangementUnsupportedError` if requested. Results include the selected plate ID; the project file is not changed.
