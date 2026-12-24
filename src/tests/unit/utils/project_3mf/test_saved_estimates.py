from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from pysl1c3r.schemas.engines.project_3mf import (
    Project3MFSavedEstimate,
    Project3MFSavedMaterial,
    Project3MFSource,
)
from pysl1c3r.utils.project_3mf import (
    inspect_3mf_structure,
    write_saved_estimates,
)

__all__: list[str] = []

FIXTURES = Path(__file__).parents[3] / "test_data" / "models" / "three_mf"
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
            '<config><plate><metadata key="index" value="1"/>'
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
        ('<config><plate><filament id="1"/></plate></config>', "plate_id"),
        ("<invalid/>", "Invalid 3MF slice information"),
    ],
)
def test_invalid_saved_estimates_are_rejected(tmp_path, content, error):
    path = tmp_path / "invalid.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr("Metadata/slice_info.config", content)
    with pytest.raises(ValueError, match=error):
        inspect_3mf_structure(path)
    output = tmp_path / "output.3mf"
    with pytest.raises(ValueError, match=error):
        write_saved_estimates(
            path, [Project3MFSavedEstimate(plate_id=1)], output_file_path=output
        )
    assert not output.exists()


@pytest.mark.parametrize("key", ["index", "prediction", "weight"])
def test_duplicate_estimate_metadata_is_rejected(
    tmp_path: Path, key: str
) -> None:
    # given
    source = tmp_path / "duplicate.3mf"
    output = tmp_path / "output.3mf"
    index = '<metadata key="index" value="1"/>' if key != "index" else ""
    with ZipFile(source, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr(
            "Metadata/slice_info.config",
            f"<config><plate>{index}"
            f'<metadata key="{key}" value="1"/>'
            f'<metadata key="{key}" value="2"/>'
            "</plate></config>",
        )

    # when and then
    with pytest.raises(
        ValueError, match=f"Duplicate 3MF slice metadata: {key}"
    ):
        inspect_3mf_structure(source)
    with pytest.raises(
        ValueError, match=f"Duplicate 3MF slice metadata: {key}"
    ):
        write_saved_estimates(
            source,
            [Project3MFSavedEstimate(plate_id=1)],
            output_file_path=output,
        )
    assert not output.exists()


def test_slice_information_size_limit(tmp_path, monkeypatch):
    path = tmp_path / "large.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr("Metadata/slice_info.config", "<config/>")
    monkeypatch.setattr(
        "pysl1c3r.utils.project_3mf.estimate.SLICE_INFO_SIZE_LIMIT", 1
    )
    with pytest.raises(
        ValueError, match="slice information exceeds size limit"
    ):
        inspect_3mf_structure(path)


def test_write_saved_estimates_preserves_other_metadata(tmp_path: Path) -> None:
    source = tmp_path / "source.3mf"
    with ZipFile(source, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr(
            "Metadata/slice_info.config",
            '<config><plate><metadata key="index" value="1"/>'
            '<metadata key="prediction" value="3700"/>'
            '<metadata key="weight" value="32.5"/>'
            '<metadata key="other" value="keep"/>'
            '<filament id="1" used_m="4.2" used_g="13.5" color="red"/>'
            '</plate><plate><metadata key="index" value="2"/></plate></config>',
        )
    values = [
        Project3MFSavedEstimate(
            plate_id=1,
            estimated_print_time=123,
            materials=[
                Project3MFSavedMaterial(slot=1, material_g=6),
                Project3MFSavedMaterial(slot=2, length_m=2),
            ],
        )
    ]
    output = tmp_path / "updated.3mf"
    assert (
        write_saved_estimates(source, values, output_file_path=output) == output
    )
    estimates = inspect_3mf_structure(output).saved_estimates
    assert estimates is not None
    assert estimates[0].estimated_print_time == 123
    assert estimates[0].material_g == 32.5
    assert [
        (item.slot, item.length_m, item.material_g)
        for item in estimates[0].materials
    ] == [(1, 4.2, 6), (2, 2, None)]
    assert estimates[1].plate_id == 2
    with ZipFile(output) as archive:
        assert archive.read("3D/3dmodel.model").decode() == MODEL
        root = ElementTree.fromstring(
            archive.read("Metadata/slice_info.config")
        )
        plate = root.find("plate")
        assert plate is not None
        metadata = plate.find("metadata[@key='other']")
        filament = plate.find("filament[@id='1']")
        assert metadata is not None and metadata.get("value") == "keep"
        assert filament is not None and filament.get("color") == "red"
    with pytest.raises(FileExistsError):
        write_saved_estimates(source, values, output_file_path=output)

    removed = tmp_path / "removed.3mf"
    write_saved_estimates(
        source,
        [
            Project3MFSavedEstimate(
                plate_id=1,
                material_g=None,
                materials=[Project3MFSavedMaterial(slot=1, length_m=None)],
            )
        ],
        output_file_path=removed,
    )
    estimates = inspect_3mf_structure(removed).saved_estimates
    assert estimates is not None
    assert estimates[0].estimated_print_time == 3700
    assert estimates[0].material_g is None
    assert estimates[0].materials[0].length_m is None
    assert estimates[0].materials[0].material_g == 13.5


def test_write_saved_estimates_rejects_invalid_input(tmp_path: Path) -> None:
    source = tmp_path / "source.3mf"
    with ZipFile(source, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr(
            "Metadata/slice_info.config",
            '<config><plate><metadata key="index" value="1"/></plate></config>',
        )
    output = tmp_path / "updated.3mf"
    item = Project3MFSavedEstimate(plate_id=1)
    with pytest.raises(ValueError, match="Output must be"):
        write_saved_estimates(
            source, [item], output_file_path=tmp_path / "bad.zip"
        )
    with pytest.raises(ValueError, match="supports Orca and Bambu"):
        write_saved_estimates(
            source,
            [
                Project3MFSavedEstimate(
                    plate_id=1, source=Project3MFSource.PRUSA
                )
            ],
            output_file_path=output,
        )
    with pytest.raises(ValueError, match="Duplicate 3MF"):
        write_saved_estimates(source, [item, item], output_file_path=output)
    with pytest.raises(ValueError, match="Duplicate 3MF filament slot"):
        write_saved_estimates(
            source,
            [
                Project3MFSavedEstimate(
                    plate_id=1,
                    materials=[
                        Project3MFSavedMaterial(slot=1, material_g=1),
                        Project3MFSavedMaterial(slot=1, material_g=2),
                    ],
                )
            ],
            output_file_path=output,
        )
    with pytest.raises(ValueError, match="plate not found"):
        write_saved_estimates(
            source,
            [Project3MFSavedEstimate(plate_id=2)],
            output_file_path=output,
        )
    empty = tmp_path / "empty.3mf"
    with ZipFile(empty, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
    with pytest.raises(ValueError, match="no slice information"):
        write_saved_estimates(empty, [item], output_file_path=output)
    duplicate = tmp_path / "duplicate.3mf"
    with ZipFile(duplicate, "w") as archive:
        archive.writestr("3D/3dmodel.model", MODEL)
        archive.writestr(
            "Metadata/slice_info.config",
            '<config><plate><metadata key="index" value="1"/>'
            '<filament id="1"/><filament id="1"/></plate></config>',
        )
    with pytest.raises(ValueError, match="Duplicate 3MF filament slot"):
        inspect_3mf_structure(duplicate)
    with pytest.raises(ValueError, match="Duplicate 3MF filament slot"):
        write_saved_estimates(duplicate, [item], output_file_path=output)
    assert not output.exists()
