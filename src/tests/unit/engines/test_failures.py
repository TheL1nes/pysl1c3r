from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from slicer_engine import OrcaSlicer, PrusaSlicer
from slicer_engine.core import Export3MFError, ModelToSmallError
from slicer_engine.engines.base import BaseSlicer
from slicer_engine.engines.orca_slicer.model_info import OrcaSlicerModelInfo
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
)
from slicer_engine.schemas.engines.prusa_slicer import PSFDMSlicerSettings


@pytest.fixture(params=["prusa", "orca"])
def engine(request):
    if request.param == "prusa":
        return PrusaSlicer(
            slicer_settings=PSFDMSlicerSettings(slicer_path=Path("/bin/true"))
        )
    return OrcaSlicer(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            slicer_path=Path("/bin/true")
        )
    )


async def test_invalid_inputs_fail_before_slicing(
    engine, tmp_path, monkeypatch
):
    with pytest.raises(ValueError, match="Not provide files"):
        await engine.slice()
    with pytest.raises(FileExistsError, match="Not allowed"):
        await engine.slice(tmp_path / "model.txt")
    with pytest.raises(FileExistsError, match="Not exists"):
        await engine.slice(tmp_path / "missing.stl")
    model = tmp_path / "tiny.stl"
    model.touch()
    component = (
        engine._ps_slicer
        if isinstance(engine, PrusaSlicer)
        else engine._orca_slicer_slicer
    )
    assert isinstance(component, BaseSlicer)
    monkeypatch.setattr(
        component._model_validator.model_info,
        "info",
        AsyncMock(
            return_value=[SimpleNamespace(volume=0.01, filename=model.name)]
        ),
    )
    with pytest.raises(ModelToSmallError, match="small"):
        await engine.slice(model)


async def test_project_export_failure_keeps_diagnostics(
    engine, tmp_path, monkeypatch
):
    module = (
        "prusa_slicer.common"
        if isinstance(engine, PrusaSlicer)
        else "orca_slicer"
    )
    monkeypatch.setattr(
        f"slicer_engine.engines.{module}.project_exporter.run_exec",
        AsyncMock(return_value=(2, "", "export failed")),
    )
    model = tmp_path / "model.stl"
    model.touch()
    with pytest.raises(Export3MFError) as error:
        await engine.export_project(
            model, output_file_path=tmp_path / "out.3mf"
        )
    assert error.value.status_code == 2
    assert error.value.detail == "export failed"


@pytest.mark.parametrize(
    ("label", "multiple", "expected"),
    [
        ("model.st", True, "model.stl"),
        ("unknown", True, None),
        ("renamed", False, "model.stl"),
    ],
)
async def test_orca_matches_truncated_filenames(
    label, multiple, expected, tmp_path, monkeypatch
):
    files = [tmp_path / "model.stl"]
    if multiple:
        files.append(tmp_path / "second.stl")
    for file in files:
        file.touch()
    stdout = f"""repair warning
[{label}]
size_x = 1.0
size_y = 1.0
size_z = 1.0
min_x = 0.0
min_y = 0.0
min_z = 0.0
max_x = 1.0
max_y = 1.0
max_z = 1.0
number_of_facets = 12
manifold = yes
number_of_parts = 1
volume = 1.0
"""
    monkeypatch.setattr(
        "slicer_engine.engines.orca_slicer.model_info.run_exec",
        AsyncMock(return_value=(0, stdout, "")),
    )
    reader = OrcaSlicerModelInfo(
        slicer_settings=OrcaSlicerBBLSlicerSettings(
            slicer_path=Path("/bin/true")
        )
    )
    if expected is None:
        with pytest.raises(ValueError, match="not found"):
            await reader.info(*files)
    else:
        (info,) = await reader.info(*files)
        assert info.file_path == tmp_path / expected
        assert info.volume == 1
        assert info.warnings == "repair warning"
