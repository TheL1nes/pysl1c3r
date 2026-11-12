## Purpose

Expose reproducible material and time estimates with explicit attribution and units.

## ADDED Requirements

### Requirement: Time units

The system SHALL expose estimated print time and calculation time as numeric seconds.

#### Scenario: Time units

- **WHEN** an estimate completes
- **THEN** its time fields contain numeric seconds

### Requirement: Material attribution

The system SHALL provide total, model and support material estimates and attribute auxiliary and per-material consumption where supported.

#### Scenario: Material attribution

- **WHEN** a print contains support and auxiliary extrusion
- **THEN** available contributions are distinguished without inventing unavailable values

### Requirement: Backend comparison

The system SHALL calculate estimates without exporting G-code and document precision and differences from upstream slicers.

#### Scenario: Backend comparison

- **WHEN** an estimate is requested
- **THEN** the backend calculates it without writing a G-code export
