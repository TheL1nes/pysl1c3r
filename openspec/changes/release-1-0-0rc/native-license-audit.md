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

The published 0.7.1 macOS Orca binding also contains statically linked
`libnoise` 1.0 symbols. The pinned source declares LGPL 2.1 or later. A local
candidate wheel links it dynamically and contains the corresponding source
archive and notices, checked against the repository. Orca sliced a model with
Perlin fuzzy skin after replacing the packaged library with a separate build
using `-O1`; the dynamic loader confirmed that it loaded the replacement.
The candidate wheel SHA-256 was
`f594640e08de7ecb91db1e1b8faa8e2fafb479e8aaa2e317783bd07958b189b3`.
It passed 502 macOS tests with three skips and 100% coverage; Pyright reported
no errors and one binding-source warning. A subsequent candidate removed a
duplicate LGPL text and instead references the identical existing notice. Its
wheel SHA-256 is
`1fc68011fc6f89ba73ae276065e95caad56a6d6509921740a46fdcd07af1ebb7`;
all 17 native files match the tested wheel byte for byte, and ten focused
macOS tests passed. This verifies one compatible replacement, not every
modification. Release CI and published artifacts still require verification.

A separate local experiment linked the Prusa binding to shared Open CASCADE
7.6.1 libraries. STEP import, estimates, slicing and project export passed for
both FDM and SLA when Orca retained its static Open CASCADE. A separate Orca
binding was built with shared Open CASCADE 8.0.1. With both shared versions
loaded in one process, Prusa STEP import crashed with a bus error. The crash
occurred in Open CASCADE 7.6.1 sequence cleanup. Both versions export 20
identically named weak symbols from `TKernel`; whether coalescing those symbols
caused the crash has not been established. Setting Python's dynamic loading
flags to `RTLD_NOW | RTLD_LOCAL` did not prevent the crash. The shared Open
CASCADE experiment is not included in the candidate wheel and is not ready
for distribution. A separate local experiment preloaded both versions' 80
shared libraries individually with local visibility in dependency order;
the mixed-backend STEP and fuzzy-skin tests then passed. Preloading only the
two `TKernel` libraries did not prevent the crash. This experiment is not an
implementation: when Open CASCADE 8's `TKernel` was loaded globally before
the local preloads, the mixed-backend STEP test still crashed. Preloading is
therefore not safe for a process that may already contain Open CASCADE. A
broader test run also crashed in child processes that did not preload the
libraries; other failures came from testing an incomplete experimental
overlay rather than a packaged wheel.
Rebuilding only Open CASCADE 8's `TKernel` with hidden inline symbols also
did not prevent the crash, despite reducing its weak exports from 51 to zero;
the dynamic loader confirmed that this rebuilt library was used. Rebuilding
the entire Open CASCADE 8 set with hidden inline symbols passed the same
mixed-backend STEP and fuzzy-skin tests without preloading. The tests also
passed when Open CASCADE 7's `TKernel` had been loaded globally first. An
experimentally assembled and delocated macOS wheel passed these focused tests
without `DYLD_LIBRARY_PATH`; its SHA-256 is
`74dbe39cf3a7e993ddec434daa0f1961938b758492836b3ea9dfdcbd134dc33e`.
This wheel is approximately 77 MiB versus 63 MiB for the preceding candidate.
It is not a release build; broader testing and reproducible packaging remain.
The manual assembly puts dynamic libraries in a shared directory; the two
tests for the production per-backend `.dylibs` layout fail on this wheel.
A second experimental wheel was assembled from separately delocated Prusa and
Orca bindings, matching the CI library layout. Its SHA-256 is
`fc983dd560e937069d4850827c27badc6acc9df5ce911e851e2563a1da6569f0`;
its size is approximately 74 MiB. On macOS it passed 503 tests, with three
skipped and 100% coverage, without `DYLD_LIBRARY_PATH`. This did not verify
the automated source build and publication pipeline.
Replacing Orca's packaged `TKernel` with a separate build using `-O1` passed
the mixed-backend STEP and fuzzy-skin tests; the loader confirmed the
replacement was used. This does not establish that every modification works.
The candidate is not safe for all host processes: loading an unmodified Open
CASCADE 8 `TKMath` globally before importing the wheel caused Prusa STEP import
to crash. The two versions' packaged `TKMath` libraries still share 1,345
weak export names. Their role in that crash has not been proven.
An experimental `-fvisibility=hidden` build removed weak exports from
`TKMath`, but the other Open CASCADE libraries could not load because required
type information was hidden. That option alone is not a viable fix.
Another experiment removed only `TKMath`'s weak exports at link time; Prusa
STEP import still crashed when the unmodified Open CASCADE 8 `TKMath` had been
loaded globally first.
Rebuilding both Open CASCADE versions with hidden inline symbols produced a
second wheel, SHA-256
`1c9a22e31835a3e57f6d70b27668ceeb89fd9a96a1fe493b092844816dc173cf`.
The focused STEP and fuzzy-skin tests passed with no loader environment changes
after loading the original Open CASCADE 7 and 8 `TKMath` libraries globally,
both individually and in both orders. This is limited evidence for those
workloads, not proof of compatibility with arbitrary native extensions.
The full macOS suite also passed against this wheel with both original
libraries loaded globally: 503 passed, three skipped, and 100% coverage.

A local source distribution includes the two upstream Open CASCADE archives;
their contents matched the pinned SHA-256 values when extracted from it. Its
SHA-256 is `cf37849712f8ee44233bbfac98f627c41c0f3ace819e13fed810be93af62cc0c`.
A fresh macOS download and an offline rebuild from the resulting sdist passed.
An invalid cached archive caused the build to fail when the network was
unavailable. The source archives are not in the experimental wheel. CI and
the actual published distributions still need verification.
The complete source and rebuild arrangements and other license requirements
remain unresolved.

Orca's inspected macOS link also includes `liblibnest2d.a`; its bundled source
has an LGPL 3 license, and the binding contains `libnest2d` symbols. The
library uses templates instantiated in code that also depends on libslic3r, so
merely switching the archive to a shared library would not establish that all
of its code can be replaced. The archive also references libslic3r symbols,
including `Slic3r::projection_onto` and `Slic3r::union_ex`. The source and
rebuild arrangements for this dependency still need review.

The locally assembled candidate source distribution contains the pinned
Prusa and Orca revision files and libnest2d notices, but not the bundled
libnest2d source itself. The build script fetches the upstream repositories;
whether that arrangement provides all required source and rebuild material
must be established before release.
