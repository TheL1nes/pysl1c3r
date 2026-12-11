# Distribution assurance

## Purpose

Give users reliable platform support information and the license notices required for distributed dependencies.

## ADDED Requirements

### Requirement: Verified platform support
The project SHALL claim support only for platform, architecture, Python and system-version combinations verified with the actual distribution.

#### Scenario: An untested platform is considered
- **WHEN** no successful installation and runtime verification exists for a platform combination
- **THEN** the project identifies it as unverified rather than supported.

### Requirement: Installable release artifacts
Each published wheel for a supported platform SHALL install in a clean environment and run representative operations without build tools or UVTools.

#### Scenario: A user installs a release wheel
- **WHEN** the published wheel is installed in a clean supported environment
- **THEN** representative operations for its included backends run successfully.

### Requirement: Dependency license notices
The release distributions SHALL include the applicable native dependency license texts and notices and identify their provenance.

#### Scenario: A distribution is audited
- **WHEN** a release artifact is inspected
- **THEN** included native dependencies can be matched to their required license texts and notices.
