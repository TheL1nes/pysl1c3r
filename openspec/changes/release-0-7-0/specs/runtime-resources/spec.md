## Purpose

Measure resource use and continuous operation on supported platforms.

## ADDED Requirements

### Requirement: Measurements

The system SHALL measure cold and warm execution time, CPU and peak memory for representative models on Linux and macOS.

#### Scenario: Measurements

- **WHEN** a benchmark runs on a supported platform
- **THEN** it records workload, platform, timings and peak resource usage

### Requirement: Continuous operation

The system SHALL complete repeated representative operations and recover from reported errors without unbounded resource growth.

#### Scenario: Continuous operation

- **WHEN** at least 30 representative operations run in one process
- **THEN** measurements and failures are recorded and subsequent valid operations remain usable

### Requirement: Cancellation limits

The system SHALL report supported cancellation and timeout behavior without claiming unsafe forced termination.

#### Scenario: Cancellation limits

- **WHEN** a native operation has no safe in-process cancellation
- **THEN** the documented API states that limitation
