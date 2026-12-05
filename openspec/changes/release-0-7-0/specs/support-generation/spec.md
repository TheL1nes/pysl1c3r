## Purpose

Generate and evaluate FDM and SLA supports consistently with backend capabilities.

## ADDED Requirements

### Requirement: Support settings

The system SHALL respect support configuration and supported painted regions for the selected slicer and technology.

#### Scenario: Support settings

- **WHEN** support generation or painted regions are configured
- **THEN** supports reflect the supported requested settings

### Requirement: Support geometry

The system SHALL check placement for disconnected islands and collisions without silently changing model dimensions.

#### Scenario: Support geometry

- **WHEN** a model contains nearby disconnected islands or overhangs
- **THEN** the result accounts for each detected component or reports the limitation

### Requirement: Consistent output

The system SHALL use consistent support geometry and accounting for estimates and exported results.

#### Scenario: Consistent output

- **WHEN** the same model and settings are estimated and exported
- **THEN** support quantities and geometry are consistent within documented tolerances
