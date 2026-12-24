# Slicer CLI

## Purpose

Provide a consistent command-line interface to the existing slicer backends and their supported operations.

## ADDED Requirements

### Requirement: Installable executable
The distribution SHALL provide a `pysl1c3r` executable with discoverable help.

#### Scenario: Run as a uv tool
- **WHEN** a user runs `uv tool run pysl1c3r --help`
- **THEN** the CLI displays available commands and exits successfully.

### Requirement: Runnable uv tool examples
Documentation SHALL provide runnable `uv tool run pysl1c3r` examples for each supported backend and its common operations.

#### Scenario: Follow a documented example
- **WHEN** a user runs a documented example with the stated input files and settings
- **THEN** it performs the documented operation without a separate installation step.

### Requirement: Common slicer interface
The CLI SHALL expose the existing operations of Prusa FDM, Prusa SLA, Orca and Dragonfruit under one consistent interface, preserving backend-specific capabilities.

#### Scenario: Slice with a selected backend
- **WHEN** a user selects a supported backend, provides valid inputs and invokes slicing
- **THEN** the CLI performs the corresponding Python API operation and reports its output.

#### Scenario: Unsupported backend operation
- **WHEN** a user requests an operation that the selected backend does not support
- **THEN** the CLI reports the limitation and exits unsuccessfully.

### Requirement: Existing configuration contracts
CLI configuration SHALL be validated using the same Pydantic models as the selected Python API operation, with its defaults and constraints.

#### Scenario: Invalid settings
- **WHEN** input violates a model constraint
- **THEN** the CLI identifies the invalid setting and exits unsuccessfully without running the operation.

#### Scenario: Default settings
- **WHEN** optional settings are omitted
- **THEN** the CLI uses the corresponding Python API defaults.

### Requirement: Structured results and errors
The CLI SHALL expose operation results and failures in a form suitable for automation without hiding slicer errors.

#### Scenario: Estimate as JSON
- **WHEN** an estimate succeeds and JSON output is requested
- **THEN** the output represents the existing result model and the exit status is zero.

#### Scenario: Slicer failure
- **WHEN** a backend operation fails
- **THEN** the CLI reports the error and returns a nonzero exit status.

### Requirement: Automatic backend selection
The Python `Slicer` and `slicer auto` CLI SHALL select a backend from a supported explicitly supplied printer profile or a printer recorded in a 3MF project, validate compatibility and reject missing, conflicting or unknown selections. Explicit settings SHALL override the project's settings; all other settings SHALL be preserved.

#### Scenario: Missing selection
- **WHEN** neither a supported printer nor a project with an identifiable printer is supplied
- **THEN** the operation fails without slicing.

#### Scenario: Explicit settings and project settings
- **WHEN** a project records a printer and print settings and a layer height is supplied explicitly
- **THEN** the project printer selects the backend, the supplied layer height overrides the project value, and other project settings remain in effect.

#### Scenario: Conflicting printer
- **WHEN** an explicitly supplied printer conflicts with the printer recorded in a project
- **THEN** the operation fails without silently replacing the project printer.

### Requirement: Tools and material colors
The CLI SHALL expose 3MF inspection, preview extraction and replacement, saved estimate reading and updating in existing Orca or Bambu slice metadata, normalization and painting, G-code previews and model preparation under `tool`, and project creation under supported slicers. Model thumbnail generation SHALL render colors assigned in 3MF projects.

#### Scenario: Colored project
- **WHEN** a project contains distinct painted material regions
- **THEN** its generated thumbnail renders those regions in their assigned colors.

### Requirement: Backend options
Explicit backend commands SHALL expose settings based on their existing Pydantic models. Automatic commands SHALL use a typed common settings model shared with the Python `Slicer`.

#### Scenario: Matching CLI and Python settings
- **WHEN** the same settings are supplied through CLI and Python
- **THEN** the same backend model constraints and values apply.
