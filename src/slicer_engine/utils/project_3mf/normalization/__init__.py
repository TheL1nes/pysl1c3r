from itertools import product
from os import link
from pathlib import Path
from shutil import copyfileobj
from tempfile import TemporaryDirectory, TemporaryFile
from xml.sax.saxutils import quoteattr
from zipfile import ZIP_DEFLATED, ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFNormalizationResult,
    Project3MFPropertyLoss,
    Project3MFSource,
)
from slicer_engine.utils.project_3mf.inspection import inspect_3mf_structure
from slicer_engine.utils.project_3mf.normalization.losses import (
    merge_property_losses,
    metadata_losses,
)
from slicer_engine.utils.project_3mf.normalization.part import (
    write_normalized_part,
)
from slicer_engine.utils.project_3mf.normalization.parts import (
    direct_mesh_part_ranges,
    unreferenced_objects,
)
from slicer_engine.utils.project_3mf.normalization.plates import (
    prusa_plate_translations,
)
from slicer_engine.utils.project_3mf.normalization.settings import (
    prusa_settings,
    unconverted_settings,
)

__all__ = ["normalize_3mf_for_prusa"]

ROLES = {
    "normal_part": "ModelPart",
    "negative_part": "NegativeVolume",
    "modifier_part": "ParameterModifier",
    "support_enforcer": "SupportEnforcer",
    "support_blocker": "SupportBlocker",
}


def normalize_3mf_for_prusa(
    source: Path, *, output_file_path: Path
) -> Project3MFNormalizationResult:
    project = inspect_3mf_structure(source)
    if output_file_path.exists():
        raise FileExistsError(output_file_path)
    if output_file_path.suffix.lower() != ".3mf":
        raise ValueError("Output must be a 3MF file")
    objects = {(obj.model_path, obj.object_id): obj for obj in project.objects}
    translations = prusa_plate_translations(project)
    settings = prusa_settings(project)
    omitted_objects = unreferenced_objects(project)
    property_losses: dict[tuple[str, int], Project3MFPropertyLoss] = {}
    with TemporaryDirectory(dir=output_file_path.parent) as directory:
        staged = Path(directory) / "normalized.3mf"
        with (
            ZipFile(source) as original,
            ZipFile(staged, "w", ZIP_DEFLATED) as target,
        ):
            missing_settings = unconverted_settings(original)
            missing_metadata = metadata_losses(original)
            omitted_entries = sorted(
                entry.filename
                for entry in original.infolist()
                if not entry.is_dir()
            )
            target.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="application/xml"/></Types>',
            )
            target.writestr(
                "_rels/.rels",
                '<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="r1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>',
            )
            with (
                TemporaryFile() as build,
                TemporaryFile() as config,
                TemporaryFile() as model,
            ):
                model.write(
                    (
                        f'<?xml version="1.0"?><model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:slic3rpe="http://schemas.slic3r.org/3mf/2017/06" unit={quoteattr(project.unit.value)}><metadata name="slic3rpe:Version3mf">1</metadata><resources>'
                    ).encode()
                )
                config.write(b"<config>")
                for output_id, instance in enumerate(project.instances, 1):
                    if not instance.printable or not instance.placed_objects:
                        raise ValueError("3MF build item is not printable")
                    root = objects[(instance.model_path, instance.object_id)]
                    model.write(
                        f'<object id="{output_id}" type="model"><mesh><vertices>'.encode()
                    )
                    config.write(f'<object id="{output_id}">'.encode())
                    name = next(
                        (
                            item.name
                            for item in root.slicer_metadata
                            if item.name
                        ),
                        root.name or "",
                    )
                    config.write(
                        f'<metadata type="object" key="name" value={quoteattr(name)}/>'.encode()
                    )
                    vertex_offset = triangle_offset = 0
                    direct_ranges = direct_mesh_part_ranges(root)
                    expected_triangles = (
                        max(bounds[1] for _, bounds in direct_ranges) + 1
                        if direct_ranges
                        else None
                    )
                    with (
                        TemporaryFile() as vertices,
                        TemporaryFile() as triangles,
                    ):
                        for placement, (direct_part, bounds) in product(
                            instance.placed_objects,
                            direct_ranges or [(None, None)],
                        ):
                            part = write_normalized_part(
                                original,
                                objects,
                                root,
                                placement,
                                project.unit,
                                vertices,
                                triangles,
                                vertex_offset,
                                direct_part,
                                bounds,
                                expected_triangles,
                            )
                            merge_property_losses(
                                property_losses, part.property_losses
                            )
                            kind = (
                                part.metadata.kind
                                if part.metadata
                                else "normal_part"
                            )
                            if kind not in ROLES:
                                raise ValueError(
                                    f"Unsupported Bambu part type: {kind}"
                                )
                            config.write(
                                f'<volume firstid="{triangle_offset}" lastid="{triangle_offset + part.triangles - 1}"><metadata type="volume" key="volume_type" value={quoteattr(ROLES[kind])}/>'.encode()
                            )
                            if part.metadata and part.metadata.name:
                                config.write(
                                    f'<metadata type="volume" key="name" value={quoteattr(part.metadata.name)}/>'.encode()
                                )
                            extruder = (
                                part.metadata.declared_extruder
                                if part.metadata
                                else None
                            )
                            if extruder is None:
                                extruder = next(
                                    (
                                        item.declared_extruder
                                        for item in root.slicer_metadata
                                        if item.source
                                        == Project3MFSource.BAMBU_COMPATIBLE
                                        and item.declared_extruder is not None
                                    ),
                                    None,
                                )
                            if extruder is not None:
                                config.write(
                                    f'<metadata type="volume" key="extruder" value="{extruder}"/>'.encode()
                                )
                            config.write(b"</volume>")
                            vertex_offset += part.vertices
                            triangle_offset += part.triangles
                        vertices.seek(0)
                        copyfileobj(vertices, model)
                        model.write(b"</vertices><triangles>")
                        triangles.seek(0)
                        copyfileobj(triangles, model)
                    model.write(b"</triangles></mesh></object>")
                    config.write(b"</object>")
                    transform = list(instance.transform.values)
                    dx, dy = translations[output_id - 1]
                    transform[9] += dx
                    transform[10] += dy
                    values = " ".join(map(str, transform))
                    build.write(
                        f'<item objectid="{output_id}" transform={quoteattr(values)}/>'.encode()
                    )
                model.write(b"</resources><build>")
                build.seek(0)
                copyfileobj(build, model)
                model.write(b"</build></model>")
                model.seek(0)
                with target.open("3D/3dmodel.model", "w") as output:
                    copyfileobj(model, output)
                config.write(b"</config>")
                config.seek(0)
                with target.open(
                    "Metadata/Slic3r_PE_model.config", "w"
                ) as output:
                    copyfileobj(config, output)
            target.writestr("Metadata/Slic3r_PE.config", settings)
        link(staged, output_file_path)
    return Project3MFNormalizationResult(
        output_file_path=output_file_path,
        unconverted_settings=missing_settings,
        omitted_archive_entries=omitted_entries,
        omitted_objects=omitted_objects,
        metadata_losses=missing_metadata,
        property_losses=list(property_losses.values()),
    )
