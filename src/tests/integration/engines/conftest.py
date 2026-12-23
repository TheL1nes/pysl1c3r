import struct
from pathlib import Path

import pytest

from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFCreate,
    Project3MFCreateObject,
    Project3MFCreatePart,
    Project3MFCreatePlate,
)
from tests.fixtures.meshes import box_triangles

__all__ = ["model", "project"]


@pytest.fixture
def model(tmp_path: Path) -> Path:
    path = tmp_path / "model.stl"
    path.write_bytes(
        bytes(80) + struct.pack("<I", 12) + box_triangles((0, 0, 0), (5, 5, 5))
    )
    return path


@pytest.fixture
def project(model: Path) -> Project3MFCreate:
    return Project3MFCreate(
        plates=[
            Project3MFCreatePlate(
                plate_id=1,
                objects=[
                    Project3MFCreateObject(
                        parts=[Project3MFCreatePart(file_path=model)]
                    )
                ],
            )
        ]
    )
