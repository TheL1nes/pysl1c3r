import struct
from math import pi
from pathlib import Path
from zipfile import ZipFile

import pytest

from slicer_engine import DragonfruitSlicer
from slicer_engine.core import DragonfruitSlicerError
from slicer_engine.schemas.engines.dragonfruit import (
    DragonfruitEstimateSettings,
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
)
from slicer_engine.utils import get_dragonfruit_slicer
from tests.fixtures.meshes import arch_triangles, box_triangles

pytestmark = pytest.mark.dragonfruit


@pytest.fixture
def estimate_settings() -> DragonfruitEstimateSettings:
    return DragonfruitEstimateSettings(
        material_density_g_ml=1.1,
        exposure_time_s=2,
        bottom_exposure_time_s=30,
        bottom_layer_count=2,
        lift_distance_mm=5,
        lift_speed_mm_min=60,
        retract_speed_mm_min=120,
        layer_height_mm=0.2,
        build_width_mm=20,
        build_depth_mm=20,
    )


@pytest.fixture
def cube(tmp_path: Path) -> Path:
    path = tmp_path / "4 mm cube with spaces.stl"
    path.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((-2, -2, 0), (2, 2, 2))
    )
    return path


@pytest.mark.parametrize(
    ("supports", "layers", "seconds"), [(True, 35, 414.75), (False, 10, 158.5)]
)
async def test_appimage_estimate_material_and_time(
    cube: Path,
    estimate_settings: DragonfruitEstimateSettings,
    supports: bool,
    layers: int,
    seconds: float,
):
    result = await DragonfruitSlicer().estimate(
        cube,
        settings=estimate_settings.model_copy(
            update={
                "auto_supports": supports,
                "wait_before_exposure_s": 0.25,
                "wait_after_exposure_s": 0.5,
            }
        ),
    )
    assert result.material_ml is not None
    assert result.model_material_ml is not None
    assert result.support_material_ml is not None
    assert result.model_material_ml == pytest.approx(0.032)
    assert (result.support_count > 0) == supports
    assert (result.support_material_ml > 0) == supports
    assert result.material_ml == pytest.approx(
        result.model_material_ml + result.support_material_ml
    )
    assert result.material_g == pytest.approx(result.material_ml * 1.1)
    assert result.model_material_g == pytest.approx(
        result.model_material_ml * 1.1
    )
    assert result.support_material_g == pytest.approx(
        result.support_material_ml * 1.1
    )
    assert result.layers == layers
    assert result.estimated_print_time.total_seconds() == pytest.approx(seconds)
    assert list(cube.parent.iterdir()) == [cube]


async def test_estimate_will_not_overwrite_input(
    cube: Path, estimate_settings: DragonfruitEstimateSettings
):
    original = cube.read_bytes()
    other = cube.with_name("other.stl")
    other.write_bytes(original)
    with pytest.raises(ValueError, match="differ"):
        await DragonfruitSlicer().estimate(
            other, cube, settings=estimate_settings, output_mesh=cube
        )
    assert cube.read_bytes() == original


async def test_appimage_default_profile_and_per_call_overrides(cube: Path):
    default = await DragonfruitSlicer().estimate(cube)
    assert default.material_ml is not None
    assert default.layers == 140
    assert default.estimated_print_time.total_seconds() == pytest.approx(1653.5)
    assert default.material_g == pytest.approx(default.material_ml * 1.1)

    profile = DragonfruitEstimateSettings(
        auto_supports=False, layer_height_mm=0.2, material_density_g_ml=1.2
    )
    engine = DragonfruitSlicer(
        slicer_settings=DragonfruitSlicerSettings(
            slicer_path=get_dragonfruit_slicer(), estimate_settings=profile
        )
    )
    baseline = await engine.estimate(cube)
    override = DragonfruitEstimateSettings(exposure_time_s=3.5)
    changed = await engine.estimate(cube, settings=override)
    assert baseline.layers == changed.layers == 10
    assert baseline.support_material_g == changed.support_material_g == 0
    assert baseline.material_g == changed.material_g == pytest.approx(0.0384)
    assert (
        changed.estimated_print_time - baseline.estimated_print_time
    ).total_seconds() == pytest.approx(5)
    assert profile.exposure_time_s == 2.5
    assert override.model_fields_set == {"exposure_time_s"}


