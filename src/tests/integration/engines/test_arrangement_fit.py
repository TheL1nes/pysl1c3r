import struct
from pathlib import Path

import pytest

from slicer_engine import OrcaSlicer, PrusaSlicer, PrusaSlicerSLA
from slicer_engine.core import BuildPlateExceededError
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer import OrcaSlicerBBLSliceSettings
from slicer_engine.schemas.engines.orca_slicer.input import (
    PrintOptions as OrcaOptions,
)
from slicer_engine.schemas.engines.orca_slicer.options import (
    TransformOptions as OrcaTransforms,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.input import (
    PrintOptions as PrusaOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.options import (
    TransformOptions as PrusaTransforms,
)
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []

Slicer = PrusaSlicer | PrusaSlicerSLA | OrcaSlicer


def run_on_bed(
    engine: Slicer,
    files: tuple[Path, ...],
    size: float,
    output: Path,
    *,
    export: bool = False,
) -> PrintEstimate | None:
    bed = [(0, 0), (size, 0), (size, size), (0, size)]
    if isinstance(engine, PrusaSlicer):
        settings = PSFDMSliceSettings(
            output=output,
            options=PrusaOptions(bed_shape=bed, skirts=0),
            transform_options=PrusaTransforms(merge=True),
        )
        if export:
            engine.slice(*files, settings=settings)
            return None
        return engine.estimate(*files, settings=settings)
    if isinstance(engine, PrusaSlicerSLA):
        sla_settings = PSSLASliceSettings(
            output=output,
            options=PrusaOptions(
                bed_shape=bed, supports_enable=False, pad_enable=False
            ),
            transform_options=PrusaTransforms(merge=True),
        )
        if export:
            engine.slice(*files, settings=sla_settings)
            return None
        return engine.estimate(*files, settings=sla_settings)
    orca_settings = OrcaSlicerBBLSliceSettings(
        outputdir=output,
        options=OrcaOptions(
            printable_area=bed, bed_exclude_area=[], skirt_loops=0
        ),
        transform_options=OrcaTransforms(arrange=1),
    )
    if export:
        engine.slice(*files, settings=orca_settings)
        return None
    return engine.estimate(*files, settings=orca_settings)


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "engine_type", [PrusaSlicer, PrusaSlicerSLA, OrcaSlicer]
)
def test_arrangement_rejects_virtual_plates(
    engine_type: type[Slicer], tmp_path: Path
):
    files = (tmp_path / "first.stl", tmp_path / "second.stl")
    content = (
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 2))
    )
    for file in files:
        file.write_bytes(content)
    engine = engine_type()
    single = run_on_bed(engine, files[:1], 15, tmp_path)
    with pytest.raises(BuildPlateExceededError) as error:
        run_on_bed(engine, files, 15, tmp_path)
    assert error.value.__cause__ is not None
    with pytest.raises(BuildPlateExceededError):
        run_on_bed(engine, files, 15, tmp_path, export=True)
    assert sorted(file.name for file in tmp_path.iterdir()) == [
        "first.stl",
        "second.stl",
    ]
    both = run_on_bed(engine, files, 40, tmp_path)
    assert single is not None and both is not None
    assert both.model_material_g == pytest.approx(
        2 * single.model_material_g, rel=1e-4
    )
    assert all(file.read_bytes() == content for file in files)
    oversized = tmp_path / "oversized.stl"
    oversized.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((0, 0, 0), (20, 20, 2))
    )
    with pytest.raises(BuildPlateExceededError):
        run_on_bed(engine, (oversized,), 15, tmp_path)


@pytest.mark.native_slicer
@pytest.mark.parametrize("engine_type", [PrusaSlicer, PrusaSlicerSLA])
def test_prusa_arrangement_rejects_excessive_height(
    engine_type: type[PrusaSlicer] | type[PrusaSlicerSLA], tmp_path: Path
):
    model = tmp_path / "tall.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 20))
    )
    bed: list[tuple[float, float]] = [(0, 0), (40, 0), (40, 40), (0, 40)]
    options = PrusaOptions(bed_shape=bed, max_print_height=10)
    engine = engine_type()
    with pytest.raises(BuildPlateExceededError):
        if isinstance(engine, PrusaSlicer):
            engine.estimate(
                model,
                settings=PSFDMSliceSettings(
                    output=tmp_path,
                    options=options,
                    transform_options=PrusaTransforms(merge=True),
                ),
            )
        else:
            engine.estimate(
                model,
                settings=PSSLASliceSettings(
                    output=tmp_path,
                    options=options,
                    transform_options=PrusaTransforms(merge=True),
                ),
            )


@pytest.mark.native_slicer
def test_orca_arrangement_rejects_excessive_height(tmp_path: Path):
    model = tmp_path / "tall.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 20))
    )
    original = model.read_bytes()
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        options=OrcaOptions(
            printable_area=[(0, 0), (40, 0), (40, 40), (0, 40)],
            printable_height=10,
            bed_exclude_area=[],
            skirt_loops=0,
        ),
        transform_options=OrcaTransforms(arrange=1),
    )
    engine = OrcaSlicer()
    with pytest.raises(BuildPlateExceededError, match=r"tall\.stl"):
        engine.estimate(model, settings=settings)
    with pytest.raises(BuildPlateExceededError):
        engine.slice(model, settings=settings)
    assert model.read_bytes() == original
    assert list(tmp_path.iterdir()) == [model]
    assert settings.options is not None
    settings.options.printable_height = 30
    assert engine.estimate(model, settings=settings).model_material_g > 0


@pytest.mark.native_slicer
def test_orca_arrangement_rotates_only_when_enabled(tmp_path: Path):
    model = tmp_path / "rectangle.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (30, 8, 2))
    )
    settings = OrcaSlicerBBLSliceSettings(
        outputdir=tmp_path,
        options=OrcaOptions(
            printable_area=[(0, 0), (20, 0), (20, 40), (0, 40)],
            bed_exclude_area=[],
            skirt_loops=0,
        ),
        transform_options=OrcaTransforms(arrange=1),
    )
    engine = OrcaSlicer()
    with pytest.raises(BuildPlateExceededError):
        engine.estimate(model, settings=settings)
    assert settings.transform_options is not None
    settings.transform_options.allow_rotations = True
    estimate = engine.estimate(model, settings=settings)
    assert estimate.model_material_g > 0


@pytest.mark.native_slicer
@pytest.mark.parametrize(
    "engine_type", [PrusaSlicer, PrusaSlicerSLA, OrcaSlicer]
)
def test_arrangement_names_object_that_does_not_fit(
    engine_type: type[Slicer], tmp_path: Path
):
    small = tmp_path / "small.stl"
    oversized = tmp_path / "oversized.stl"
    for path, width in ((small, 8), (oversized, 50)):
        path.write_bytes(
            bytes(80)
            + struct.pack("<I", 12)
            + box_triangles((0, 0, 0), (width, 8, 2))
        )
    originals = [path.read_bytes() for path in (small, oversized)]
    with pytest.raises(BuildPlateExceededError, match=r"oversized\.stl"):
        run_on_bed(engine_type(), (small, oversized), 40, tmp_path)
    assert [path.read_bytes() for path in (small, oversized)] == originals
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "oversized.stl",
        "small.stl",
    ]
