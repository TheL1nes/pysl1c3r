from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine.schemas.engines.project_3mf import Project3MFSource
from slicer_engine.utils.project_3mf import inspect_3mf_structure

__all__: list[str] = []

FIXTURES = Path(__file__).parents[2] / "test_data" / "models" / "three_mf"
MODEL = (
    '<model xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"/>'
)


def test_slicer_projects_without_saved_estimates():
    prusa = inspect_3mf_structure(FIXTURES / "prusa-fdm-roundtrip.3mf")
    bambu = inspect_3mf_structure(FIXTURES / "bambu-auto-pa-line-dual.3mf")
    assert prusa.saved_estimates is None
    assert bambu.saved_estimates == []


def test_saved_estimates_keep_plate_and_material_attribution(tmp_path):
    path = tmp_path / "sliced.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr(
            "Metadata/slice_info.config",
            '<config><plate><metadata value="ignored"/><metadata key="index" value="1"/>'
            '<metadata key="prediction" value="3700"/>'
            '<metadata key="weight" value="32.5"/>'
            '<filament id="1" used_m="4.2" used_g="13.5"/>'
            '<filament id="2" used_m="" used_g="19"/>'
            '</plate><plate><metadata key="index" value="2"/>'
            '<metadata key="prediction" value="0"/>'
            '<filament id="1" used_m="0" used_g="0"/>'
            "</plate></config>",
        )
    estimates = inspect_3mf_structure(path).saved_estimates
    assert estimates is not None
    first, second = estimates
    assert first.source == Project3MFSource.BAMBU_COMPATIBLE
    assert (first.plate_id, first.estimated_print_time, first.material_g) == (
        1,
        3700,
        32.5,
    )
    assert [
        (item.slot, item.length_m, item.material_g) for item in first.materials
    ] == [
        (1, 4.2, 13.5),
        (2, None, 19),
    ]
    assert (
        second.plate_id,
        second.estimated_print_time,
        second.material_g,
    ) == (2, 0, None)
    assert second.materials[0].material_g == 0


@pytest.mark.parametrize(
    ("content", "error"),
    [
        (
            '<config><plate><metadata key="index" value="1"/></plate><plate><metadata key="index" value="1"/></plate></config>',
            "Duplicate 3MF slice plate",
        ),
        (
            '<config><plate><metadata key="index" value="1"/><metadata key="prediction" value="-1"/></plate></config>',
            "greater than or equal to 0",
        ),
        (
            '<config><plate><metadata key="index" value="1"/><metadata key="weight" value="3"/><metadata key="weight" value="9"/></plate></config>',
            "Duplicate 3MF slice metadata key: weight",
        ),
        ('<config><plate><filament id="1"/></plate></config>', "plate_id"),
    ],
)
def test_invalid_saved_estimates_are_rejected(tmp_path, content, error):
    path = tmp_path / "invalid.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr("Metadata/slice_info.config", content)
    with pytest.raises(ValueError, match=error):
        inspect_3mf_structure(path)


def test_slice_information_size_limit(tmp_path, monkeypatch):
    path = tmp_path / "large.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr("Metadata/slice_info.config", "<config/>")
    monkeypatch.setattr(
        "slicer_engine.utils.project_3mf_estimate.SLICE_INFO_SIZE_LIMIT", 1
    )
    with pytest.raises(
        ValueError, match="slice information exceeds size limit"
    ):
        inspect_3mf_structure(path)
