<h1 align="center">pysl1c3r</h1>

<p align="center"><strong>Python bindings for 3D printing slicers.</strong></p>

<p align="center">
  <a href="https://dev.l1nes.com/pysl1c3r/">Documentation</a> ·
  <a href="https://dev.l1nes.com/pysl1c3r/guide/">User guide</a> ·
  <a href="https://dev.l1nes.com/pysl1c3r/api/">Python API</a>
</p>

Use PrusaSlicer, OrcaSlicer and Dragonfruit from Python to inspect models,
estimate material and print time, and prepare print files. Native bindings run
in the Python process; no slicer application or CLI subprocess is required.

## Install

Python 3.12 is required. Install from PyPI:

```bash
python -m pip install pysl1c3r
```

The PyPI release currently provides a wheel for macOS 26+ on Apple Silicon.
Linux and Windows wheels are available from the L1nes Nexus registry, which
may require credentials and a trusted certificate:

```bash
python -m pip install --only-binary=:all: \
  --index-url https://nexus.3dcra.net/repository/pypi-group/simple pysl1c3r
```

See the [installation notes](https://dev.l1nes.com/pysl1c3r/guide/) for
platform support and build instructions.

## Quick start

```python
from pathlib import Path

from pysl1c3r import PrusaSlicer

slicer = PrusaSlicer()
model = Path("model.stl")
estimate = slicer.estimate(model)

print(f"Material: {estimate.material_g:.2f} g")
print(f"Estimated print time: {estimate.estimated_print_time:.0f} s")
```

Use `PrusaSlicerSLA`, `OrcaSlicer` or `DragonfruitSlicer` for the other
backends. Estimates include model and support material where available. Print
time is expressed in seconds, weight in grams and volume in millilitres.

## What you can do

- Slice FDM and SLA models, or estimate material and time without exporting a print file.
- Inspect and validate models and printer configurations before slicing.
- Read, create and modify supported 3MF projects, including plates and materials.
- Generate model, G-code and supported SLA archive previews.

The [user guide](https://dev.l1nes.com/pysl1c3r/guide/) covers examples,
supported formats, backend differences and limitations. The
[API overview](https://dev.l1nes.com/pysl1c3r/api/) describes settings and results.

## License

AGPL-3.0-or-later. Native backends and dependencies include their own license
notices, which are included in the wheel.
