<h1 align="center">pysl1c3r</h1>

<p align="center"><strong>Python bindings for 3D printing slicers.</strong></p>

<p align="center">
  <a href="https://dev.l1nes.com/pysl1c3r/">Documentation</a> ·
  <a href="https://dev.l1nes.com/pysl1c3r/guide/">User guide</a> ·
  <a href="https://dev.l1nes.com/pysl1c3r/api/">Python API</a>
</p>

Estimate print time and material, slice a model or inspect a 3MF project.
PrusaSlicer, OrcaSlicer and Dragonfruit run directly in Python.

## Install

```bash
python -m pip install pysl1c3r
```

Python 3.12–3.14 · Linux x86_64 and ARM64 (glibc 2.39+) · macOS 26+ (Apple Silicon) · Windows x86_64

## Estimate a print

For a 3MF project, use the printer and print settings saved in the file.

```bash
uv tool run pysl1c3r slicer auto estimate project.3mf
uv tool run pysl1c3r tool processes project.3mf Standard
uv tool run pysl1c3r tool materials project.3mf PLA
```

Use `--json` before `tool` or `slicer` for scripts. Generated files default to the current directory. Use `--output` to choose a file or directory.

For a sliced OrcaSlicer archive with G-code, a preview and print metadata, use a `.gcode.3mf` filename. Plain `.gcode` remains the default.

```bash
uv tool run pysl1c3r slicer orca slice model.stl --printer 'Bambu Lab X1 Carbon 0.4 nozzle' --output model.gcode.3mf
```

For an STL, find the printer and nozzle first. Filter its processes and materials by name.

```bash
uv tool run pysl1c3r tool printers H2C
printer="Bambu Lab H2C 0.4 nozzle"
uv tool run pysl1c3r tool processes --printer "$printer" Standard
uv tool run pysl1c3r tool materials --printer "$printer" PLA
```

In `slicer auto`, enter the 3MF path or `--printer` first to get matching shell completions for
`--process-profile` and `--material-profile`.

Use the exact names from the results. Omit the last two options to use the printer's defaults when available.

```bash
uv tool run pysl1c3r slicer auto estimate model.stl --printer "$printer" \
  --process-profile "0.20mm Standard @BBL H2C" \
  --material-profile "Bambu PLA Basic @BBL H2C"
```

## Python

```python
from pathlib import Path
from pysl1c3r import Slicer

estimate = Slicer().estimate(Path("project.3mf"))
print(f"{estimate.material_g:.2f} g · {estimate.estimated_print_time:.0f} s")
```

See [CLI and Python examples](https://github.com/TheL1nes/pysl1c3r/blob/main/EXAMPLES.md)
for slicing, previews, repair and editing 3MF projects.

CI requires 100% Python line coverage and 100% public API type completeness.

## License

AGPL-3.0-or-later. Native backends and dependencies include their own license
notices, which are included in the wheel.

This software is based in part on the work of the Independent JPEG Group.
