import struct
from pathlib import Path
from typing import Literal
from unittest.mock import Mock
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from slicer_engine import (
    DragonfruitSlicer,
    OrcaSlicer,
    PrusaSlicer,
    PrusaSlicerSLA,
)
from slicer_engine.engines.dragonfruit import bindings
from slicer_engine.engines.prusa_slicer import prusa
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
    EstimateSettings,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
    OrcaSlicerBBLSliceSettings,
)
from slicer_engine.schemas.engines.orca_slicer.input import (
    PrintOptions as OrcaPrintOptions,
)
from slicer_engine.schemas.engines.orca_slicer.options import (
    TransformOptions as OrcaTransformOptions,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.input import (
    PrintOptions as PrusaPrintOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.options import (
    TransformOptions as PrusaTransformOptions,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.fixture
def models(tmp_path: Path) -> tuple[Path, Path]:
    paths = (tmp_path / "first.stl", tmp_path / "second.stl")
    for path in paths:
        path.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((0, 0, 0), (8, 8, 8))
        )
    return paths


@pytest.mark.native_slicer
def test_prusa_fdm_validates_model_settings_without_slicing(
    models: tuple[Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = PrusaSlicer()
    assert engine.validate_model_configuration(models[0]).valid
    settings = PSFDMSliceSettings(
        output=tmp_path,
        options=PrusaPrintOptions(
            avoid_crossing_perimeters=True,
            avoid_crossing_curled_overhangs=True,
        ),
    )
    assert engine.validate_configuration(settings=settings).valid
    report = engine.validate_model_configuration(models[0], settings=settings)
    assert not report.valid
    assert any("crossing" in error.message.lower() for error in report.errors)
    assert "geometry" in report.skipped
    assert set(tmp_path.iterdir()) == set(models)

    too_tall = PSFDMSliceSettings(
        output=tmp_path, options=PrusaPrintOptions(max_print_height=5)
    )
    report = engine.validate_model_configuration(models[0], settings=too_tall)
    assert not report.valid
    assert any(
        "build volume" in error.message.lower() for error in report.errors
    )
    assert "model" in report.skipped

    no_space = PSFDMSliceSettings(
        output=tmp_path,
        options=PrusaPrintOptions(bed_shape=[(0, 0), (3, 0), (3, 3), (0, 3)]),
        transform_options=PrusaTransformOptions(merge=True),
    )
    report = engine.validate_model_configuration(models[0], settings=no_space)
    assert not report.valid
    assert any(error.setting == "build_volume" for error in report.errors)
    assert "model" in report.skipped

    monkeypatch.setattr(
        prusa,
        "run",
        Mock(side_effect=AssertionError("Unexpected model validation")),
    )
    invalid = PSFDMSliceSettings(
        output=tmp_path, options=PrusaPrintOptions(layer_height=0)
    )
    report = engine.validate_model_configuration(models[0], settings=invalid)
    assert not report.valid
    assert "model" in report.skipped


@pytest.mark.native_slicer
@pytest.mark.parametrize("technology", ["prusa", "orca"])
def test_nonprintable_objects_do_not_count_toward_build_volume(
    models: tuple[Path, Path],
    tmp_path: Path,
    technology: Literal["prusa", "orca"],
) -> None:
    models[1].write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((-4, -4, 0), (12, 12, 8))
    )
    if technology == "prusa":
        source = PrusaSlicer().export_project(
            *models, output_file_path=tmp_path / "source.3mf"
        )
    else:
        source = OrcaSlicer().export_project(
            *models, output_file_path=tmp_path / "source.3mf"
        )
    project = tmp_path / "nonprintable.3mf"
    namespace = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    ElementTree.register_namespace("", namespace)
    with ZipFile(source) as archive, ZipFile(project, "w") as output:
        for entry in archive.infolist():
            data = archive.read(entry)
            if entry.filename == "3D/3dmodel.model":
                root = ElementTree.fromstring(data)
                build = root.find(f"{{{namespace}}}build")
                assert build is not None and len(build) == 2
                build[1].set("printable", "0")
                data = ElementTree.tostring(
                    root, encoding="utf-8", xml_declaration=True
                )
            output.writestr(entry, data)
    shape: list[tuple[float, float]] = [(0, 0), (10, 0), (10, 10), (0, 10)]
    if technology == "prusa":
        settings = PSFDMSliceSettings(
            output=tmp_path,
            options=PrusaPrintOptions(bed_shape=shape, max_print_height=20),
        )
        engine = PrusaSlicer()
        assert engine.validate_build_volume(project, settings=settings).fits
        assert engine.validate_model_configuration(
            project, settings=settings
        ).valid
    else:
        settings_orca = OrcaSlicerBBLSliceSettings(
            options=OrcaPrintOptions(
                printable_area=shape, printable_height=20, bed_exclude_area=[]
            )
        )
        engine_orca = OrcaSlicer(
            slicer_settings=OrcaSlicerBBLSlicerSettings(
                printer="Bambu Lab X1 Carbon 0.4 nozzle"
            )
        )
        assert engine_orca.validate_build_volume(
            project, settings=settings_orca
        ).fits
        assert engine_orca.validate_model_configuration(
            project, settings=settings_orca
        ).valid


@pytest.mark.native_slicer
def test_prusa_sla_validates_support_settings_for_model(
    models: tuple[Path, Path], tmp_path: Path
) -> None:
    engine = PrusaSlicerSLA()
    assert engine.validate_model_configuration(models[0]).valid
    settings = PSSLASliceSettings(
        output=tmp_path,
        options=PrusaPrintOptions(
            supports_enable=True, pad_enable=False, support_object_elevation=0
        ),
    )
    assert engine.validate_configuration(settings=settings).valid
    report = engine.validate_model_configuration(models[0], settings=settings)
    assert not report.valid
    assert any("elevation" in error.message.lower() for error in report.errors)
    assert set(tmp_path.iterdir()) == set(models)

    too_tall = PSSLASliceSettings(
        output=tmp_path, options=PrusaPrintOptions(max_print_height=5)
    )
    report = engine.validate_model_configuration(models[0], settings=too_tall)
    assert not report.valid
    assert any(
        "build volume" in error.message.lower() for error in report.errors
    )
    assert "model" in report.skipped


@pytest.mark.native_slicer
@pytest.mark.parametrize("height", ["", "15..20;"])
def test_orca_collision_volumes_during_model_validation(
    models: tuple[Path, Path], height: str
) -> None:
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle"
        )
    )
    settings = OrcaSlicerBBLSliceSettings(
        options=OrcaPrintOptions(
            printable_area=[(0, 0), (40, 0), (40, 40), (0, 40)],
            printable_height=30,
            bed_exclude_area=[],
            bed_exclude_volumes=f"{height}0x0,40x0,40x40,0x40",
        )
    )
    report = engine.validate_model_configuration(models[0], settings=settings)
    assert not report.valid
    assert any(
        "build volume" in error.message.lower() for error in report.errors
    )


@pytest.mark.native_slicer
def test_orca_validates_multiple_models_without_slicing(
    models: tuple[Path, Path], tmp_path: Path
) -> None:
    default_report = OrcaSlicer().validate_model_configuration(models[0])
    assert not default_report.valid
    assert "model" in default_report.skipped
    engine = OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            printer="Bambu Lab X1 Carbon 0.4 nozzle"
        )
    )
    assert engine.validate_model_configuration(models[0]).valid
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path, options=OrcaPrintOptions(spiral_mode=True)
    )
    assert engine.validate_configuration(settings=settings).valid
    report = engine.validate_model_configuration(*models, settings=settings)
    assert not report.valid
    assert any("spiral" in error.message.lower() for error in report.errors)
    assert set(tmp_path.iterdir()) == set(models)

    excluded = OrcaSlicerBBLSliceSettings(
        options=OrcaPrintOptions(
            printable_area=[(0, 0), (40, 0), (40, 40), (0, 40)],
            printable_height=30,
            bed_exclude_area=[(0, 0), (40, 0), (40, 40), (0, 40)],
        )
    )
    report = engine.validate_model_configuration(models[0], settings=excluded)
    assert not report.valid
    assert any(
        "build volume" in error.message.lower() for error in report.errors
    )
    assert "model" in report.skipped

    no_space = OrcaSlicerBBLSliceSettings(
        options=OrcaPrintOptions(
            printable_area=[(0, 0), (3, 0), (3, 3), (0, 3)], bed_exclude_area=[]
        ),
        transform_options=OrcaTransformOptions(arrange=1),
    )
    report = engine.validate_model_configuration(models[0], settings=no_space)
    assert not report.valid
    assert any(error.setting == "build_volume" for error in report.errors)
    assert "model" in report.skipped

    invalid_matrix = OrcaSlicerBBLSliceSettings(
        options=OrcaPrintOptions(flush_volumes_matrix=[0.0, 1.0, 2.0])
    )
    report = engine.validate_model_configuration(
        models[0], settings=invalid_matrix
    )
    assert not report.valid
    assert any("matrix" in error.message.lower() for error in report.errors)
    assert "model" in report.skipped


