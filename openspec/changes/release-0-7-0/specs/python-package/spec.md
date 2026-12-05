## Purpose

Provide the renamed Python distribution with explicit public API contracts.

## ADDED Requirements

### Requirement: Package name

The distribution and Python import package SHALL be named pysl1c3r in release 0.7.0.

#### Scenario: Package name

- **WHEN** a user installs the 0.7.0 distribution
- **THEN** the documented pysl1c3r imports load the published package

### Requirement: API structure

The system SHALL retain existing slicer abstractions, typed settings and results, and separate FDM and SLA workflows during migration.

#### Scenario: API structure

- **WHEN** a backend operation is invoked through the public API
- **THEN** component delegation and the typed contract are preserved

### Requirement: Migration

The release SHALL document migration from slicer-engine, including the chosen policy for existing imports and dependencies.

#### Scenario: Migration

- **WHEN** an existing user upgrades to 0.7.0
- **THEN** migration instructions identify required changes and the compatibility policy
