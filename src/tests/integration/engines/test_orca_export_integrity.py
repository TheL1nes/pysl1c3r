import os
import struct
import subprocess
import sys
from pathlib import Path
from typing import Literal
from zipfile import ZIP_STORED, ZipFile

import pytest

from slicer_engine import OrcaSlicer
from slicer_engine.core import Export3MFError
from slicer_engine.engines.orca_slicer import orca
from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.parametrize(
    "fault",
    ["empty_config", "bad_checksum", "invalid_xml", "not_zip", "empty_model"],
)
def test_failed_orca_export_preserves_existing_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fault: Literal[
        "empty_config", "bad_checksum", "invalid_xml", "not_zip", "empty_model"
    ],
) -> None:
    model = tmp_path / "input.stl"
    model.write_bytes(b"input")
    output = tmp_path / "project.3mf"
    output.write_bytes(b"existing project")

    def export_broken_project(files: list[str], output_path: str) -> None:
        destination = Path(output_path)
        if fault == "not_zip":
            destination.write_bytes(b"not a zip")
            return
        model_data = (
            b'<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
            b'<metadata name="note">unique-marker</metadata></model>'
        )
        if fault == "invalid_xml":
            model_data = b"<model"
        if fault == "empty_model":
            model_data = b'<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>'
        with ZipFile(destination, "w", compression=ZIP_STORED) as archive:
            archive.writestr("3D/3dmodel.model", model_data)
            archive.writestr(
                "Metadata/project_settings.config",
                b"" if fault == "empty_config" else b"{}",
            )
        if fault == "bad_checksum":
            data = destination.read_bytes().replace(
                b"unique-marker", b"broken-marker", 1
            )
            destination.write_bytes(data)

    monkeypatch.setattr(orca, "export_project", export_broken_project)
    with pytest.raises(Export3MFError):
        OrcaSlicer().export_project(model, output_file_path=output)
    assert output.read_bytes() == b"existing project"
    assert set(tmp_path.iterdir()) == {model, output}


@pytest.mark.native_slicer
@pytest.mark.skipif(
    os.geteuid() == 0, reason="Root can write to a read-only directory"
)
def test_native_export_preserves_destination_when_temp_storage_is_unwritable(
    tmp_path: Path,
) -> None:
    model = tmp_path / "input.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    output = tmp_path / "project.3mf"
    output.write_bytes(b"existing project")
    blocked = tmp_path / "unwritable"
    blocked.mkdir(mode=0o500)
    code = """\
import sys
from pathlib import Path
from slicer_engine import OrcaSlicer
from slicer_engine.core import Export3MFError
try:
    OrcaSlicer().export_project(Path(sys.argv[1]), output_file_path=Path(sys.argv[2]))
except Export3MFError:
    pass
else:
    raise SystemExit("Expected an export error")
"""
    env = os.environ.copy()
    env["TMPDIR"] = str(blocked)
    result = subprocess.run(
        [sys.executable, "-c", code, str(model), str(output)],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert output.read_bytes() == b"existing project"
