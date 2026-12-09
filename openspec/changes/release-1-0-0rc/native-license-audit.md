# Native license audit in progress

The published 0.7.1 Linux wheel contains 84 shared libraries in
`pysl1c3r/engines/lib`. Each matched a specific Ubuntu 24.04 binary by SHA-256;
the corresponding package notices and versions are listed in the additional
native notices. The published macOS arm64 wheel contains four additional
Homebrew libraries; their versions and code sections matched packages on the
runner. Those observations cover the two examined wheels, not future builds.

The Rust normal dependency trees for both targets include 120 external crate
versions. Notices from the matching crates.io sources are included, with
version-specific fallbacks for crates that omit their own notice. A dependency
tree alone does not establish what code was retained in the final binding.

A local wheel built from the published Linux native binaries and the source
distribution both contained all added notice files, checked byte for byte
against the repository. This verifies packaging, not the completeness of the
notices or the provenance of a future release build.

Prusa notices from an earlier source and build investigation are included as
supplementary information. They do not prove which dependencies are present in
these release artifacts. The upstream `objc2` explanation raises an unresolved
question about Apple SDK-derived bindings. On the published macOS 0.7.1 wheel,
`nm` shows defined GMP, MPFR and NLopt symbols in both Prusa and Orca bindings;
`otool -L` lists none of those libraries as dynamic dependencies. Both
bindings also contain Open CASCADE symbols, including `STEPControl_Reader`,
without a dynamically linked Open CASCADE library. Its license and exception
need separate review. An earlier macOS investigation did not establish
sufficient source or relinking arrangements. The published 0.7.1 sdist
contains no `.o` or `.a` files and no
`gmp.h`, `mpfr.h` or `nlopt.h` files. Orca and Prusa static dependencies, source
availability and redistribution terms still require review. Do not treat the
presence of notice files as a complete legal or source-distribution audit.

A macOS candidate builds GMP 6.2.1, MPFR 4.2.1 and NLopt 2.5.0 as dynamic
libraries. The Prusa and Orca wheels contain all three; `otool` and `nm`
confirmed both bindings reference them dynamically without defined symbols
from those libraries. Prusa FDM, Prusa SLA and Orca STEP tests passed after
replacing all three with separate builds of the same sources using different
optimization flags. The replacement MPFR library's GMP path was adjusted for
the wheel layout. This
does not establish that every compatible modification can be substituted or
resolve other licensing questions. The candidate macOS wheel and sdist include
the matching upstream source archives; their contents and SHA-256 values were
checked. A combined candidate wheel passed the macOS suite (498 passed, three
skipped, 100% coverage) and Pyright (no errors, one binding-source warning).
Release CI and published artifacts still require verification.
