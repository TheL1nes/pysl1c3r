# Design

## Context

The package currently exports five engine names and includes native Prusa, Orca and Dragonfruit backends. The README documents tested Linux x86_64 and macOS arm64 wheels and explicitly marks Intel macOS as unverified. Python support is limited to 3.12. Existing 0.7.1 comparisons record backend variability and external TBB limitations.

## Goals / Non-Goals

**Goals:** Define the supported surface from observed behavior, test it on installed wheels, and retain evidence for platform and license claims.

**Non-Goals:** Rewrite existing abstractions, add UVTools, claim untested platforms, or decide a breaking public API change without review.

## Decisions

- Inventory existing imports, models and failures before proposing compatibility guarantees. A new wrapper or wholesale API redesign would make compatibility harder to assess.
- Treat API policy and any change to existing behavior as design decisions requiring user review; document uncertainties instead of promising unverified guarantees.
- Validate actual published artifacts on each claimed platform, with source and CI evidence. A successful build alone does not demonstrate installability or runtime behavior.
- Audit included dependencies and notices against their pinned sources and packaged contents. Preserve the existing package and build layout.
- Keep the distribution under AGPL-3.0-or-later; bundled dependencies retain their own license terms.

## Risks / Trade-offs

- Native backend behavior and upstream versions can vary → document observed limits and check representative results instead of guaranteeing exact numerical identity.
- External machines or artifacts may be unavailable → record the missing evidence and leave the relevant release task incomplete.
- License obligations can differ by dependency and distribution → retain provenance and flag uncertain obligations for review.

## Migration Plan

Deliver one complete task at a time through a reviewed MR, then publish an RC only after required CI and release artifact checks pass. Existing consumers remain on their previous version if a candidate fails verification.
