from copy import copy
from os import link
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory, TemporaryFile
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MF,
    Project3MFPaintColor,
    Project3MFPaintMaterial,
    Project3MFPaintResult,
    Project3MFSource,
)
from slicer_engine.utils.project_3mf.inspection import inspect_3mf_structure
from slicer_engine.utils.project_3mf.paint.colors import ColorProperties
from slicer_engine.utils.project_3mf.paint.model import (
    ModelPaintWriter,
    TriangleEdit,
)
from slicer_engine.utils.project_3mf.xml import read_xml

__all__ = ["paint_3mf"]


def paint_3mf(
    source: Path,
    *edits: Project3MFPaintMaterial | Project3MFPaintColor,
    output_file_path: Path,
) -> Project3MFPaintResult:
    project = inspect_3mf_structure(source)
    if not edits:
        raise ValueError("At least one paint assignment is required")
    if output_file_path.exists():
        raise FileExistsError(output_file_path)
    if output_file_path.suffix.lower() != ".3mf":
        raise ValueError("Output must be a 3MF file")
    assignments = validated_assignments(project, edits)
    with TemporaryDirectory(dir=output_file_path.parent) as directory:
        staged = Path(directory) / "painted.3mf"
        with ZipFile(source) as original, ZipFile(staged, "w") as target:
            target.comment = original.comment
            for info in original.infolist():
                with original.open(info) as input_stream:
                    with target.open(copy(info), "w") as output_stream:
                        if info.filename in assignments:
                            with TemporaryFile() as model:
                                copyfileobj(input_stream, model)
                                model.seek(0)
                                writer = ModelPaintWriter(
                                    assignments[info.filename]
                                )
                                writer.parse(model)
                                color_edits = [
                                    patch
                                    for patch in writer.patches
                                    if patch.edit.color is not None
                                ]
                                if color_edits:
                                    colors = ColorProperties(
                                        read_xml(
                                            original, info.filename, model=True
                                        ),
                                        writer.resource_ids,
                                    )
                                    attributes = {
                                        patch.offset: colors.apply(patch)
                                        for patch in color_edits
                                    }
                                    writer.write_materials(
                                        model,
                                        output_stream,
                                        colors=attributes,
                                        resources=colors.xml(),
                                    )
                                else:
                                    writer.write_materials(model, output_stream)
                        else:
                            copyfileobj(input_stream, output_stream)
            stale = sorted(
                info.filename
                for info in original.infolist()
                if info.filename.lower().endswith((".gcode", ".gcode.md5"))
                or info.filename == "Metadata/slice_info.config"
            )
            stale.extend(preview.path for preview in project.previews)
        link(staged, output_file_path)
    return Project3MFPaintResult(
        output_file_path=output_file_path,
        possibly_stale_entries=sorted(set(stale)),
        unsupported_applied_color_slicers=(
            ["PrusaSlicer", "OrcaSlicer"]
            if any(
                isinstance(edit, Project3MFPaintColor)
                and edit.color is not None
                for edit in edits
            )
            else []
        ),
    )


def validated_assignments(
    project: Project3MF,
    edits: tuple[Project3MFPaintMaterial | Project3MFPaintColor, ...],
) -> dict[str, dict[tuple[int, int], TriangleEdit]]:
    objects = {(obj.model_path, obj.object_id) for obj in project.objects}
    assignments: dict[str, dict[tuple[int, int], TriangleEdit]] = {}
    for edit in edits:
        material_source = Project3MFSource.BAMBU_COMPATIBLE
        if (edit.region.model_path, edit.region.object_id) not in objects:
            raise ValueError("Paint region refers to a missing object")
        if (
            isinstance(edit, Project3MFPaintMaterial)
            and edit.material_slot is not None
        ):
            slots = [
                slot
                for slot in project.material_slots or []
                if slot.slot == edit.material_slot
            ]
            if len(slots) != 1:
                raise ValueError("Material slot is missing or ambiguous")
            maximum = 15 if slots[0].source == Project3MFSource.PRUSA else 16
            if edit.material_slot > maximum:
                raise ValueError("Material slot exceeds slicer paint limit")
            material_source = slots[0].source
        model_edits = assignments.setdefault(edit.region.model_path, {})
        for triangle in edit.region.triangle_indices:
            key = (edit.region.object_id, triangle)
            previous = model_edits.get(key, TriangleEdit())
            if isinstance(edit, Project3MFPaintMaterial):
                model_edits[key] = previous._replace(
                    material=edit, material_source=material_source
                )
            else:
                model_edits[key] = previous._replace(color=edit)
    return assignments
