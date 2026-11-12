## Purpose

Normalize 3MF projects for target slicers and disclose information loss.

## ADDED Requirements

### Requirement: Project conversion

The system SHALL produce a separate normalized project retaining geometry, transforms, parts, plates, colors, paint and equivalent settings when supported.

#### Scenario: Project conversion

- **WHEN** a Bambu project is normalized for a supported target
- **THEN** the source remains unchanged and supported data is preserved

### Requirement: Loss reporting

The system SHALL report unsupported or lost information.

#### Scenario: Loss reporting

- **WHEN** the target cannot represent an input feature
- **THEN** the result identifies the affected feature and loss
