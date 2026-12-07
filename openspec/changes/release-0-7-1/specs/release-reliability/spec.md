# Spec Delta

## Purpose

Ensure production estimates and exported files remain reliable across supported backends and repeated jobs.

## ADDED Requirements

### Requirement: Regressions are resolved or reported
The package SHALL prevent confirmed regressions in material estimates and support generation or return a specific error when it cannot produce a valid result.

#### Scenario: Previously reported geometry
- **WHEN** a regression fixture is processed by its supported backend
- **THEN** the result is correct within the documented comparison tolerance or the operation reports its limitation

### Requirement: Consecutive jobs preserve process stability
Supported consecutive jobs SHALL complete without terminating the host process.

#### Scenario: Mixed jobs
- **WHEN** different supported jobs run in sequence in one process
- **THEN** each job completes or raises a documented error and subsequent jobs can run

### Requirement: Backend comparisons disclose discrepancies
Estimates and exported data SHALL be verified against the corresponding backend, with discrepancies and comparison conditions documented.

#### Scenario: Estimate and export comparison
- **WHEN** the same model and configuration are evaluated through estimate and export paths
- **THEN** measured differences and their applicable tolerances or unresolved causes are reported
