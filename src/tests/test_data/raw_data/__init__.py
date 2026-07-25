import os
from itertools import chain
from pathlib import Path

from slicer_engine.core import (
    EXECUTABLE_ORCA_SLICER_FILE_NAME,
    EXECUTABLE_PRUSA_SLICER_FILE_NAME,
    LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX,
    LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerModelInfomation,
)
from slicer_engine.schemas.engines.prusa_slicer import PSModelInfomation

__all__ = [
    "BAD_FDM_STLS_FILES_TO_SLICE",
    "BAD_FDM_STLS_PATH",
    "FDM_STLS_FILES_TO_SLICE",
    "FDM_STLS_PATH",
    "ORCA_SLICER_EXCLUDED_FROM_ERROR_TEST",
    "ORCA_SLICER_EXCLUDED_FROM_SLICE_TEST",
    "ORCA_SLICER_PATH",
    "PRUSA_SLICER_PATH",
    "STL_FILE_1",
    "STL_FILE_1_INFO",
    "STL_FILE_1_INFO_ORCA_SLICER",
    "STL_FILE_2",
    "STL_FILE_2_INFO",
    "STL_FILE_2_INFO_ORCA_SLICER",
    "STL_FILE_3",
    "STL_FILE_3_INFO",
    "STL_FILE_3_INFO_ORCA_SLICER",
    "STL_FILE_4",
    "STL_FILE_4_INFO",
    "STL_FILE_4_INFO_ORCA_SLICER",
    "STL_FILE_5",
    "STL_FILE_5_INFO",
    "STL_FILE_5_INFO_ORCA_SLICER",
    "STL_FILE_6",
    "STL_FILE_6_INFO",
    "STL_FILE_6_INFO_ORCA_SLICER",
    "STL_FILE_7",
    "STL_FILE_7_INFO",
    "STL_FILE_7_INFO_ORCA_SLICER",
]

RAW_DATA_DIRNAME = os.path.dirname(__file__)

# Absolute, derived from this module: these used to be relative paths, so the
# whole suite only worked when pytest happened to be run from the repo root.
# src/tests/test_data/raw_data -> src/
_SRC_DIR = Path(RAW_DATA_DIRNAME).parents[2]
_BUNDLED_BIN_DIR = _SRC_DIR / "slicer_engine" / "resources" / "bin"

PRUSA_SLICER_PATH = _BUNDLED_BIN_DIR / EXECUTABLE_PRUSA_SLICER_FILE_NAME.format(
    version=LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX
)

ORCA_SLICER_PATH = _BUNDLED_BIN_DIR / EXECUTABLE_ORCA_SLICER_FILE_NAME.format(
    version=LATEST_TESTED_ORCA_SLICER_VERSION_FOR_LINUX
)

FDM_STLS_PATH = Path(RAW_DATA_DIRNAME, "fdm_stls")
BAD_FDM_STLS_PATH = Path(RAW_DATA_DIRNAME, "bad_fdm_stls")

FDM_STLS_FILES_TO_SLICE = sorted(
    chain(
        *[
            list(
                Path(FDM_STLS_PATH, dirname, x)
                for x in filenames
                if x.endswith(".stl") and not x.startswith("._")
            )
            for dirname, _, filenames in os.walk(FDM_STLS_PATH)
        ]
    )
)[:30]


BAD_FDM_STLS_FILES_TO_SLICE = sorted(
    chain(
        *[
            list(
                Path(BAD_FDM_STLS_PATH, dirname, x)
                for x in filenames
                if x.endswith(".stl") and not x.startswith("._")
            )
            for dirname, _, filenames in os.walk(BAD_FDM_STLS_PATH)
        ]
    )
)[:20]

# Files that fail to slice in OrcaSlicer due to size/geometry issues
# (too large for build plate, etc.)
ORCA_SLICER_EXCLUDED_FROM_SLICE_TEST: set[str] = {
    "iPhone 15 test slice (1).stl",
    "sensor mount.stl",
    "part_model.stl",
    "Scorpion_exo_510_chinmount_v3.1.stl",
    "MODEL 3D GALERIA_.stl",
    "0105252 (1).stl",
    "Ring Light - Camera Housing.stl",
    "Dagi Dahmar 3D.stl",
    "myjnie.stl",
    "finger.stl",
    "Ring Light v2 - Camera Housing Cover v2.stl",
    "Hand+-+Minifig+Headphone+Stand.stl",
    "Dagi Dahmar 3D (1).stl",
    "0105252.stl",
    "Headband 3D Model.stl",
    "stacja budynek.stl",
    "63Tips.stl",
}

