import json
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from tests.fixtures.meshes import box_triangles

__all__: list[str] = []


@pytest.mark.native_slicer
def test_benchmark_records_recovery_and_platform(tmp_path: Path) -> None:
    model = tmp_path / "box.stl"
    model.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (8, 8, 5))
    )
    root = Path(__file__).resolve().parents[3]
    if not (root / "scripts/benchmark_runtime.py").is_file():
        root = root.parent
    output = tmp_path / "measurements.jsonl"
    result = subprocess.run(
        [
            sys.executable,
            str(root / "scripts/benchmark_runtime.py"),
            "--engine",
            "prusa-fdm",
            "--repeat",
            "1",
            "--build-label",
            "test-build",
            "--output",
            str(output),
            str(model),
            str(tmp_path / "missing.stl"),
            str(model),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1, result.stderr
    assert output.is_file(), result.stderr
    records = [json.loads(line) for line in output.read_text().splitlines()]
    assert len(records) == 3
    assert [record["cold"] for record in records] == [True, False, False]
    assert [record["error"] is None for record in records] == [
        True,
        False,
        True,
    ]
    assert records[0]["estimate"] == records[2]["estimate"]
    assert all(record["build_label"] == "test-build" for record in records)
    assert all(
        record["platform"] and record["architecture"] for record in records
    )
    assert all(record["python_version"] for record in records)
    assert records[0]["process_age_s"] <= records[2]["process_age_s"]
    assert records[0]["peak_rss_mib"] <= records[2]["peak_rss_mib"]
    original = output.read_bytes()
    repeated = subprocess.run(
        result.args, capture_output=True, text=True, check=False
    )
    assert repeated.returncode != 0
    assert "FileExistsError" in repeated.stderr
    assert output.read_bytes() == original
