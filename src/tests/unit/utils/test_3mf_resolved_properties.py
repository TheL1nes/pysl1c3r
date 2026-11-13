from pathlib import Path
from zipfile import ZipFile

from slicer_engine.schemas.engines.project_3mf import (
    Project3MFPropertyKind,
    Project3MFPropertyStatus,
)
from slicer_engine.utils.project_3mf import inspect_3mf_structure
from slicer_engine.utils.project_3mf_resolved import (
    iter_3mf_resolved_triangle_properties,
)

__all__: list[str] = []

CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MATERIAL = "http://schemas.microsoft.com/3dmanufacturing/material/2015/02"
MODEL_PATH = "3D/3dmodel.model"


def test_resolves_defaults_gradients_and_distinct_color_sources(tmp_path: Path):
    path = tmp_path / "properties.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL_PATH,
            f'<model xmlns="{CORE}" xmlns:m="{MATERIAL}"><resources>'
            '<basematerials id="5"><base name="A" displaycolor="#112233"/>'
            '<base name="B" displaycolor="#445566"/></basematerials>'
            '<m:colorgroup id="6"><m:color color="#AA0000"/>'
            '<m:color color="#00BB00"/><m:color color="#0000CC"/></m:colorgroup>'
            '<object id="1" pid="5" pindex="1"><mesh><triangles>'
            '<triangle v1="0" v2="1" v3="2"/>'
            '<triangle v1="0" v2="1" v3="2" p1="0" p2="1"/>'
            '<triangle v1="0" v2="1" v3="2" p1="0" p2="1" p3="0"/>'
            '<triangle v1="0" v2="1" v3="2" pid="6" p1="0" p2="1" p3="2"/>'
            '<triangle v1="0" v2="1" v3="2" pid="6" p1="9"/>'
            '<triangle v1="0" v2="1" v3="2" pid="99" p1="0"/>'
            "</triangles></mesh></object>"
            '<object id="7"><mesh><triangles><triangle v1="0" v2="1" v3="2"/>'
            '<triangle v1="0" v2="1" v3="2" p1="0"/></triangles></mesh></object>'
            '<object id="8" pid="5"><mesh><triangles><triangle v1="0" v2="1" v3="2"/>'
            "</triangles></mesh></object></resources>"
            '<build><item objectid="1"/><item objectid="7"/><item objectid="8"/>'
            "</build></model>",
        )
    project = inspect_3mf_structure(path)
    values = list(iter_3mf_resolved_triangle_properties(project, MODEL_PATH))
    assert len(values) == 9
    (
        inherited,
        partial,
        invalid_gradient,
        color,
        invalid_index,
        unknown,
        absent,
        missing_group,
        missing_index,
    ) = values
    assert inherited.status == Project3MFPropertyStatus.RESOLVED
    assert inherited.kind == Project3MFPropertyKind.BASE_MATERIAL
    assert inherited.property_indices == (1, 1, 1)
    assert inherited.material_names == ("B", "B", "B")
    assert inherited.display_colors == ("#445566",) * 3
    assert inherited.model_colors == (None, None, None)
    assert partial.property_indices == (0, 0, 0)
    assert partial.material_names == ("A",) * 3
    assert (
        invalid_gradient.status
        == Project3MFPropertyStatus.INVALID_BASE_GRADIENT
    )
    assert color.kind == Project3MFPropertyKind.COLOR
    assert color.model_colors == ("#AA0000", "#00BB00", "#0000CC")
    assert color.display_colors == (None, None, None)
    assert color.status == Project3MFPropertyStatus.RESOLVED
    assert invalid_index.status == Project3MFPropertyStatus.INVALID_INDEX
    assert unknown.status == Project3MFPropertyStatus.UNKNOWN_GROUP
    assert absent.status == Project3MFPropertyStatus.NO_PROPERTY
    assert missing_group.status == Project3MFPropertyStatus.MISSING_GROUP
    assert missing_index.status == Project3MFPropertyStatus.MISSING_INDEX


def test_invalid_base_material_index_is_reported(tmp_path: Path):
    path = tmp_path / "invalid-index.3mf"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            MODEL_PATH,
            f'<model xmlns="{CORE}"><resources><basematerials id="2">'
            '<base name="A" displaycolor="#FFFFFF"/></basematerials>'
            '<object id="1" pid="2" pindex="2"><mesh><triangles>'
            '<triangle v1="0" v2="1" v3="2"/></triangles></mesh></object>'
            '</resources><build><item objectid="1"/></build></model>',
        )
    project = inspect_3mf_structure(path)
    result = next(iter_3mf_resolved_triangle_properties(project, MODEL_PATH))
    assert result.status == Project3MFPropertyStatus.INVALID_INDEX
    assert result.kind == Project3MFPropertyKind.BASE_MATERIAL
    assert result.material_names == (None, None, None)


def test_prusa_project_without_standard_face_properties():
    path = (
        Path(__file__).parents[2]
        / "test_data"
        / "models"
        / "three_mf"
        / "prusa-fdm-roundtrip.3mf"
    )
    project = inspect_3mf_structure(path)
    values = list(
        iter_3mf_resolved_triangle_properties(project, project.root_model_path)
    )
    assert len(values) == 72
    assert all(
        value.status == Project3MFPropertyStatus.NO_PROPERTY for value in values
    )