# Files that OrcaSlicer can successfully slice despite being in "bad" category,
# or files that produce no G-code and no stderr (treated as empty result since
# commit 1fe0ba0 changed _slicing_paths_result access to not raise on empty).
ORCA_SLICER_EXCLUDED_FROM_ERROR_TEST: set[str] = {
    "iPhone16_Part 2.stl.stl",
    "Opel Astra H CID Frame (2).stl",
    "prison_scaled.stl",
    "Druk3D Tekstowy.stl",
    "Orb 5015 Back Cover.stl",
    "Honeycomb (1).stl",
    "Neon_Bars_TOP.stl",
    "model1.stl",
    "Orb 5015 Duct.stl",
    "Druk3D Binarny.stl",
    "Push-Pull Frame B3F-105X.stl",
    "Stratego Game Pieces.stl",
    "3D Print File.stl",
    # Files that produce empty G-code with no stderr (no error raised):
    "Matryca from dcra.printing3d.stl",
    "Odebrane 684 from dcra.printing3d.stl",
    "StojakV2.stl",
    "ONE Master File - iPhone Standby Mode Dock Remix - Use this in Fusion 360 for ANY size v0.stl",
    "11.stl",
    "Sylvi Boat Panters Down.stl",
    "Piers\u0301cien\u0301 222.stl",
    "Skarbonka.stl from dcra.stl",
    "Matryca from Gmail.stl",
    "ebike battery case 1 - main case.stl",
    "RD105 01 00 313.stl",
    "Scicccany v57 (1).stl",
    "Kosz v4 step.stl",
    "s1.stl",
    "s3.stl",
    "ebike battery case 1 - cover.stl",
    "finger_scaled.stl",
    "3D Print Tri-Layer.stl",
    "Sylvi Boat Panters Gora (1).stl",
    "Scicccany v98 (1).stl",
    "Behringer TD-3 Double Stand.stl",
    "ramka_full.stl",
    "Podstawka.stl",
    "metronom obudowa6.stl",
    "Podstawka from dcra.printing3d.stl",
    "alakresz.stl",
    "Winda from dcra.printing3d.stl",
    "Matrix 8x8 13.5 v2 splited.stl",
    "Sylvi boat PANTERS.stl",
    "Ebike Battery Main Case.stl",
    "3D Print Single Layer.stl",
    "Kosz v5 v2.stl",
    "Ebike Battery Case Cover.stl",
    "anydays v1.stl",
    "big36x30x18.stl",
    "Wywrotka (1).stl",
    "s2.stl",
    "Matryca from dcra.printing3d (1).stl",
    "iPhone 14 Pro Max_True Parametric Model_Fusion File.stl",
    "Sylvi Boat Panters Bottom.stl",
    "iPhone 14 Pro Max_True Parametric Model_Fusion File (1).stl",
    "iPhone 12 mini & 13 mini_True Parametric Model.stl",
    "Sylvi Boat Panters Gora.stl",
    "Powloka (1).stl",
}


STL_FILE_1 = Path(
    os.path.join(RAW_DATA_DIRNAME, "model_info_stls", "3D Print Display.stl")
)
STL_FILE_1_INFO = PSModelInfomation(
    filename="3D Print Display.stl",
    file_path=STL_FILE_1,
    size_x=39.0,
    size_y=11.0,
    size_z=39.0,
    min_x=-2.0,
    min_y=12.0,
    min_z=-37.0,
    max_x=37.0,
    max_y=23.0,
    max_z=2.0,
    number_of_facets=600,
    manifold=True,
    open_edges=None,
    facets_reversed=None,
    backwards_edges=None,
    number_of_parts=1,
    volume=4850.001953,
)
STL_FILE_1_INFO_ORCA_SLICER = OrcaSlicerModelInfomation(
    filename="3D Print Display.stl",
    file_path=STL_FILE_1,
    size_x=39.0,
    size_y=11.0,
    size_z=39.0,
    min_x=-2.0,
    min_y=12.0,
    min_z=-37.0,
    max_x=37.0,
    max_y=23.0,
    max_z=2.0,
    number_of_facets=600,
    manifold=True,
    open_edges=None,
    number_of_parts=1,
    volume=4850.001465,
)


