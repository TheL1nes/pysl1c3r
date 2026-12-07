# Design

## Context

Published 0.7.0 wheels passed Linux and macOS tests. Several open reports describe older builds and require verification against the release.

## Goals / Non-Goals

Use the existing APIs and regression fixtures; avoid unrelated API redesign and UVTools integration.

## Decisions

Reproduce each applicable issue on the published wheels before modifying code. Compare with upstream using matching settings and isolate crash tests in subprocesses. Retain measured tolerances rather than assuming byte-identical output across platforms.

## Risks / Trade-offs

Native behavior and memory use vary by workload; record fixtures, platform, duration and uncertainty instead of claiming universal guarantees.
