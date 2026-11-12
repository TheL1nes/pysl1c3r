## Purpose

Provide explicit printer and material profiles with verified sources.

## ADDED Requirements

### Requirement: Verified profiles

The system SHALL provide verified profiles for Prusa CORE One+ with Prusament PLA and the requested Photon and Phrozen SLA printers with the selected resin.

#### Scenario: Verified profiles

- **WHEN** a supported printer and material profile is selected
- **THEN** dimensions, process parameters and material properties match the identified manufacturer source

### Requirement: Unknown parameters

The system SHALL identify unavailable or unverified values instead of presenting guesses as manufacturer recommendations.

#### Scenario: Unknown parameters

- **WHEN** a manufacturer does not specify a required parameter
- **THEN** the profile identifies the missing value and its provenance
