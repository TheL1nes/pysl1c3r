# Spec Delta

## Purpose

Keep CLI and Python results usable by automation.

## ADDED Requirements

### Requirement: Machine-readable results and diagnostics
JSON mode SHALL produce exactly one JSON document on stdout, send diagnostics to stderr and return a nonzero status on failure. Results SHALL surface native and 3MF warnings with source, level, code and message. Errors SHALL expose stable codes, stage, backend, relevant field and retryability.

#### Scenario: Successful archive with a warning
- **WHEN** slice_info.config contains warning 1000C001
- **THEN** the caller sees the warning without any automatic temperature adjustment
- **AND** compact output retains the warning, printer, material, time, mass, support information and files

#### Scenario: Native logging
- **WHEN** a native operation emits a diagnostic
- **THEN** a subprocess can parse stdout as one JSON document even on error

### Requirement: Explicit validation coverage
Validation SHALL distinguish passed, partial, failed and unsupported checks and expose strict mode and required checks.

#### Scenario: Required check was skipped
- **WHEN** supports are required and the backend skips support validation
- **THEN** the CLI fails with VALIDATION_INCOMPLETE and lists the missing check

### Requirement: Safe output and progress
The CLI SHALL check temporary storage and target conflicts before slicing, require explicit overwrite, preserve existing files on failure and clean up partial results. It SHALL report available progress independently of result data.

#### Scenario: Filesystem lacks hard links
- **WHEN** writing to a destination without hard link support
- **THEN** output obeys the same overwrite and cleanup guarantees
