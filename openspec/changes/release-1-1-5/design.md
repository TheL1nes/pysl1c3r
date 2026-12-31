# Design

## Context

The public process and filament groups serialize nested settings. Native configuration and archive metadata provide independent evidence of the resulting print. The preview currently uses Prusa's GCodeProcessor, which already recognizes Bambu feature markers.

## Goals / Non-Goals

Make requested, resolved and observed values distinguishable. Use native engines for slicing and path interpretation. Avoid new slicers, parallel configuration schemas and inferred claims about physical printability.

## Decisions

- Extend existing input models. Keep permissive vendor metadata isolated from user settings. Keep typed Python, CLI and settings-file behavior aligned. Test the generated field catalog against native configuration acceptance.
- Use the existing configuration merge path for resolution and execution. Preserve project settings unless explicitly overridden. Record source, conflicts and unavailable evidence. Compare observed settings after slicing. Give explicit slot settings priority over shared defaults.
- Keep full output compatible. Offer a compact summary and explicit settings export. Keep the existing tool and slicer command groups. Capture native diagnostics at their source and test actual process streams.
- Use validated archive entries and scoped temporary storage. Reuse native role handling and render the legend from the same palette as the layer. Reuse parsed moves for multiple views. Report unsupported native analysis explicitly.
- Deliver sequential GitLab MRs per coherent behavior. All belong to 1.1.5. Include regression tests and runnable examples with each change.

## Risks / Trade-offs

Strict inputs can expose callers relying on typos. Document corrected nesting and aliases. Missing metadata, skipped checks and unlabelled paths must stay distinguishable from success. Measure startup, peak memory and configuration overhead before and after refactoring. Check the image dependency on every supported wheel target.
