# Proposal

## Why

The 1.1.5 audit found incompatible default profiles and ambiguous or repeated
diagnostics. Print inspection also needs evidence-based geometry checks.

## What Changes

- Resolve default process and filament profiles from the selected printer.
- Aggregate duplicate warnings and show effective print parameters in compact output.
- **BREAKING**: Name toolpath lengths and layers to inspect according to their actual meaning in JSON.
- Provide inspection previews and reliable geometric checks for islands, bridges,
  bed contact and support accessibility; report unsupported checks explicitly.
- Verify the supported release builds before publishing 1.1.6.

## Capabilities

### New Capabilities

- `printer-profile-selection`: Select compatible defaults without overriding explicit settings.
- `slice-diagnostics`: Aggregate warnings and report effective settings.
- `toolpath-inspection`: Explain and inspect print paths and geometric risks.

### Modified Capabilities

None.

## Impact

Orca profile resolution, result schemas, G-code analysis, CLI, documentation,
tests and release automation. Existing backend APIs remain available.
