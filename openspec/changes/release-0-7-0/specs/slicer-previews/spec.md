## Purpose

Produce and inspect model, archive-layer and G-code image previews.

## ADDED Requirements

### Requirement: Model previews

The system SHALL expose embedded 3MF thumbnails separately from newly rendered model PNG previews.

#### Scenario: Model previews

- **WHEN** a project contains an embedded thumbnail
- **THEN** the user can retrieve and distinguish it from a generated preview

### Requirement: Layer previews

The system SHALL produce PNG previews for selected SLA archive layers or ranges where supported.

#### Scenario: Layer previews

- **WHEN** a valid range of layers is requested
- **THEN** the resulting images correspond to that range

### Requirement: G-code previews

The system SHALL render G-code layer previews distinguishing extrusion, travel and materials when available.

#### Scenario: G-code previews

- **WHEN** a G-code layer contains extrusion and travel moves
- **THEN** the image distinguishes available move categories