@pytest.mark.native_slicer
def test_dragonfruit_validates_settings_and_models_without_slicing(
    models: tuple[Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        bindings,
        "estimate",
        Mock(side_effect=AssertionError("Unexpected estimate")),
    )
    monkeypatch.setattr(
        bindings, "slice", Mock(side_effect=AssertionError("Unexpected slice"))
    )
    engine = DragonfruitSlicer()
    assert engine.validate_configuration().valid
    report = engine.validate_model_configuration(*models)
    assert report.valid
    assert {"geometry", "supports", "max_print_height", "layer_count"}.issubset(
        report.skipped
    )

    settings = DragonfruitSliceSettings(
        estimate=EstimateSettings(build_width_mm=9, build_depth_mm=9)
    )
    report = engine.validate_model_configuration(models[0], settings=settings)
    assert not report.valid
    assert report.errors[0].setting == "build_volume"
    settings.estimate = EstimateSettings(
        build_width_mm=9, build_depth_mm=9, auto_supports=False
    )
    assert engine.validate_model_configuration(
        models[0], settings=settings
    ).valid
    settings.estimate = EstimateSettings(
        build_width_mm=15, build_depth_mm=15, auto_supports=False
    )
    assert not engine.validate_model_configuration(
        *models, settings=settings
    ).valid

    invalid = DragonfruitSlicer(
        slicer_settings=DragonfruitSlicerSettings(bottom_layer_count=2**32)
    )
    report = invalid.validate_configuration()
    assert not report.valid
    assert report.errors
    assert "model" in report.skipped
    assert not invalid.validate_model_configuration(models[0]).valid
