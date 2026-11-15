# Dragonfruit source rebuild

On Linux x86_64, a source bundle was assembled from `src/native/dragonfruit`
at project commit `4e39f3a51f614b7155294d0fdbd249c94258844a`. The directory
includes the locally adapted Dragonfruit source and the upstream revisions in
`core/SOURCES.json`. Cargo vendored 162 registry packages from the checked-in
`Cargo.lock`; the lockfile SHA-256 was
`71b30c37921ba19e719e970c619063a8a5a5e37dc16ca8a61e4903cc17a193dc`.

The resulting local archive was 33 MiB, SHA-256
`d5e56f439f84709f43c125ef80047da371cb99f4b38abe21407142366c1b1790`.
After extraction into a different directory, every project file other than the
added Cargo configuration matched the checkout. With an empty `CARGO_HOME`,
Rust 1.97.0, Python 3.12 and Cargo's `--offline --locked` options, a fresh
build ran all 22 Rust library tests successfully. The test used the Linux C
compiler and system libraries; it did not produce or verify a release wheel.

The bundle can be prepared from the repository root with Cargo and `tar`:

```sh
mkdir -p /path/to/source-bundle
cp -R src/native/dragonfruit /path/to/source-bundle/project
cd /path/to/source-bundle/project
cargo vendor --locked ../vendor
mkdir -p .cargo
cat > .cargo/config.toml <<'EOF'
[source.crates-io]
replace-with = "vendored-sources"

[source.vendored-sources]
directory = "../vendor"
EOF
cd ..
tar -czf dragonfruit-sources.tar.gz project vendor
```

On the receiving machine, extract the archive, enter `project` and run
`cargo test --offline --locked --lib` with a Rust toolchain, Python development
environment and C build tools installed. Cargo reads its configuration from
the working directory; invoking it from elsewhere with only `--manifest-path`
does not select this configuration. Archive timestamps and file ordering are
not normalized, so rebuilding the archive need not yield the recorded hash.

This is an unpublished experiment, not an automated release artifact. It
does not include the Python package, Prusa, Orca, UVTools or their dependencies,
and does not establish license compliance. Release source availability,
license review, reproducible wheels and macOS validation remain open.
