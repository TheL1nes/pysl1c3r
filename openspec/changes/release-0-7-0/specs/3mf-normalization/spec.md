## Purpose

Create and normalize 3MF projects for target slicers, apply material and color paint, and disclose unsupported or lost information.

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

### Requirement: Create a project from models

The system SHALL create a separate 3MF project from one or more input models using explicit typed objects, parts, transforms, plate assignments, material slots and supported printer settings. The output SHALL be readable by the selected supported target slicer, and the system SHALL preserve the input files.

#### Scenario: Create a multi-plate project

- **WHEN** multiple models are assigned to plates with transforms and materials
- **THEN** the created project preserves those assignments and can be opened in the selected supported slicer

#### Scenario: Unsupported project data

- **WHEN** the selected target cannot represent a requested project feature
- **THEN** the operation reports the unsupported feature rather than silently discarding it

### Requirement: Paint model regions

The system SHALL provide a typed API to apply, replace and remove material and color assignments on explicit regions of a model, including individual mesh triangles. It SHALL validate region and material references, preserve the geometry and unrelated assignments, and distinguish visual color from print material selection.

#### Scenario: Paint different regions

- **WHEN** different regions of an object are painted with different configured materials and colors
- **THEN** each region retains its intended assignment while unpainted regions remain unchanged

#### Scenario: Invalid painting request

- **WHEN** a region or material reference is invalid or ambiguous
- **THEN** the operation reports the error without modifying the original model or project

### Requirement: Export painted projects

The system SHALL persist supported painted regions and their material assignments in a 3MF project for the selected target slicer. It SHALL report unsupported or ambiguous mappings and preserve the source.

#### Scenario: Round-trip painted project

- **WHEN** a painted multi-material project is exported and reopened in a supported target slicer
- **THEN** the supported painted regions, materials, geometry, transforms and plate assignments are preserved