async def test_appimage_multiple_inputs_share_one_plate(
    cube: Path, estimate_settings: DragonfruitEstimateSettings
):
    data = cube.read_bytes()
    positions = cube.with_name("second model.BIN")
    positions.write_bytes(
        b"".join(data[i + 12 : i + 48] for i in range(84, len(data), 50))
    )
    settings = estimate_settings.model_copy(
        update={"build_width_mm": 16, "build_depth_mm": 16}
    )
    engine = DragonfruitSlicer()
    single = await engine.estimate(cube, settings=settings)
    assert single.model_material_ml is not None
    output = cube.with_name("plate.stl")
    plate = await engine.estimate(
        cube, positions, cube, settings=settings, output_mesh=output
    )
    assert plate.model_material_ml == pytest.approx(
        3 * single.model_material_ml
    )
    assert plate.layers == single.layers
    assert plate.estimated_print_time == single.estimated_print_time
    assert plate.support_count >= 3
    (info,) = await engine.info(output)
    assert info.size_x <= 16
    assert info.size_y <= 16
    assert info.min_z == 0
    assert info.volume / 1000 == pytest.approx(plate.material_ml, rel=0.005)
    with pytest.raises(DragonfruitSlicerError, match="fit"):
        await engine.estimate(
            cube,
            positions,
            cube,
            settings=settings.model_copy(update={"build_depth_mm": 10}),
        )


async def test_appimage_estimate_exports_closed_geometry(
    cube: Path, estimate_settings: DragonfruitEstimateSettings
):
    engine = DragonfruitSlicer()
    mesh = cube.parent / "prepared.stl"
    result = await engine.estimate(
        cube, settings=estimate_settings, output_mesh=mesh
    )
    (info,) = await engine.info(mesh)
    # Circular sections use 32 sides in the exported triangle mesh.
    assert info.volume / 1000 == pytest.approx(result.material_ml, rel=0.005)
    exported = await engine.estimate(
        mesh,
        settings=estimate_settings.model_copy(update={"auto_supports": False}),
    )
    # Estimation welds coordinates at the island rasterizer's 1e-5 mm precision.
    assert exported.material_ml == pytest.approx(info.volume / 1000, rel=1e-5)
    sliced = await engine.slice(
        mesh,
        settings=DragonfruitSliceSettings(
            output=cube.parent / "prepared.nanodlp",
            layer_height=0.2,
            source_width_px=64,
            source_height_px=64,
            build_width_mm=20,
            build_depth_mm=20,
        ),
    )
    assert sliced.layers == result.layers
    with ZipFile(sliced.output_file) as archive:
        assert archive.testzip() is None
        assert (
            len(
                [
                    name
                    for name in archive.namelist()
                    if name.endswith(".png") and name[:-4].isdigit()
                ]
            )
            == result.layers
        )


async def test_appimage_estimate_raw_positions(
    cube: Path, estimate_settings: DragonfruitEstimateSettings
):
    raw = cube.read_bytes()
    positions = cube.parent / "positions.bin"
    positions.write_bytes(
        b"".join(
            raw[start + 12 : start + 48] for start in range(84, len(raw), 50)
        )
    )
    result = await DragonfruitSlicer().estimate(
        positions, settings=estimate_settings
    )
    assert result.model_material_ml == pytest.approx(0.032)
    assert result.support_count == 4


async def test_appimage_estimate_rejects_open_mesh(
    cube: Path, estimate_settings: DragonfruitEstimateSettings
):
    raw = bytearray(cube.read_bytes()[:-50])
    struct.pack_into("<I", raw, 80, 11)
    cube.write_bytes(raw)
    with pytest.raises(DragonfruitSlicerError, match="closed"):
        await DragonfruitSlicer().estimate(cube, settings=estimate_settings)


async def test_appimage_estimate_rejects_clipping(
    cube: Path, estimate_settings: DragonfruitEstimateSettings
):
    with pytest.raises(DragonfruitSlicerError, match="fit"):
        await DragonfruitSlicer().estimate(
            cube,
            settings=estimate_settings.model_copy(update={"build_width_mm": 2}),
        )


