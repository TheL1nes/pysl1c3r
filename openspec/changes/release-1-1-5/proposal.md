# Proposal

## Why

In 1.1.4 an incorrectly nested request for tree supports can become an empty configuration. Five Orca settings pass validation but fail in the engine. Native output can corrupt JSON. Users need to verify what was applied before relying on a print file.

## What Changes

Deliver the entire audit scope in 1.1.5. Reject invalid requests early, expose effective settings and warnings, make automation reliable, and add visual and quantitative print inspection. Keep the existing Python backends and the two CLI command groups.

## Capabilities

### New Capabilities

- `print-configuration` covers input validation, resolution, material slots and comparison.
- `slicer-diagnostics` covers validation completeness, machine-readable results, warnings and file handling.
- `toolpath-inspection` covers archive input, previews, legends and native analysis.

### Modified Capabilities

None.

## Impact

Public Pydantic inputs, CLI, native bindings, tests, documentation and wheel builds change together. Previously ignored inputs become explicit errors. Existing valid calls and full JSON results remain supported.
