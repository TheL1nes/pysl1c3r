# 1.0.0rc2

Orca restores the configured extrusion mode after filament-change macros that
leave it changed. Its perimeter-crossing cache is initialized before first use.
These fixes are included in the release candidate; published artifact
verification will be recorded in [distribution-verification.md](distribution-verification.md).

# 1.0.0rc1

This release candidate documents the public Python API, result units,
exceptions, backend limitations, and proposed compatibility policy. See the
[API overview and policy](../../../docs/api.md).

The published candidate wheels passed installation and backend smoke tests on
the claimed Linux x86_64 and macOS arm64 environments. See
[distribution-verification.md](distribution-verification.md) for artifact
hashes, tested versions and remaining limits.

Native dependency notices and source archives have been expanded and audited;
see [native-license-audit.md](native-license-audit.md) for the evidence and
remaining limitations. The terms of SDK-derived `objc2` bindings and complete
corresponding-source coverage have not been independently established.
