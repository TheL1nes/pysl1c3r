# Slice Diagnostics

## Purpose

Provide compact, trustworthy slice results and preserve the sources of diagnostics.

## ADDED Requirements

### Requirement: Warning aggregation

The system SHALL combine matching warnings from native results and 3MF metadata while retaining all sources and the plate identifier.

#### Scenario: Duplicate warning
- **WHEN** a warning has the same plate, code, level and message in both sources
- **THEN** the slice result reports it once with both sources

#### Scenario: Different plates
- **WHEN** the same warning occurs on different plates
- **THEN** the slice result reports them separately

### Requirement: Compact settings

The compact slice result SHALL include effective print settings needed to assess the print.

#### Scenario: FDM result
- **WHEN** compact output is requested for an FDM slice
- **THEN** it includes available layer height, nozzle, bed, temperatures, walls, infill and support distance
