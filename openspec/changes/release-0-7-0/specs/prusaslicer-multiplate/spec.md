## Purpose

Expose plate selection and plate-specific results for PrusaSlicer workflows.

## ADDED Requirements

### Requirement: Multiple plates

The system SHALL retain plate assignments and allow selection and processing of supported project plates.

#### Scenario: Multiple plates

- **WHEN** a project has more than one supported plate
- **THEN** results correspond to the requested plates

### Requirement: Technology limitations

The system SHALL report unsupported plate operations for the selected FDM or SLA backend explicitly.

#### Scenario: Technology limitations

- **WHEN** the selected technology cannot process a requested plate operation
- **THEN** the operation returns a specific unsupported-operation error
