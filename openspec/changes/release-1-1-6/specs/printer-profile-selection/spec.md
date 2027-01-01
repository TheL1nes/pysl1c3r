# Printer Profile Selection

## Purpose

Select compatible process and filament defaults for the chosen printer while preserving explicit settings.

## ADDED Requirements

### Requirement: Printer defaults

The system SHALL use default process and filament profiles defined by the selected printer when they are not explicitly supplied.

#### Scenario: Explicit printer without a filament
- **WHEN** a supported printer is selected without a filament profile
- **THEN** its compatible default filament is used

#### Scenario: Explicit incompatible filament
- **WHEN** a filament incompatible with the selected printer is supplied
- **THEN** validation reports the incompatibility
