## Purpose

Inspect 3MF projects and expose print-related information without slicing.

Inspection preserves source transforms and composes component transforms in the root model unit. Missing plate metadata does not imply a single plate; unresolved and ambiguous references remain explicit. Mesh geometry is not retained during structure inspection.

## ADDED Requirements

### Requirement: Project structure

The system SHALL identify objects, parts, plates and their transforms in Bambu Studio and PrusaSlicer projects.

#### Scenario: Project structure

- **WHEN** a supported project contains multiple plates and transformed objects
- **THEN** typed project data preserves plate assignments and effective transforms

### Requirement: Materials and metadata

The system SHALL expose available printer, material, color and extruder assignments, distinguishing visual colors and unknown values.

#### Scenario: Materials and metadata

- **WHEN** visual colors and filament assignments differ
- **THEN** the result distinguishes them without inventing missing assignments

### Requirement: Safe inspection

The system SHALL expose embedded previews and saved estimates without slicing and reject unsafe or malformed archives.

#### Scenario: Safe inspection

- **WHEN** an archive contains an unsafe path or malformed project data
- **THEN** inspection fails without writing outside its destination
