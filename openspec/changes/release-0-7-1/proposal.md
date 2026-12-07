# Proposal

## Why

Before a stable release, verify reported defects and the correctness and reliability of the published 0.7.0 package.

## What Changes

- Reproduce relevant open issues on published artifacts, fix confirmed defects and record evidence for each disposition.
- Test mixed consecutive workloads, native process failures and memory behavior on Linux and macOS.
- Compare estimates and exported files with the corresponding backend, and resolve or document observed discrepancies.

## Capabilities

### New Capabilities

- `release-reliability`: Verified regression handling, sustained operation and backend consistency.

### Modified Capabilities

None.

## Impact

Native backends, bindings, regression tests and release documentation. UVTools is outside scope.