STL_FILE_2 = Path(
    os.path.join(RAW_DATA_DIRNAME, "model_info_stls", "0105252.stl")
)
STL_FILE_2_INFO = PSModelInfomation(
    filename="0105252.stl",
    file_path=STL_FILE_2,
    size_x=75.02446,
    size_y=210.0,
    size_z=32.0,
    min_x=0.0,
    min_y=0.0,
    min_z=0.0,
    max_x=75.02446,
    max_y=210.0,
    max_z=32.0,
    number_of_facets=1058,
    manifold=False,
    open_edges=214,
    facets_reversed=126,
    backwards_edges=34,
    number_of_parts=3,
    volume=56402.6875,
)
STL_FILE_2_INFO_ORCA_SLICER = OrcaSlicerModelInfomation(
    filename="0105252.stl",
    file_path=STL_FILE_2,
    size_x=75.02446,
    size_y=210.0,
    size_z=32.0,
    min_x=0.0,
    min_y=0.0,
    min_z=0.0,
    max_x=75.02446,
    max_y=210.0,
    max_z=32.0,
    number_of_facets=1058,
    manifold=False,
    open_edges=208,
    number_of_parts=7,
    volume=56402.6875,
)


STL_FILE_3 = Path(
    os.path.join(
        RAW_DATA_DIRNAME, "model_info_stls", "PIERRE_ET_CROIX_(SUPP).stl"
    )
)
STL_FILE_3_INFO = PSModelInfomation(
    filename="PIERRE_ET_CROIX_(SUPP).stl",
    file_path=STL_FILE_3,
    size_x=11.076752,
    size_y=18.155037,
    size_z=26.433325,
    min_x=-4.557729,
    min_y=-8.101461,
    min_z=0.0,
    max_x=6.519023,
    max_y=10.053576,
    max_z=26.433325,
    number_of_facets=23048,
    manifold=True,
    open_edges=None,
    facets_reversed=None,
    backwards_edges=None,
    number_of_parts=78,
    volume=1031.572754,
)
STL_FILE_3_INFO_ORCA_SLICER = OrcaSlicerModelInfomation(
    filename="PIERRE_ET_CROIX_(SUPP).stl",
    file_path=STL_FILE_3,
    size_x=11.076752,
    size_y=18.155037,
    size_z=26.433325,
    min_x=-4.557729,
    min_y=-8.101461,
    min_z=0.0,
    max_x=6.519023,
    max_y=10.053576,
    max_z=26.433325,
    number_of_facets=23048,
    manifold=True,
    open_edges=None,
    number_of_parts=78,
    volume=1031.572876,
)

STL_FILE_4 = Path(
    os.path.join(
        RAW_DATA_DIRNAME,
        "model_info_stls",
        "MUR_CIMETIERE_2_(MOYEN)_(SUPP).stl",
    )
)
STL_FILE_4_INFO = PSModelInfomation(
    filename="MUR_CIMETIERE_2_(MOYEN)_(SUPP).stl",
    file_path=STL_FILE_4,
    size_x=16.763575,
    size_y=96.140717,
    size_z=58.674477,
    min_x=-8.450541,
    min_y=-49.783806,
    min_z=0.0,
    max_x=8.313034,
    max_y=46.356911,
    max_z=58.674477,
    number_of_facets=278167,
    manifold=False,
    open_edges=15,
    facets_reversed=8,
    backwards_edges=12,
    number_of_parts=0,
    volume=18507.080078,
)
STL_FILE_4_INFO_ORCA_SLICER = OrcaSlicerModelInfomation(
    filename="MUR_CIMETIERE_2_(MOYEN)_(SUPP).stl",
    file_path=STL_FILE_4,
    size_x=16.763575,
    size_y=96.140717,
    size_z=58.674477,
    min_x=-8.450541,
    min_y=-49.783806,
    min_z=0.0,
    max_x=8.313034,
    max_y=46.356911,
    max_z=58.674477,
    number_of_facets=278167,
    manifold=False,
    open_edges=11,
    number_of_parts=1218,
    volume=18507.078125,
)

