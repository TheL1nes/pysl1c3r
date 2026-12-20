# Tasks

## 1. Executable and configuration

- [ ] 1.1 Add Typer and the `pysl1c3r` console entry point; verify installed `pysl1c3r --help` and `uv tool run pysl1c3r --help`.
- [ ] 1.2 Accept structured settings through the exact existing Pydantic models; test defaults, constraints, nested values, errors and schema discovery against the Python API.

## 2. Slicer operations

- [ ] 2.1 Expose Prusa FDM and SLA operations through the common interface; test supported operations, settings and failures with existing fixtures and document examples.
- [ ] 2.2 Expose Orca operations through the same interface; test supported operations, settings and failures with existing fixtures and document examples.
- [ ] 2.3 Expose Dragonfruit operations through the same interface; test supported operations, settings and failures with existing fixtures and document examples.
- [ ] 2.4 Expose backend-specific capabilities without inventing unsupported ones; test discoverability and unsupported-operation errors for each backend.

## 3. Output and integration

- [ ] 3.1 Serialize results with the existing result models, report output paths and return clear nonzero errors; test JSON output and failures.
- [ ] 3.2 Document installation, help, settings and runnable examples for each backend; execute the documented examples.
- [ ] 3.3 Run repository lint, type and coverage checks and installed-wheel integration tests across supported platforms; record results.
