## Purpose

Access supported resin print archives and UVTools features inside the Python process.

## ADDED Requirements

### Requirement: Archive access

The system SHALL expose supported archive metadata, estimated time, previews and layer images through an in-process typed API without a CLI.

#### Scenario: Archive access

- **WHEN** a supported SLA archive is opened
- **THEN** the API returns available metadata and requested layer previews

### Requirement: Diagnostics and repair

The system SHALL expose supported archive diagnostics, conversions and explicit repairs while preserving the source archive.

#### Scenario: Diagnostics and repair

- **WHEN** a supported repair is requested
- **THEN** a separate output and report of performed changes are produced

### Requirement: Platform feasibility

The system SHALL support the selected in-process UVTools integration on Linux x86_64 and macOS arm64 with runtime dependencies documented.

#### Scenario: Platform feasibility

- **WHEN** a distribution is installed on a supported platform
- **THEN** supported archive operations work without launching a CLI
