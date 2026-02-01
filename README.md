# slicer-engine

A Python library for programmatic control of 3D printing slicers. Provides a unified async API for slicing models, retrieving model information, and exporting projects.

## Supported Slicers

| Slicer | FDM | SLA | Version |
|--------|-----|-----|---------|
| PrusaSlicer | ✓ | ✓ | 2.9.4 |
| OrcaSlicer | ✓ | - | 2.3.1 |

## Installation

```bash
pip install slicer-engine
```

## Requirements

- Python 3.12+
- PrusaSlicer and/or OrcaSlicer AppImage (Linux)

## Quick Start

### Slicing a Model

```python
import asyncio
from pathlib import Path
from slicer_engine import PrusaSlicer

async def main():
    slicer = PrusaSlicer()

    result = await slicer.slice(Path("model.stl"))

    print(f"G-code: {result.gcode_path}")
    print(f"Print time: {result.slice_time}")

asyncio.run(main())
```

### Getting Model Information

```python
from slicer_engine import OrcaSlicer

async def main():
    slicer = OrcaSlicer()

    info = await slicer.info(Path("model.stl"))

    print(f"Size: {info[0].size_x} x {info[0].size_y} x {info[0].size_z} mm")
    print(f"Volume: {info[0].volume} mm³")
    print(f"Manifold: {info[0].manifold}")
```

### Exporting to 3MF

```python
from slicer_engine import PrusaSlicer

async def main():
    slicer = PrusaSlicer()

    result = await slicer.export_project(
        Path("model1.stl"),
        Path("model2.stl"),
        output_file_path=Path("project.3mf")
    )

    print(f"Exported: {result}")
```

## API Reference

### PrusaSlicer (FDM)

```python
from slicer_engine import PrusaSlicer

slicer = PrusaSlicer()

# Get model info
info = await slicer.info(*files)

# Slice models
result = await slicer.slice(*files, settings=None)

# Export to 3MF
path = await slicer.export_project(*files, output_file_path=path)
```

### PrusaSlicerSLA

```python
from slicer_engine import PrusaSlicerSLA

slicer = PrusaSlicerSLA()

# Get model info
info = await slicer.info(*files)

# Slice models
result = await slicer.slice(*files, settings=None)

# Export to 3MF
path = await slicer.export_project(*files, output_file_path=path)
```

### OrcaSlicer

```python
from slicer_engine import OrcaSlicer

slicer = OrcaSlicer()

# Get model info
info = await slicer.info(*files)

# Slice models
result = await slicer.slice(*files, settings=None)

# Export to 3MF
path = await slicer.export_project(*files, output_file_path=path)
```

## Custom Slicer Settings

```python
from slicer_engine import PrusaSlicer
from slicer_engine.schemas.engines.prusa_slicer import PSFDMSlicerSettings

settings = PSFDMSlicerSettings(
    slicer_path=Path("/path/to/PrusaSlicer.AppImage"),
    printer_profile="Original Prusa i3 MK3S",
    print_profile="0.20mm QUALITY",
    material_profile="Prusament PLA",
)

slicer = PrusaSlicer(slicer_settings=settings)
```

## Project Structure

```
slicer_engine/
├── core/                    # Core utilities and schemas
│   ├── exceptions/          # Error classes
│   ├── schema/              # Base Pydantic models
│   ├── types/               # Type definitions
│   └── utils/               # Helper functions
├── engines/
│   ├── base/                # Abstract base classes
│   ├── common/              # Shared engine components
│   ├── orca_slicer/         # OrcaSlicer implementation
│   └── prusa_slicer/        # PrusaSlicer implementation
│       ├── common/          # Shared PS components
│       ├── fdm/             # FDM-specific code
│       └── sla/             # SLA-specific code
├── schemas/                 # Pydantic schemas for settings/results
└── utils/                   # Utility functions
```

## Development

```bash
# Clone repository
git clone https://forgejo.3dcra.eu/LayersFactory/slicer-engine.git
cd slicer-engine

# Install dependencies
uv sync --all-groups

# Run tests
pytest

# Run linting
ruff check .
ruff format .
```

## License

Proprietary - LayersFactory

## Author

Illia Bahlai - layersfactory@3dcra.eu
