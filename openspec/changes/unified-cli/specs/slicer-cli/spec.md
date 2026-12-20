# Slicer CLI

## Purpose

Provide a consistent command-line interface to the existing slicer backends and their supported operations.

## ADDED Requirements

### Requirement: Installable executable
The distribution SHALL provide a `pysl1c3r` executable with discoverable help.

#### Scenario: Run as a uv tool
- **WHEN** a user runs `uv tool run pysl1c3r --help`
- **THEN** the CLI displays available commands and exits successfully.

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
