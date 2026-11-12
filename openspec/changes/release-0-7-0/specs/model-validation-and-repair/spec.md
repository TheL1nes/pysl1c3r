## Purpose

Validate model printability and configurations before slicing and provide explicit repair.

## ADDED Requirements

### Requirement: Geometry validation

The system SHALL report malformed geometry, holes, non-manifold edges, incorrect orientation and disconnected components when detectable.

#### Scenario: Geometry validation

- **WHEN** a model has an open or non-manifold mesh
- **THEN** validation returns typed findings with severity and identifies performed and skipped checks

### Requirement: Configuration validation

The system SHALL validate a model against a specified printer and material configuration, including build volume, without slicing.

#### Scenario: Configuration validation

- **WHEN** a model exceeds the configured build volume
- **THEN** validation reports the incompatibility without slicing

### Requirement: Explicit repair

The system SHALL repair only when requested, write a separate result and report changes and unresolved findings.

#### Scenario: Explicit repair

- **WHEN** repair of a damaged input is requested
- **THEN** the original remains unchanged and the result describes attempted fixes
