# Proposal

## Why

Before a release candidate, users need a clear, tested public contract and evidence that the packages and native dependency notices match the platforms actually supported.

## What Changes

- Inventory, document and test the public API, result units, exceptions and existing backend limitations; present compatibility policy decisions for review.
- Verify installation and operation of release artifacts on each claimed platform and document unsupported or unverified platforms.
- Audit the distributions and native dependency licenses and notices, correcting confirmed omissions.
- Publish the release candidate only after its CI and actual published artifacts are verified.

## Capabilities

### New Capabilities

- `public-api-contract`: The documented and tested public interface and compatibility guarantees.
- `distribution-assurance`: Verified platform support, package installation and native dependency notices.

### Modified Capabilities

None.

## Impact

Public documentation, contract tests, packaging and release CI may change. Existing public behavior remains in place unless a separately reviewed compatibility decision requires otherwise. UVTools is not a dependency.