STL_FILE_5 = Path(
    os.path.join(
        RAW_DATA_DIRNAME,
        "model_info_stls",
        "8 sztuk MUR_CIMETIERE_1 (SUPP).stl",
    )
)
STL_FILE_5_INFO = PSModelInfomation(
    filename="8 sztuk MUR_CIMETIERE_1 (SUPP).stl",
    file_path=STL_FILE_5,
    size_x=114.190414,
    size_y=19.005594,
    size_z=54.722603,
    min_x=-56.053345,
    min_y=-9.437639,
    min_z=0.0,
    max_x=58.13707,
    max_y=9.567955,
    max_z=54.722603,
    number_of_facets=227111,
    manifold=False,
    open_edges=11,
    facets_reversed=4,
    backwards_edges=8,
    number_of_parts=0,
    volume=22479.476562,
)
STL_FILE_5_INFO_ORCA_SLICER = OrcaSlicerModelInfomation(
    filename="8 sztuk MUR_CIMETIERE_1 (SUPP).stl",
    file_path=STL_FILE_5,
    size_x=114.190414,
    size_y=19.005594,
    size_z=54.722603,
    min_x=-56.053345,
    min_y=-9.437639,
    min_z=0.0,
    max_x=58.13707,
    max_y=9.567955,
    max_z=54.722603,
    number_of_facets=227111,
    manifold=False,
    open_edges=3,
    number_of_parts=824,
    volume=22479.486328,
)


STL_FILE_6 = Path(
    os.path.join(
        RAW_DATA_DIRNAME,
        "model_info_stls",
        "12 sztuk ANGLE_CIMETIERE (SUPP).stl",
    )
)
STL_FILE_6_INFO = PSModelInfomation(
    filename="12 sztuk ANGLE_CIMETIERE (SUPP).stl",
    file_path=STL_FILE_6,
    size_x=30.258455,
    size_y=20.136673,
    size_z=51.741779,
    min_x=-12.59104,
    min_y=-10.140219,
    min_z=0.0,
    max_x=17.667416,
    max_y=9.996454,
    max_z=51.741779,
    number_of_facets=67802,
    manifold=True,
    open_edges=None,
    facets_reversed=None,
    backwards_edges=None,
    number_of_parts=369,
    volume=6785.472656,
)
STL_FILE_6_INFO_ORCA_SLICER = OrcaSlicerModelInfomation(
    filename="12 sztuk ANGLE_CIMETIERE (SUPP).stl",
    file_path=STL_FILE_6,
    size_x=30.258455,
    size_y=20.136673,
    size_z=51.741779,
    min_x=-12.59104,
    min_y=-10.140219,
    min_z=0.0,
    max_x=17.667416,
    max_y=9.996454,
    max_z=51.741779,
    number_of_facets=67802,
    manifold=True,
    open_edges=None,
    number_of_parts=369,
    volume=6785.473145,
)

STL_FILE_7 = Path(
    os.path.join(
        RAW_DATA_DIRNAME,
        "model_info_stls",
        "8 sztuk MUR CIMETIERE 2 (MOYEN).stl",
    )
)
STL_FILE_7_INFO = PSModelInfomation(
    filename="8 sztuk MUR CIMETIERE 2 (MOYEN).stl",
    file_path=STL_FILE_7,
    size_x=8.364716,
    size_y=87.385132,
    size_z=32.236259,
    min_x=153.825104,
    min_y=-26.526489,
    min_z=0.026211,
    max_x=162.189819,
    max_y=60.858643,
    max_z=32.26247,
    number_of_facets=86527,
    manifold=False,
    open_edges=15,
    facets_reversed=8,
    backwards_edges=12,
    number_of_parts=0,
    volume=12258.87207,
)
STL_FILE_7_INFO_ORCA_SLICER = OrcaSlicerModelInfomation(
    filename="8 sztuk MUR CIMETIERE 2 (MOYEN).stl",
    file_path=STL_FILE_7,
    size_x=8.364716,
    size_y=87.385132,
    size_z=32.236259,
    min_x=153.825104,
    min_y=-26.526489,
    min_z=0.026211,
    max_x=162.189819,
    max_y=60.858643,
    max_z=32.26247,
    number_of_facets=86527,
    manifold=False,
    open_edges=11,
    number_of_parts=7,
    volume=12258.871094,
)
