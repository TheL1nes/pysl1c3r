## Purpose

Orient and arrange models while preserving explicit transformation semantics.

## ADDED Requirements

### Requirement: Orientation

The system SHALL support automatic orientation and an explicitly requested 45-degree rotation around Z followed by centering.

#### Scenario: Orientation

- **WHEN** automatic orientation and a 45-degree Z rotation are requested
- **THEN** the operations are applied in that order and the result is centered

### Requirement: Arrangement

The system SHALL arrange objects on supported plates within printer bounds and report models that cannot be placed.

#### Scenario: Arrangement

- **WHEN** objects cannot fit on the available plates
- **THEN** the result identifies placement failure without silently changing dimensions