async def test_appimage_estimate_real_mesh_with_stl_precision_seams(
    estimate_settings: DragonfruitEstimateSettings,
):
    model = (
        Path(__file__).parents[2]
        / "test_data/raw_data/fdm_stls/Box 13mm diameter.stl"
    )
    result = await DragonfruitSlicer().estimate(
        model,
        settings=estimate_settings.model_copy(
            update={
                "layer_height_mm": 0.05,
                "build_width_mm": 300,
                "build_depth_mm": 300,
            }
        ),
    )
    assert result.material_ml is not None
    assert result.model_material_ml is not None
    assert result.model_material_ml > 0
    assert result.support_count > 0
    assert result.material_ml > result.model_material_ml


async def test_appimage_hollow_model_has_supports_inside_cavity(
    tmp_path: Path, estimate_settings: DragonfruitEstimateSettings
):
    outer = box_triangles((-3, -3, 0), (3, 3, 6))
    model = tmp_path / "hollow.stl"
    model.write_bytes(bytes(80) + struct.pack("<I", 12) + outer)
    engine = DragonfruitSlicer()
    solid = await engine.estimate(model, settings=estimate_settings)
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + outer
        + box_triangles((-2, -2, 1), (2, 2, 5), inward=True)
    )
    exported = tmp_path / "hollow-with-supports.stl"
    hollow = await engine.estimate(
        model, settings=estimate_settings, output_mesh=exported
    )
    assert hollow.model_material_ml == pytest.approx((6**3 - 4**3) / 1000)
    assert hollow.support_material_ml is not None
    assert solid.support_material_ml is not None
    assert hollow.support_material_ml > solid.support_material_ml
    assert hollow.support_count > solid.support_count
    support_triangles = exported.read_bytes()[84 + 24 * 50 :]
    support_z = [
        coordinate
        for triangle in struct.iter_unpack("<12fH", support_triangles)
        for coordinate in triangle[5:12:3]
    ]
    # The cavity spans Z=6..10 after elevation; plate supports end at Z=5.
    assert any(6 < z < 10 for z in support_z)
    assert max(support_z) <= 10


async def test_appimage_stacked_parts_use_model_to_model_supports(
    tmp_path: Path, estimate_settings: DragonfruitEstimateSettings
):
    model = tmp_path / "stacked.stl"
    model.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((-2, -2, 0), (2, 2, 2))
        + box_triangles((-2, -2, 4), (2, 2, 6))
    )
    engine = DragonfruitSlicer()
    result = await engine.estimate(model, settings=estimate_settings)
    assert result.model_material_ml == pytest.approx(2 * 4 * 4 * 2 / 1000)
    assert result.support_count == 8
    # Four plate columns (5 mm) plus four columns in the 2 mm void. Both
    # contacts in the void taper to 0.4 mm; no plate-sized bases occur there.
    plate_column = pi * (
        0.8 * (9 + 3 + 1) / 12 + 3.2 / 4 + (1 + 0.4 + 0.16) / 12
    )
    void_column = pi * ((4 / 3) * (1 + 0.4 + 0.16) / 12 + (2 / 3) / 4)
    assert result.support_material_ml == pytest.approx(
        4 * (plate_column + void_column) / 1000
    )
    assert result.layers == 55
    assert result.estimated_print_time.total_seconds() == pytest.approx(578.5)


async def test_appimage_quote_is_independent_of_input_translation(
    cube: Path, estimate_settings: DragonfruitEstimateSettings
):
    engine = DragonfruitSlicer()
    original = await engine.estimate(cube, settings=estimate_settings)
    cube.write_bytes(
        bytes(80)
        + struct.pack("<I", 12)
        + box_triangles((9998, -8002, 12000), (10002, -7998, 12002))
    )
    translated = await engine.estimate(cube, settings=estimate_settings)
    assert translated.model_dump(
        exclude={"calculation_time"}
    ) == original.model_dump(exclude={"calculation_time"})


