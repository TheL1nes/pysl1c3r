## Purpose

Support OrcaSlicer material feeders, assignments and multiple plates.

## ADDED Requirements

### Requirement: Material assignments

The system SHALL represent material slots, MMU or AMS configuration, object and part assignments, colors and purge settings as explicit typed settings.

#### Scenario: Material assignments

- **WHEN** different parts are assigned to different feeder slots
- **THEN** assignments are preserved for slicing

### Requirement: Plate selection

The system SHALL preserve and allow selection of individual project plates and return plate-specific results.

#### Scenario: Plate selection

- **WHEN** a multi-plate project is processed
- **THEN** the result identifies each requested plate and its objects

### Requirement: Material accounting

The system SHALL report per-plate and per-material usage including purge when available, distinguishing unavailable values from zero.

#### Scenario: Material accounting

- **WHEN** a project uses multiple materials and purge
- **THEN** available material and purge amounts are attributed to the relevant plate
