# Spec Delta

## Purpose

Inspect sliced files without manual extraction.

## ADDED Requirements

### Requirement: Archive and layer preview
The system SHALL read plain G-code and sliced 3MF, require explicit selection for multiple plates and distinguish model, support, support interface, travel and unknown roles. CLI PNGs SHALL include a matching legend by default.

#### Scenario: Single tool, multiple features
- **WHEN** one tool extrudes model walls, supports and support interfaces
- **THEN** feature mode shows distinct colors with labels for the layer's categories
- **AND** tool coloring and hiding the legend remain available

### Requirement: Multi-layer and spatial inspection
The system SHALL provide travel and role filters, adjacent overlays, layer grids, isometric views, sections and speed and flow coloring using native move data.

#### Scenario: Inspect contact layers
- **WHEN** the user selects support interfaces across several layers
- **THEN** the output identifies the layers and excludes hidden roles from both the view and legend

### Requirement: Native analysis
The system SHALL expose G-code and support analysis for critical layers, unsupported islands, support accessibility, bridge lengths and bed contact with explicit coverage and limitations.

#### Scenario: Missing analysis evidence
- **WHEN** the backend cannot assess support removal
- **THEN** the report identifies this limitation and makes no claim that removal is feasible