@pytest.mark.parametrize(
    ("other_min_z", "connected"), [(0.0, False), (0.6, False), (0.0, True)]
)
async def test_appimage_nearby_islands_each_receive_support(
    tmp_path: Path,
    estimate_settings: DragonfruitEstimateSettings,
    other_min_z: float,
    connected: bool,
):
    source = tmp_path / "nearby-parts.stl"
    triangles = (
        arch_triangles()
        if connected
        else box_triangles((0, 0, 0), (1, 1, 2))
        + box_triangles((1.5, 0, other_min_z), (2.5, 1, other_min_z + 2))
    )
    source.write_bytes(
        bytes(80) + struct.pack("<I", len(triangles) // 50) + triangles
    )
    output = tmp_path / "supported.stl"
    result = await DragonfruitSlicer().estimate(
        source,
        settings=estimate_settings,
        output_mesh=output,
    )
    assert result.model_material_ml == pytest.approx(
        0.0065 if connected else 0.004
    )
    assert result.support_count >= 2
    # Top-cap centers locate the actual column contacts in the exported mesh.
    cap_centers = {
        (triangle[3], triangle[4], triangle[5])
        for triangle in struct.iter_unpack(
            "<12fH", output.read_bytes()[84 + len(triangles) :]
        )
        if all(abs(triangle[i] - triangle[5]) < 1e-5 for i in (8, 11))
    }
    assert any(
        -1.25 < x < -0.25 and -0.5 < y < 0.5 and abs(z - 5) < 1e-5
        for x, y, z in cap_centers
    )
    assert any(
        0.25 < x < 1.25 and -0.5 < y < 0.5 and abs(z - (5 + other_min_z)) < 1e-5
        for x, y, z in cap_centers
    )


@pytest.mark.parametrize(
    ("first_inward", "second_inward"),
    [(False, False), (True, True), (False, True)],
)
async def test_appimage_disconnected_shell_orientation(
    tmp_path: Path,
    estimate_settings: DragonfruitEstimateSettings,
    first_inward: bool,
    second_inward: bool,
):
    source = tmp_path / "shells.stl"
    source.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((0, 0, 0), (1, 1, 2), inward=first_inward)
        + box_triangles((2, 0, 0), (4, 1, 2), inward=second_inward)
    )
    engine = DragonfruitSlicer()
    if first_inward != second_inward:
        with pytest.raises(
            DragonfruitSlicerError, match="inconsistent orientation"
        ):
            await engine.estimate(source, settings=estimate_settings)
    else:
        result = await engine.estimate(source, settings=estimate_settings)
        assert result.model_material_ml == pytest.approx(0.006)
        assert result.model_material_g == pytest.approx(0.0066)


async def test_appimage_support_scan_reports_missed_component(
    tmp_path: Path, estimate_settings: DragonfruitEstimateSettings
):
    source = tmp_path / "thin-part.stl"
    source.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((0, 0, 0), (1, 1, 2))
        + box_triangles((1.1, 0, 0), (1.15, 1, 2))
    )
    engine = DragonfruitSlicer()
    output = tmp_path / "supported.stl"
    with pytest.raises(
        DragonfruitSlicerError,
        match=r"missed a mesh component.*scan_pixel_size_mm",
    ):
        await engine.estimate(
            source, settings=estimate_settings, output_mesh=output
        )
    assert not output.exists()
    result = await engine.estimate(
        source,
        settings=estimate_settings.model_copy(
            update={"scan_pixel_size_mm": 0.01}
        ),
    )
    assert result.model_material_ml == pytest.approx(0.0021)
    assert result.support_count == 2


async def test_appimage_overlapping_supports_count_material_once(
    tmp_path: Path, estimate_settings: DragonfruitEstimateSettings
):
    source = tmp_path / "overlapping-supports.stl"
    source.write_bytes(
        bytes(80)
        + struct.pack("<I", 24)
        + box_triangles((0, 0, 0), (0.6, 0.6, 2))
        + box_triangles((0.7, 0, 0), (1.3, 0.6, 2))
    )
    result = await DragonfruitSlicer().estimate(
        source, settings=estimate_settings
    )
    assert result.support_count == 2
    # Integral of the union of two circular sections, centers 0.3*sqrt(2) mm apart.
    assert result.support_material_ml is not None
    assert result.support_material_ml == pytest.approx(0.0079086536, rel=1e-5)
    assert result.material_ml == pytest.approx(
        0.00144 + result.support_material_ml
    )
