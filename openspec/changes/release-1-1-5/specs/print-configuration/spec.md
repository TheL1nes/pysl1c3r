# Spec Delta

## Purpose

Make the print request verifiable across interfaces.

## ADDED Requirements

### Requirement: Validate every public input
The system SHALL reject unknown, misplaced, invalid or unsupported user fields before slicing across all backends, including nested settings, defaults and assignment.

#### Scenario: Misplaced supports
- **WHEN** a caller supplies enable_support at the process root
- **THEN** validation identifies the field and the supported nested location
- **AND** no output is produced

#### Scenario: Native option mismatch
- **WHEN** a setting has a different native key or no native equivalent
- **THEN** the engine receives the documented equivalent or the caller gets an explicit field-specific error

### Requirement: Resolve and compare print settings
The system SHALL expose effective values, sources, overrides and conflicts through resolve_configuration and the CLI, including process identity and independent AMS slots. It SHALL allow filtered schema lookup and comparison of variants.

#### Scenario: Explicit settings override project values
- **WHEN** a project is sliced with a slot-specific temperature and a support override
- **THEN** other slots retain their values and the report compares requested and observed settings
- **AND** unavailable evidence is marked unknown

#### Scenario: Compare two variants
- **WHEN** users compare two profiles for one model
- **THEN** the report shows setting, time and material differences without overwriting outputs
