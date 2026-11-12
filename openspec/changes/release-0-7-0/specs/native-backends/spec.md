## Purpose

Maintain reproducible native slicer versions and supported platform distributions.

## ADDED Requirements

### Requirement: Pinned sources

The system SHALL pin and record verified upstream revisions and licenses for PrusaSlicer, OrcaSlicer and Dragonfruit.

#### Scenario: Pinned sources

- **WHEN** a native backend is built
- **THEN** its source revision and license are traceable

### Requirement: Supported capabilities

The system SHALL retain STEP support, generated schemas, native estimate patches and backend-specific builds across upgrades.

#### Scenario: Supported capabilities

- **WHEN** a backend version is upgraded
- **THEN** supported operations and generated schemas are validated against the upgraded source

### Requirement: Platform artifacts

The system SHALL build and test the distribution on Linux x86_64 and macOS arm64.

#### Scenario: Platform artifacts

- **WHEN** release artifacts are prepared
- **THEN** platform-specific packages load and pass relevant native integration tests
