# Design

## Context

The wrappers already resolve upstream profiles, parse native warnings and use
Prusa's G-code processor for path analysis. The processor's aggregate path
lengths alone do not prove support accessibility or bed contact area.

## Goals / Non-Goals

**Goals:** Reuse backend data, preserve explicit configuration and report the
evidence and limitations of each check.

**Non-Goals:** Replace the slicers or present path-role labels as geometric proof.

## Decisions

- Resolve omitted profiles from the selected printer; retain explicit choices
  so incompatibilities remain visible.
- Aggregate identical warnings by plate, code, level and message; retain their
  original source and all contributing sources.
- Keep Python compatibility for renamed analysis attributes and document the
  JSON field changes.
- Reuse existing path parsing and preview rendering. Geometric checks require
  geometry-rich backend data and meaningful thresholds; unavailable checks stay
  explicitly unavailable until verified against known cases.

## Risks / Trade-offs

- Incomplete geometry can lead to unsafe conclusions → never report a skipped
  check as passed, and test positive and negative geometric examples.
- Different slicers may serialize profiles differently → test real projects and
  retain backend-specific settings.

## Migration Plan

Merge each tested change through GitLab, run release pipelines and publish 1.1.6
only once the scope and supported platform artifacts have been verified.
