# Toolpath Inspection

## Purpose

Help users inspect toolpaths and identify print risks without presenting unsupported checks as successful.

## ADDED Requirements

### Requirement: Accurate analysis names

The system SHALL distinguish toolpath length from consumed filament and identify inspection layers without claiming they are defective.

#### Scenario: Inspection layers
- **WHEN** a layer contains a bridge, support interface or overhang path
- **THEN** it is listed for inspection without being labelled a confirmed failure

### Requirement: Inspection preview

The CLI SHALL generate a preview of selected inspection layers and explain when the selection exceeds its rendering limit.

#### Scenario: Automatic preview
- **WHEN** automatic inspection is requested and layers fit the rendering limit
- **THEN** the CLI writes a labelled preview of those layers

### Requirement: Geometric checks

The system SHALL identify unsupported islands, bed contact area, long bridges and support accessibility from sufficient geometric evidence.

#### Scenario: Insufficient evidence
- **WHEN** the input or backend does not provide the evidence needed for a check
- **THEN** the check is reported as unavailable rather than passed
