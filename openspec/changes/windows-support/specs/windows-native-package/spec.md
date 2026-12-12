# Windows Native Package

## Purpose

Enable the existing Python package to run natively on supported Windows systems with its native slicer backends.

## ADDED Requirements

### Requirement: Native Windows wheel

The project SHALL provide a Python 3.12 x86-64 Windows wheel containing Prusa FDM, Prusa SLA, Orca and Dragonfruit backends and their required native libraries.

#### Scenario: Install on a supported Windows host

- **WHEN** a user installs the wheel in a clean supported Windows environment
- **THEN** the package imports and all four engines run without a compiler, slicer executable or Linux emulation

### Requirement: Existing wrapper capabilities

Windows SHALL preserve the existing public API and supported model formats, including STEP, with the same configuration and result contracts.

#### Scenario: Slice and export on Windows

- **WHEN** a user estimates, slices and exports supported models with the installed wheel
- **THEN** the corresponding engine returns the existing typed results and produces usable output files

### Requirement: Verified distribution

The project SHALL verify the actual Windows wheel with Windows Python under Wine in Linux CI before publication. Documentation SHALL state that native Windows has not been tested.

#### Scenario: Release verification

- **WHEN** a release includes a Windows wheel
- **THEN** CI installs that wheel in a clean environment and passes import, engine, STEP and output-file tests
- **AND** the release records the Wine version, Linux host, architecture, Python version and artifact hash

#### Scenario: Wine verification unavailable

- **WHEN** the Windows wheel cannot be built or its Wine tests do not pass
- **THEN** the project does not publish the unverified wheel
