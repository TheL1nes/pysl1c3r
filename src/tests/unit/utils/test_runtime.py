import sys
from datetime import timedelta
from pathlib import Path

import pytest

from slicer_engine.core.utils.strings import (
    convert_list_of_values_to_list_of_float,
    convert_procents_to_float,
    convert_string_time_to_timedelta,
    convert_string_to_float_tuple,
)
from slicer_engine.utils import (
    change_slicer_line_to_toml,
    found_the_bast_match,
    generate_cli_args_for_slicer,
    monitor_process,
    reverse_readline,
)
from slicer_engine.utils.wget import DownloadProgressBar, download_url


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("42s", timedelta(seconds=42)),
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


def test_filename_matching_uses_best_candidate_and_threshold():
    assert (
        found_the_bast_match("box.stl", ["boxes.stl", "box.stl"]) == "box.stl"
    )
    assert found_the_bast_match("box.stl", ["unrelated.3mf"]) is None
    assert found_the_bast_match("box.stl", []) is None


async def test_gcode_parsing_and_reverse_lines_across_chunks(tmp_path):
    file = tmp_path / "output.gcode"
    file.write_text("first\nżółć\nlast")
    assert [line async for line in reverse_readline(file, chunk_size=3)] == [
        "last",
        "żółć",
        "first",
    ]
    assert await change_slicer_line_to_toml("; filament used [g]: 1.25") == {
        "filament_used_g": "1.25"
    }


async def test_process_callbacks_are_optional_and_missing_inputs_fail():
    assert await monitor_process(sys.executable, "-c", "print('done')") == 0
    with pytest.raises(Exception, match="Not exists some files"):
        generate_cli_args_for_slicer(Path("/missing/slicer-test-model.stl"))


def test_downloader_copies_bytes_and_reports_progress(tmp_path):
    source = tmp_path / "source.bin"
    source.write_bytes(bytes(range(256)) * 100)
    output = tmp_path / "downloaded.bin"
    download_url(source.as_uri(), str(output))
    assert output.read_bytes() == source.read_bytes()
    with DownloadProgressBar(disable=True) as progress:
        progress.update_to(tsize=256)
        progress.update_to(2, 128)
        assert progress.total == 256
