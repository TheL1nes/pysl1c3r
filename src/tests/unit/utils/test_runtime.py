from datetime import timedelta

import pytest

from pysl1c3r.core.utils.strings import (
    convert_empty_string_to_none,
    convert_list_of_values_to_list_of_float,
    convert_procents_to_float,
    convert_string_time_to_timedelta,
    convert_string_to_float_tuple,
)
from pysl1c3r.utils import (
    change_slicer_line_to_toml,
    found_the_bast_match,
    get_orca_slicer_toml_slicer_infomation_from_gcode,
    get_toml_slicer_infomation_from_gcode,
    reverse_readline,
)

__all__: list[str] = []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("42s", timedelta(seconds=42)),
        ("2m 3s", timedelta(minutes=2, seconds=3)),
        ("1h 2m 3s", timedelta(hours=1, minutes=2, seconds=3)),
        ("2d 3h 4m 5s", timedelta(days=2, hours=3, minutes=4, seconds=5)),
        ("unknown", timedelta()),
    ],
)
def test_print_duration_formats(text, expected):
    assert convert_string_time_to_timedelta(text) == expected


def test_numeric_parsers_reject_bad_values():
    assert convert_procents_to_float(12.5) == 12.5
    assert convert_string_to_float_tuple((2, 3)) == (2, 3)
    with pytest.raises(ValueError, match="Not found"):
        convert_string_to_float_tuple("2 by 3")
    with pytest.raises(ValueError, match="Not found"):
        convert_list_of_values_to_list_of_float("invalid")
    assert convert_procents_to_float("37.5%") == 37.5
    assert convert_procents_to_float("0.2") == 0.2
    assert convert_list_of_values_to_list_of_float("1.2,3") == [1.2, 3]
    assert convert_list_of_values_to_list_of_float("2.5") == [2.5]
    assert convert_list_of_values_to_list_of_float("nil") == []
    assert convert_string_to_float_tuple("1,2") == (1, 2)
    assert convert_string_to_float_tuple("1x2") == (1, 2)
    assert convert_empty_string_to_none("none") is None
    assert convert_empty_string_to_none("PLA") == "PLA"
    assert convert_empty_string_to_none(None) is None


def test_filename_matching_uses_best_candidate_and_threshold():
    assert (
        found_the_bast_match("box.stl", ["boxes.stl", "box.stl"]) == "box.stl"
    )
    assert found_the_bast_match("box.stl", ["unrelated.3mf"]) is None
    assert found_the_bast_match("box.stl", []) is None


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_gcode_parsing_and_reverse_lines_across_chunks(tmp_path, newline):
    file = tmp_path / "output.gcode"
    file.write_bytes(newline.join(["first", "żółć", "last"]).encode())
    assert [line for line in reverse_readline(file, chunk_size=3)] == [
        "last",
        "żółć",
        "first",
    ]
    assert change_slicer_line_to_toml("; filament used [g]: 1.25") == {
        "filament_used_g": "1.25"
    }


def test_gcode_metadata_readers_respect_executable_blocks(tmp_path):
    prusa = tmp_path / "prusa.gcode"
    prusa.write_bytes(
        b"G1 X20\r\n; total filament used [g] = 1.25\r\n\r\n"
        b"; prusaslicer_config = begin\r\n; bed_temperature = 60\r\n"
        b'; filament type = "PLA"\r\n'
    )
    assert get_toml_slicer_infomation_from_gcode(prusa) == {
        "total_filament_used_g": "1.25",
        "bed_temperature": "60",
        "filament_type": "PLA",
    }
    orca = tmp_path / "orca.gcode"
    orca.write_bytes(
        b"; HEADER_BLOCK_START\r\n; bed_temperature = 60\r\n"
        b"; EXECUTABLE_BLOCK_START\r\nG1 X20\r\n; EXECUTABLE_BLOCK_END\r\n"
        b"; filament used [g]: 1.25\r\n; custom option: hot: chamber\r\n"
        b"; model printing time: 2m 3s; total estimated time: 3m 4s\r\n"
    )
    assert get_orca_slicer_toml_slicer_infomation_from_gcode(orca) == {
        "bed_temperature": "60",
        "filament_used_g": "1.25",
        "custom_option": "hot: chamber",
        "model_printing_time": "2m 3s",
        "total_estimated_time": "3m 4s",
    }
