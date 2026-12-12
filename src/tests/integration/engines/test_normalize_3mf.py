import json
import re
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from pysl1c3r import OrcaSlicer, PrusaSlicer
from pysl1c3r.core import NativeSlicerError
from pysl1c3r.schemas.engines.configuration_validation import (
    ConfigurationCheck,
)
from pysl1c3r.schemas.engines.orca_slicer.input import (
    PrintOptions as OrcaPrintOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.options.process_options import (
    LayersAndPerimetersOptions,
    OrcaSlicerProcessOptions,
)
from pysl1c3r.schemas.engines.orca_slicer.settings.slice_settings import (
    OrcaSlicerBBLSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.settings.slicer_settings import (
    OrcaSlicerBBLSlicerSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer import PSFDMSliceSettings
from pysl1c3r.schemas.engines.prusa_slicer.input import PrintOptions
from pysl1c3r.utils.project_3mf import inspect_3mf_structure, normalization
from pysl1c3r.utils.project_3mf.normalization import (
    normalize_3mf_for_prusa,
)

__all__: list[str] = []


def test_normalized_project_settings_are_used_and_can_be_overridden(
    tmp_path: Path,
):
    fixture = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    estimates = []
    overridden = []
    projects = []
    engine = PrusaSlicer()
    for shield in ("disabled", "enabled"):
        source = tmp_path / f"{shield}.3mf"
        with ZipFile(fixture) as original, ZipFile(source, "w") as archive:
            for entry in original.infolist():
                data = original.read(entry)
                if entry.filename == "Metadata/project_settings.config":
                    settings = json.loads(data)
                    settings.update(
                        draft_shield=shield, skirt_loops="1", skirt_height="1"
                    )
                    data = json.dumps(settings).encode()
                archive.writestr(entry, data)
        project = normalize_3mf_for_prusa(
            source, output_file_path=tmp_path / f"{shield}-prusa.3mf"
        ).output_file_path
        projects.append(project)
        estimates.append(
            engine.estimate(
                project,
                settings=PSFDMSliceSettings(output=tmp_path, plate_id=1),
            ).material_g
        )
        overridden.append(
            engine.estimate(
                project,
                settings=PSFDMSliceSettings(
                    output=tmp_path,
                    plate_id=1,
                    options=PrintOptions(
                        draft_shield="disabled", skirts=1, skirt_height=1
                    ),
                ),
            ).material_g
        )
        if shield == "enabled":
            validation = engine.validate_configuration(
                project,
                settings=PSFDMSliceSettings(output=tmp_path, plate_id=1),
            )
            assert (
                ConfigurationCheck.PROFILE_COMPATIBILITY in validation.skipped
            )
            result = engine.slice(
                project,
                settings=PSFDMSliceSettings(
                    output=tmp_path,
                    plate_id=1,
                    print_profile="P1P Standard - 0.20mm",
                ),
            )
            assert result.settings.draft_shield == "disabled"
    assert estimates[0] != pytest.approx(estimates[1])
    assert overridden[0] == pytest.approx(overridden[1])
    with pytest.raises(NativeSlicerError, match="Conflicting 3MF project"):
        engine.estimate(*projects)


def test_orca_project_settings_are_used_and_can_be_overridden(tmp_path: Path):
    fixture = (
        Path(__file__).parents[2] / "test_data/models/three_mf/orca-badge.3mf"
    )
    estimates = []
    overridden = []
    projects = []
    engine = OrcaSlicer()
    for walls in (1, 5):
        project = tmp_path / f"{walls}.3mf"
        with ZipFile(fixture) as original, ZipFile(project, "w") as archive:
            for entry in original.infolist():
                data = original.read(entry)
                if entry.filename == "Metadata/project_settings.config":
                    settings = json.loads(data)
                    settings["wall_loops"] = str(walls)
                    settings["wipe_tower_x"] = ["30"]
                    settings["wipe_tower_y"] = ["30"]
                    data = json.dumps(settings).encode()
                archive.writestr(entry, data)
        projects.append(project)
        estimates.append(engine.estimate(project).estimated_print_time)
        for settings in (
            OrcaSlicerBBLSliceSettings(
                outputdir=tmp_path, options=OrcaPrintOptions(wall_loops=1)
            ),
            OrcaSlicerBBLSliceSettings(
                outputdir=tmp_path,
                process_options=OrcaSlicerProcessOptions(
                    layers_and_perimeters=LayersAndPerimetersOptions(
                        wall_loops=1
                    )
                ),
            ),
        ):
            result = engine.slice(project, settings=settings)
            assert result.settings.wall_loops == 1
            overridden.append(
                engine.estimate(project, settings=settings).estimated_print_time
            )
        if walls == 5:
            validation = engine.validate_configuration(project)
            assert (
                ConfigurationCheck.PROFILE_COMPATIBILITY in validation.skipped
            )
            result = engine.slice(
                project,
                settings=OrcaSlicerBBLSliceSettings(
                    outputdir=tmp_path,
                    printer="Bambu Lab P1P 0.4 nozzle",
                    process="0.20mm Standard @BBL P1P",
                    filaments=["Generic PLA @BBL P1P"],
                ),
            )
            assert result.settings.wall_loops == 2
    assert estimates[0] != pytest.approx(estimates[1])
    for value in overridden:
        assert abs(value - estimates[0]) < abs(value - estimates[1])
    slicer_settings = OrcaSlicerBBLSlicerSettings()
    for _ in range(3):
        slicer_settings.filaments.append("Bambu PLA Basic @BBL X1C")
    result = OrcaSlicer(slicer_settings=slicer_settings).slice(
        projects[0], settings=OrcaSlicerBBLSliceSettings(outputdir=tmp_path)
    )
    assert len(result.settings.filament_density) == 4
    with pytest.raises(NativeSlicerError, match="Conflicting 3MF project"):
        engine.estimate(*projects)


def test_normalization_does_not_overwrite_existing_files(tmp_path: Path):
    source = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    target = tmp_path / "existing.3mf"
    target.write_bytes(b"existing")
    with pytest.raises(FileExistsError):
        normalize_3mf_for_prusa(source, output_file_path=target)
    assert target.read_bytes() == b"existing"
    with pytest.raises(ValueError, match="Output must be a 3MF file"):
        normalize_3mf_for_prusa(source, output_file_path=tmp_path / "bad.zip")


@pytest.mark.parametrize("problem", ["not_printable", "unsupported_part"])
def test_normalization_rejects_unsupported_project_without_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, problem: str
):
    source = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    project = inspect_3mf_structure(source)
    if problem == "not_printable":
        project.instances[0].printable = False
    else:
        obj = next(item for item in project.objects if item.object_id == 10)
        obj.slicer_metadata[0].parts[0].kind = "unknown"
    monkeypatch.setattr(
        normalization, "inspect_3mf_structure", lambda _: project
    )
    target = tmp_path / "output.3mf"
    with pytest.raises(ValueError):
        normalize_3mf_for_prusa(source, output_file_path=target)
    assert not target.exists()


def test_normalization_reports_unreferenced_objects(tmp_path: Path):
    # given
    fixture = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    source = tmp_path / "unused.3mf"
    with ZipFile(fixture) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == "3D/3dmodel.model":
                root = ElementTree.fromstring(data)
                namespace = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
                resources = root.find(f"{namespace}resources")
                assert resources is not None
                obj = resources.find(f"{namespace}object")
                assert obj is not None
                unused = deepcopy(obj)
                unused.set("id", "9999")
                resources.append(unused)
                data = ElementTree.tostring(root, encoding="utf-8")
            archive.writestr(entry, data)
    original_hash = sha256(source.read_bytes()).digest()

    # when
    result = normalize_3mf_for_prusa(
        source, output_file_path=tmp_path / "normalized.3mf"
    )

    # then
    assert any(
        obj.model_path == "3D/3dmodel.model" and obj.object_id == 9999
        for obj in result.omitted_objects
    )
    assert sha256(source.read_bytes()).digest() == original_hash


def test_normalized_bambu_project_opens_in_prusa(tmp_path: Path):
    source = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    original_hash = sha256(source.read_bytes()).digest()
    result = normalize_3mf_for_prusa(
        source, output_file_path=tmp_path / "result.3mf"
    )
    output = result.output_file_path
    assert "machine_start_gcode" in result.unconverted_settings
    assert "filament_colour" not in result.unconverted_settings
    assert "enable_support" not in result.unconverted_settings
    assert "nozzle_temperature" not in result.unconverted_settings
    assert "skirt_loops" not in result.unconverted_settings
    assert "sparse_infill_pattern" not in result.unconverted_settings
    assert "Metadata/model_settings.config" in result.omitted_archive_entries
    assert any(
        loss.object_id == 12
        and loss.part_id == 1
        and "source_file" in loss.keys
        and "matrix" in loss.keys
        for loss in result.metadata_losses
    )
    project = inspect_3mf_structure(output)
    assert len(project.instances) == 2
    assert [len(obj.slicer_metadata[0].parts) for obj in project.objects] == [
        9,
        10,
    ]
    assert [
        [part.declared_extruder for part in obj.slicer_metadata[0].parts]
        for obj in project.objects
    ] == [[1, 2, 2, 2, 2, 3, 1, 4, 4], [1, 2, 2, 2, 2, 3, 1, 4, 4, 4]]
    assert project.material_slots is not None
    assert [slot.color for slot in project.material_slots] == [
        "#00793D",
        "#000000",
        "#CD1126",
        "#FEFEFE",
    ]
    original_info = OrcaSlicer().info(source)[0]
    normalized_info = PrusaSlicer().info(output)[0]
    assert normalized_info.number_of_facets == original_info.number_of_facets
    assert normalized_info.number_of_parts == original_info.number_of_parts
    assert normalized_info.volume == pytest.approx(
        original_info.volume, rel=1e-5
    )
    estimates = [
        PrusaSlicer().estimate(
            output, settings=PSFDMSliceSettings(output=tmp_path, plate_id=plate)
        )
        for plate in (1, 2)
    ]
    assert [item.plate_id for item in estimates] == [1, 2]
    assert all(item.material_g > 0 for item in estimates)
    assert sha256(source.read_bytes()).digest() == original_hash


def test_normalized_project_preserves_instance_transforms(tmp_path: Path):
    source = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    original = inspect_3mf_structure(source)
    output = normalize_3mf_for_prusa(
        source, output_file_path=tmp_path / "normalized.3mf"
    ).output_file_path
    result = inspect_3mf_structure(output)
    assert len(original.instances) == len(result.instances) == 2
    for before, after in zip(original.instances, result.instances, strict=True):
        assert after.transform.values[:9] == pytest.approx(
            before.transform.values[:9]
        )
        assert after.transform.values[11] == pytest.approx(
            before.transform.values[11]
        )
    assert result.instances[0].transform.values[9:11] == pytest.approx(
        original.instances[0].transform.values[9:11]
    )


def test_normalized_dual_nozzle_project_opens_in_prusa(tmp_path: Path):
    source = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/bambu-auto-pa-line-dual.3mf"
    )
    result = normalize_3mf_for_prusa(
        source, output_file_path=tmp_path / "normalized.3mf"
    )
    assert any(
        loss.plate_id == 1
        and "filament_maps" in loss.keys
        and "model_instance/identify_id" in loss.keys
        for loss in result.plate_metadata_losses
    )
    info = PrusaSlicer().info(result.output_file_path)[0]
    assert info.number_of_parts == 8
    assert info.volume == pytest.approx(62.5778, rel=0.001)
    assert PrusaSlicer().estimate(result.output_file_path).material_g > 0


def test_normalized_fractional_bed_keeps_both_plates(tmp_path: Path):
    fixture = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    source = tmp_path / "fractional-bed.3mf"
    with ZipFile(fixture) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == "Metadata/project_settings.config":
                settings = json.loads(data)
                settings["printable_area"] = [
                    "0x0",
                    "256.5x0",
                    "256.5x256.5",
                    "0x256.5",
                ]
                data = json.dumps(settings).encode()
            archive.writestr(entry, data)
    result = normalize_3mf_for_prusa(
        source, output_file_path=tmp_path / "normalized.3mf"
    )
    for plate in (1, 2):
        estimate = PrusaSlicer().estimate(
            result.output_file_path,
            settings=PSFDMSliceSettings(output=tmp_path, plate_id=plate),
        )
        assert estimate.plate_id == plate
        assert estimate.material_g > 0


def test_normalized_single_plate_without_bed_shape(tmp_path: Path):
    source = (
        Path(__file__).parents[2] / "test_data/models/three_mf/orca-badge.3mf"
    )
    assert not any(
        printer.bed_shape_mm
        for printer in inspect_3mf_structure(source).printers
    )
    result = normalize_3mf_for_prusa(
        source, output_file_path=tmp_path / "normalized.3mf"
    )
    original = OrcaSlicer().info(source)[0]
    normalized = PrusaSlicer().info(result.output_file_path)[0]
    assert normalized.number_of_facets == original.number_of_facets
    assert normalized.number_of_parts == original.number_of_parts
    assert normalized.volume == pytest.approx(original.volume, rel=1e-5)
    assert any(loss.face_properties for loss in result.property_losses)


def test_fuzzy_skin_survives_prusa_round_trip(tmp_path: Path):
    fixture = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    source = tmp_path / "painted.3mf"
    with ZipFile(fixture) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == "3D/Objects/object_1.model":
                assert b'<triangle v1="0"' in data
                data = data.replace(
                    b'<triangle v1="0"',
                    b'<triangle paint_fuzzy_skin="4" v1="0"',
                    1,
                )
            archive.writestr(entry, data)
    result = normalize_3mf_for_prusa(
        source, output_file_path=tmp_path / "normalized.3mf"
    )
    output = PrusaSlicer().export_project(
        result.output_file_path, output_file_path=tmp_path / "exported.3mf"
    )
    with ZipFile(output) as archive:
        assert b'slic3rpe:fuzzy_skin="4"' in archive.read("3D/3dmodel.model")


def test_part_inherits_object_extruder(tmp_path: Path):
    source = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    modified = tmp_path / "inherited.3mf"
    with ZipFile(source) as original, ZipFile(modified, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == "Metadata/model_settings.config":
                root = ElementTree.fromstring(data)
                obj = root.find("object[@id='10']")
                assert obj is not None
                obj_extruder = next(
                    item
                    for item in obj.findall("metadata")
                    if item.get("key") == "extruder"
                )
                obj_extruder.set("value", "3")
                part = obj.find("part")
                assert part is not None
                extruder = next(
                    item
                    for item in part.findall("metadata")
                    if item.get("key") == "extruder"
                )
                part.remove(extruder)
                data = ElementTree.tostring(root, encoding="utf-8")
            archive.writestr(entry, data)
    result = normalize_3mf_for_prusa(
        modified, output_file_path=tmp_path / "result.3mf"
    )
    output = inspect_3mf_structure(result.output_file_path)
    assert output.objects[0].slicer_metadata[0].parts[0].declared_extruder == 3
    assert output.objects[0].slicer_metadata[0].parts[1].declared_extruder == 2


def test_parent_visual_properties_are_not_silently_discarded(tmp_path: Path):
    source = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    modified = tmp_path / "visual.3mf"
    with ZipFile(source) as original, ZipFile(modified, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == "3D/3dmodel.model":
                root = ElementTree.fromstring(data)
                namespace = (
                    "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
                )
                obj = root.find(
                    f"{{{namespace}}}resources/{{{namespace}}}object[@id='10']"
                )
                assert obj is not None
                obj.set("pid", "1")
                data = ElementTree.tostring(root, encoding="utf-8")
            archive.writestr(entry, data)
    result = normalize_3mf_for_prusa(
        modified, output_file_path=tmp_path / "result.3mf"
    )
    assert any(
        loss.object_id == 10 and loss.object_defaults
        for loss in result.property_losses
    )


def test_triangle_visual_properties_are_reported(tmp_path: Path):
    source = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/kuwait-multiplate.3mf"
    )
    modified = tmp_path / "visual.3mf"
    with ZipFile(source) as original, ZipFile(modified, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            if entry.filename == "3D/Objects/object_1.model":
                assert b'<triangle v1="0"' in data
                data = data.replace(
                    b'<triangle v1="0"', b'<triangle pid="4" p1="0" v1="0"', 1
                )
            archive.writestr(entry, data)
    result = normalize_3mf_for_prusa(
        modified, output_file_path=tmp_path / "result.3mf"
    )
    assert any(
        loss.model_path == "3D/Objects/object_1.model"
        and loss.object_id == 1
        and loss.triangle_overrides
        for loss in result.property_losses
    )


def test_normalizes_parts_stored_as_triangle_ranges(tmp_path: Path):
    fixture = (
        Path(__file__).parents[2]
        / "test_data/models/three_mf/prusa-fdm-roundtrip.3mf"
    )
    source = tmp_path / "ranges.3mf"
    with ZipFile(fixture) as original, ZipFile(source, "w") as archive:
        for entry in original.infolist():
            data = original.read(entry)
            name = entry.filename
            if name == "Metadata/Slic3r_PE_model.config":
                root = ElementTree.fromstring(data)
                roles = {
                    "ModelPart": "normal_part",
                    "NegativeVolume": "negative_part",
                    "ParameterModifier": "modifier_part",
                }
                for obj in root.findall("object"):
                    for part in obj.findall("volume"):
                        part.tag = "part"
                        role = next(
                            item
                            for item in part.findall("metadata")
                            if item.get("key") == "volume_type"
                        )
                        part.set("subtype", roles[role.get("value", "")])
                        part.remove(role)
                plate = ElementTree.SubElement(root, "plate")
                ElementTree.SubElement(
                    plate, "metadata", key="plater_id", value="1"
                )
                for object_id in ("1", "2"):
                    instance = ElementTree.SubElement(plate, "model_instance")
                    ElementTree.SubElement(
                        instance, "metadata", key="object_id", value=object_id
                    )
                    ElementTree.SubElement(
                        instance, "metadata", key="instance_id", value="0"
                    )
                data = ElementTree.tostring(root)
                name = "Metadata/model_settings.config"
            elif name == "3D/3dmodel.model":
                data = re.sub(rb' slic3rpe:[^= ]+="[^"]*"', b"", data)
            archive.writestr(name, data)
        archive.writestr(
            "Metadata/project_settings.config",
            json.dumps(
                {"printable_area": ["0x0", "300x0", "300x300", "0x300"]}
            ),
        )
    output = normalize_3mf_for_prusa(
        source, output_file_path=tmp_path / "output.3mf"
    )
    expected = PrusaSlicer().info(fixture)[0]
    actual = PrusaSlicer().info(output.output_file_path)[0]
    assert actual.number_of_facets == expected.number_of_facets
    assert actual.volume == pytest.approx(expected.volume)
    project = inspect_3mf_structure(output.output_file_path)
    assert [len(obj.slicer_metadata[0].parts) for obj in project.objects] == [
        2,
        4,
    ]
