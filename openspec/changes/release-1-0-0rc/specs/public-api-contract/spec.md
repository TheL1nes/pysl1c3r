# Public API contract

## Purpose

Make the supported Python interface and compatibility guarantees clear and verifiable for downstream users.

## ADDED Requirements

### Requirement: Documented public interface
The distribution SHALL document its supported imports, operations, input and result models, defaults, units, exceptions and backend-specific limitations.

#### Scenario: Application uses a supported operation
- **WHEN** a user consults the public interface documentation
- **THEN** the user can determine its accepted inputs, returned values, units and documented failures.

### Requirement: Tested contract
The supported public interface SHALL have executable contract checks against installed distributions.

#### Scenario: A supported operation is exercised
- **WHEN** contract checks run on a supported distribution
- **THEN** the observable result types, units and documented errors are checked.

### Requirement: Compatibility policy
The project SHALL publish a compatibility policy defining the scope of its stable interface and how breaking changes and deprecations are communicated.

#### Scenario: A future change affects the stable interface
- **WHEN** a maintainer evaluates the change
- **THEN** the published policy identifies the compatibility and communication requirements.
