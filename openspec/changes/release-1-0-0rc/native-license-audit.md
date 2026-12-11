# Native license audit in progress

The published 0.7.1 Linux wheel contains 84 shared libraries in
`pysl1c3r/engines/lib`. Each matched a specific Ubuntu 24.04 binary by SHA-256;
the corresponding package notices and versions are listed in the additional
native notices. The published macOS arm64 wheel contains four additional
Homebrew libraries; their versions and code sections matched packages on the
runner. Those observations cover the two examined wheels, not future builds.
Both published wheels declare `AGPL-3.0-or-later` in their package metadata
and contain the project license in `.dist-info/licenses/`. Their metadata
does not list `License-File` fields. The Linux wheel from pipeline 4933 has
the same metadata and license-file arrangement; this does not establish that
its third-party notices are complete.

The Rust normal dependency trees for both targets include 120 external crate
versions. Notices from the matching crates.io sources are included, with
version-specific fallbacks for crates that omit their own notice. A dependency
tree alone does not establish what code was retained in the final binding.
The published macOS 0.7.1 Dragonfruit binding contains an `objc2_io_kit`
symbol and imports IOKit functions. Its SHA-256 is
`f87e99e78a8e8dbadfdfc2b4d12323279e9ce9c39cea73871484af7ac96ab981`;
its presence does not resolve the upstream SDK licensing question.
In that published binding, `nm` lists IOKit imports including
`IOServiceMatching`, `IOServiceGetMatchingServices`,
`IORegistryEntryCreateCFProperty` and `IOObjectRelease`. The recorded
`sysinfo` source uses these APIs in multiple system-inspection paths; the
imports alone do not prove which paths execute for a slicing job.
The macOS Cargo dependency tree traces `objc2-io-kit` through `sysinfo` to
`dragonfruit-slicing-engine`. Dragonfruit uses `sysinfo` for process and
available memory measurements. The `system` feature required for those APIs
enables `objc2-io-kit`, so disabling only the crate's default features would
not remove this dependency. This observation does not determine the binding's
distribution terms.
In the linked upstream discussion, the maintainer says generated inline
framework bindings generally leave framework references rather than their
declarations in compiled binaries. That comment does not resolve the Apple
SDK terms or establish exactly what this binding contains.
Section 2.4 of the [Xcode and Apple SDKs Agreement](https://www.apple.com/legal/sla/docs/xcode.pdf)
permits distribution of macOS libraries subject to that agreement. It does not
by itself resolve the upstream question about bindings derived from SDK files.

A local wheel built from the published Linux native binaries and the source
distribution both contained all added notice files, checked byte for byte
against the repository. This verifies packaging, not the completeness of the
notices or the provenance of a future release build.

Prusa notices from an earlier source and build investigation are included as
supplementary information. They do not prove which dependencies are present in
these release artifacts. The [upstream `objc2` discussion](https://github.com/madsmtm/objc2/issues/895)
leaves the Apple SDK terms for generated bindings unresolved. On the published macOS 0.7.1 wheel,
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
Another local sdist also includes the pinned Prusa toolkit file and the two
Orca patches, verified byte for byte against their upstream SHA-256 values.
Its SHA-256 is `da79916d2b73a704e555eb2a92c6b8fd9f08930338b92c6e50cbe052bf3a0a54`.
An offline rebuild of that sdist retained all five files, and the Orca patches
matched the previously rebuilt source.
A subsequent sdist was built offline with those five files, the native build
patch and the documented example included. Its SHA-256 was
`8a771f94baee30ab2c181108c605211a31cfd32e3e4c6f2851b4617687119a11`.
A wheel built from the extracted sdist with prebuilt native files did not
contain those Open CASCADE source files; its SHA-256 was
`dfacd14cdda5147da5094332bd018ad87c8ef5d1e73db6a5eea841a765001323`.
The upstream dependency recipes still fetch Open CASCADE separately; the
normal native build does not use the copies in the source distribution.
Pipeline 4928's Linux test job passed 500 tests with 100% coverage but could
not upload its wheel and sdist: GitLab rejected the artifact archive above
the inherited 100 MB limit. The project limit was raised to 300 MB; retry
26276 passed the tests and uploaded a 220,892,139-byte artifact archive.
The sdist retrieved from that job contains both OCCT archives, and their
SHA-256 values match the pinned values. That job ran before the additional
toolkit and patch files were added.
The macOS Orca build in pipeline 4928 succeeded. The Prusa build was canceled
with about 1.7 GiB of disk space remaining while its OCCT build still had
thousands of steps; macOS tests consequently did not run in this pipeline.
As a focused check, Open CASCADE 8's `TKernel` was built at `-O1` from the
local sdist with the patches, after applying Orca's two pinned patches.
It replaced the library in the double-hidden candidate; the dynamic loader
confirmed the replacement was loaded, and three STEP import/slice cases plus
the Orca fuzzy-skin case passed. The replacement library's SHA-256 after its
install name was adjusted is
`e390e5a6cfa91fd6d109c168b30c85b5ffe90e8f68e62703ef2306f1a962b8ca`.
This verifies one library and workload, not the full rebuild procedure or
all compatible modifications.
The original Orca `TKernel` example was also run as written from the new sdist
against an isolated installation of the double-hidden wheel. The example was
then extended to Prusa: its build and replacement steps were tested separately
after correcting the CMake compatibility flag, output directory and backup
handling. The loader used both replacement libraries, and the same four STEP
and fuzzy-skin cases passed with both installed. Orca `TKMath` was then rebuilt
from the same extracted OCCT 8 source at `-O1`; its `TKernel` dependency was
rewritten to the wheel's loader-relative path. The loader used that replacement
and the same four tests passed both normally and after preloading unmodified
OCCT 7 and 8 `TKMath` globally in each order. The modified `TKMath` SHA-256
after adjusting its install names was
`999c09af205baca32f8bb8b7aa7234fa1f6a7cc78af41dce3be4d6b0b3f92829`.
Prusa `TKMath` was rebuilt from OCCT 7 and replaced in the same way. The
loader confirmed the replacement, and all four tests again passed after
preloading both unmodified OCCT versions in either order. The modified Prusa
`TKMath` SHA-256 after adjusting its install names was
`8414868dfb148353292fc86696dfe372cba3e1cb8c410cec25e3ee94216b1bb4`.
The other Open CASCADE toolkits do not yet have a tested rebuild procedure.
The complete source and rebuild arrangements and other license requirements
remain unresolved.

Orca's inspected macOS link also includes `liblibnest2d.a`; its bundled source
has an LGPL 3 license, and the binding contains `libnest2d` symbols. The
library uses templates instantiated in code that also depends on libslic3r, so
merely switching the archive to a shared library would not establish that all
of its code can be replaced. The archive also references libslic3r symbols,
including `Slic3r::projection_onto` and `Slic3r::union_ex`. The source and
rebuild arrangements for this dependency still need review.
The upstream CMake targets link to each other; a minimal CMake experiment
confirmed that changing only `libnest2d` to `SHARED` makes configuration fail,
because CMake allows target dependency cycles only between static libraries.
A small macOS CMake experiment broke that cycle by linking the core against
a temporary dylib, then linking the final dylib against the core. Replacing
the final dylib changed the observed result from 11 to 111. Two such pairs
using identical `@rpath` install names interfered even with local loads:
their results were 11 and 11 instead of 11 and 21. Distinct install names
gave the expected values with local and global loads in both orders. These
experiments did not build Orca and do not establish isolation when two copies
share an install name.
A subsequent manual macOS link applied the bootstrap approach to the actual
Orca objects and a selectively linked core. The binding loaded and all 16
arrangement integration cases passed. Replacing only the final libnest dylib
with the modified `packItems` probe made the Orca case report its distinctive
exception; the original dylib was then restored. Forcing the entire core
archive into the link instead pulled in unused code with an unresolved symbol.
This remains a manually assembled prototype, not a CMake or wheel build.

A local macOS experiment linked the existing archive into a dylib with
unresolved symbols allowed. Loading it failed because `Slic3r::Polygon`'s
vtable was unavailable; the current Orca binding does not export the required
`Slic3r::projection_onto` symbol. The experimental dylib also has unresolved
TBB references, while the tested wheel links TBB statically. Its binding
contains 1,229 defined
symbols whose names contain `libnest2d`; 919 of those names do not appear in
the static archive. Some are Boost or standard-library instantiations with a
`libnest2d` type argument, so the names alone do not establish code origin.
Restricting the comparison to mangled names beginning with the `libnest2d`
namespace leaves 52 names defined in the binding and absent from the archive,
including `libnest2d::selections::_FirstFitSelection::packItems` instantiations.
That template is defined in `selections/firstfit.hpp` and exceeds ten lines.
This experiment does not
demonstrate a replaceable shared library; solving the dependency cycle and
the template instantiations requires further work. The Orca binding's link
command restricts its exports to an explicit symbol list, so allowing the
shared library to resolve Orca internals would also change that boundary.
Building TBB as a separate shared library and linking the experimental
`libnest2d` dylib against it and NLopt did not resolve the cycle: loading it
still failed on the missing `Slic3r::Polygon` vtable.
A small macOS loader experiment tested the proposed circular lookup separately
from the slicers. With two parent libraries exporting the same function and
each dependency resolving it by `dynamic_lookup`, loading the first parent
locally failed. Loading both globally returned the first parent's value for
both dependencies (11 and 11 instead of 11 and 22). This rules out relying on
that simple flat-namespace lookup for isolated backends; it does not rule out
other designs.
A small Ubuntu 24.04 ELF experiment also built two separate pairs of
cyclically linked shared libraries. Loading both pairs locally returned their
expected distinct values (11 and 22); loading them globally returned 11 for
both. `-Bgroup` did not change that result. Assigning distinct symbol versions
to each pair worked in those two cases, and a Python extension using one pair
loaded a modified dependency and returned its changed result. However,
preloading an unversioned foreign library globally made that Python extension
return the foreign result instead. Versioned exports alone therefore do not
establish isolation from arbitrary host libraries. `RTLD_DEEPBIND` avoided
the collision in the small two-pair example, but has not been validated with
Python, the slicers or other native extensions.
An experimental two-level link separated an Orca core dylib, a `libnest2d`
dylib and a shared TBB. The actual Python binding loaded and 20 arrangement,
STEP and slicing cases passed. The first core used non-hidden OCCT 8 libraries
and crashed when OCCT 7 and 8 were globally preloaded. Redirecting it to the
hidden OCCT 8 candidate passed those same 20 cases with both preload orders.
Recompiling `libnest2d` at `-O1`, replacing that dylib and confirming its
loading also passed the same tests in both orders. This is a manually linked
prototype with absolute local paths, not a distributable wheel. Moreover, 59
defined symbols directly named in the `libnest2d` namespace remain in the
core but not the replacement dylib. Replacing the dylib alone therefore does
not demonstrate that changes to all library code are replaceable; template
instantiations and a repeatable, isolated build remain unresolved.

A second prototype moved Orca's `Arrange.cpp` and `MinAreaBoundingBox.cpp`
objects into the dylib. The 59 previously identified symbols are no longer
unique to the core, and 20 arrangement, STEP and slicing cases passed with
both OCCT preload orders. Three `libnest2d`-namespace definitions still appear
in the core as well as the dylib; one originates in `TreeSupport.cpp`. Moving
two objects therefore does not establish that the dependency is replaceable.
The prototype still requires manual linking and is not a distributable build.
Moving `TreeSupport.cpp` as well left no definitions with mangled names in
the `libnest2d` namespace in the inspected core. With this third prototype,
21 arrangement, support, STEP and slicing cases passed in both OCCT preload
orders. Replacing the dylib with a version containing a differently compiled
`libnest2d` object also passed those 21 cases. The three Orca objects and TBB
are needed for this link, which still has a circular core dependency and a
manually assembled export list. Symbol names and these tests alone do not
prove that every inlined template can be replaced, or that the build and its
licensing are ready for distribution.
An additional estimate with automatic tree supports on `75mm_frances (1).stl`
returned the same support mass (4.6844966 g), total mass (6.5661641 g) and
print time (3072.1127 s) with the original binding and this prototype.
The Ninja dependency list also shows `IMEXArrange.cpp` and SLA
`SupportTree.cpp` including libnest2d headers; they were not moved in this
experiment. Their presence in the build prevents inferring full template
replaceability from the exported symbol comparison alone.
A broader focused run produced 44 passes, one skip and one failure: the
existing macOS dependency test expects GMP, MPFR and NLopt directly on the
binding, whereas the prototype moves those dependencies to the core dylib.
The scratch libraries also use absolute paths and have not been packaged.
Another prototype also moved the `IMEXArrange.cpp` and SLA `SupportTree.cpp`
objects: all five Orca objects whose Ninja dependency records contain
libnest2d headers are then in the shared library. With the direct-dependency
test excluded, 44 focused cases passed and one was skipped. This remains a
manual experiment; transitive dependencies, template replacement and the
other platform have not been verified for distribution.
Inspecting local as well as exported symbols with `nm | c++filt` found no
names containing `libnest2d::` in the core or Python binding, and 1,527 in
the experimental libnest dylib. This does not account for inlined code.
A further macOS probe inserted a distinctive exception into libnest2d's
`_FirstFitSelection::packItems` template and rebuilt Orca's `Arrange.cpp`
object into the separate dylib. The arrangement integration case passed with
the unmodified dylib and reported that exception with the replacement. The
core and binding were copied and relinked only to change their library paths.
The same results held when the two OCCT `TKernel` libraries were preloaded
globally in either order.
This verifies replacement of that template in this case, not every code path
or the reproducibility and license compliance of the experimental build.

A simpler macOS experiment put Orca's libslic3r and libnest2d in one shared
library, with the Python binding linked to it. This avoided a circular link
and required no separate TBB dylib. The resulting manually assembled library
had no flat-namespace imports; 44 focused cases passed and one was skipped
when the direct-dependency layout test was excluded. Replacing it with a
library built with an `-O1` libnest2d object passed 21 cases with both OCCT
preload orders. This is not a packaged or repeatable production build. It
also retains a manually assembled export list, and whether rebuilding the
combined library provides the required replacement mechanism and complete
corresponding source still needs review.
Another macOS experiment put the Python binding and Orca in the same shared
library and used a small re-exporting module as the import entry point. It
avoided the manually assembled symbol list and passed 21 focused cases in
both OCCT preload orders. Replacing the combined library with a version
containing a libnest2d object built at `-O1` passed the same 21 cases. This
is still a combined library containing
libnest2d, not a separately replaceable libnest2d library; its suitability
for the license requirements, packaging and Linux remain unverified. A
minimal Linux loader experiment could not be compiled because the host
reported its disk quota exhausted. As a limited loader check, looking up
`getpid` through the installed `libpython3.12` handle resolved it from its
libc dependency. A separate Ubuntu 24.04 CI pod compiled a small Python
extension whose entry point was provided by a `DT_NEEDED` library. Importing
it returned 42; after rebuilding and replacing that library, it returned 84.
This verifies the loader mechanism for that example, not Orca on Linux.

The locally assembled candidate source distribution contains the pinned
Prusa and Orca revision files and libnest2d notices, but not the bundled
libnest2d source itself. The build script fetches the upstream repositories;
whether that arrangement provides all required source and rebuild material
must be established before release.
The Linux Orca native artifact from pipeline 4928, SHA-256
`1d7c2c363a46d040b6c348e7e72267f3e65e500d33eff245efd923a7f29156ff`,
also has no `libnest2d` entry in its ELF `NEEDED` list. Its symbol table
contains 109 defined names in the `libnest2d` namespace. The macOS
experiments therefore do not resolve the Linux artifact's link either.
For scale, locally archiving the complete pinned Prusa and Orca source trees
with `git archive` and gzip level 1 produced 88,956,912 and 144,414,374 bytes,
respectively. This excludes fetched build dependencies and is not a verified
complete corresponding-source bundle.

## Unreleased dynamic-linking investigation

Prusa and Orca use separate libnest2d shared libraries on Linux and macOS.
Both are rebuilt from pinned upstream sources in the source distribution.
The Linux wheel prefixes Orca's OCCT 8 symbols to avoid collisions with
Prusa's OCCT 7 and other globally loaded OCCT 7 libraries. The source
archive includes OCCT 7.6.1 and 8.0.1 and Ubuntu 24.04's OCCT
7.6.3+dfsg1-7.1build1 source and packaging patches.

A clean source snapshot produced a 181 MiB sdist with selected pinned slicer
sources and dependencies and the OCCT sources. The downloaded upstream archive
checksums matched the pinned values. All files used in the independently
rebuilt libnest2d libraries matched the corresponding sdist files byte for
byte. This is not a released artifact or a complete offline build.

A locally assembled Linux wheel passed 29 packaging checks, seven STEP and
dynamic dependency checks with the AddressSanitizer runtime preloaded, and
25 arrangement and material cases after replacing both libnest2d libraries
with independently rebuilt versions. The native libraries were not
ASan-instrumented. An assembled stage passed 96 native integration cases with
six skips and nine unregistered-marker warnings. Separate Prusa and Orca CMake
installs contained matching files for every shared library with the same name.

On macOS, both backend targets relinked and a manually assembled stage passed
25 arrangement and material cases and exited successfully. An older Orca
OCCT 8 build without hidden inline symbols crashed on exit when loaded with
Prusa's OCCT 7. The successful stage used the hidden-inline build required by
the updated dependency recipe. These stages are not clean wheels; final
artifacts and CI remain to be verified on both platforms.

Pipeline 4933 built and tested commit `09466ea0`. The Linux wheel SHA-256 is
`45be5e08be9080ba7ea876f54f4943d3da24cee3067ce3e03799396becc263a8`;
506 tests passed and six were skipped. The macOS arm64 wheel SHA-256 is
`84019a5d25a82e42e566260a9e28dae590324737d796d9717f149e45f3bc81d5`;
505 tests passed and seven were skipped. Both jobs reached 100% coverage and
reported no type-checking errors. The downloaded wheels contain separate
Prusa and Orca libnest2d libraries; ELF dependency entries in the Linux wheel
reference those libraries. The source distribution SHA-256 is
`baedba851512df8c72d146d2d51a78bb6ecca65f7720330c107a332571b6b1fb`.
It includes the selected pinned slicer sources and contains no native binaries.
These are CI artifacts, not published release artifacts. The Apple SDK-derived
bindings question and complete source and rebuild arrangements remain open;
the passing pipeline does not establish license compliance.

A later comparison with the macOS compiler's recorded dependencies found 247
missing Prusa files and 98 missing Orca files in that CI sdist. An expanded
local sdist contains all 790 Prusa and 836 Orca upstream files recorded by
that build. Applying the project's patches to an archive filtered with the
same paths produced byte-for-byte matches for those files. The patch check
covered all eight Prusa and nine Orca patches listed in the native build's
`CMakeLists.txt`. The local sdist is
197,313,007 bytes with SHA-256
`2ac101879996a0663d5b86c1981a141a1a66ea6ca23f9a2eb4b378bd1dc6163b`.
This check excludes external toolchain dependencies and does not establish
complete corresponding-source compliance or an offline rebuild.
For the published 0.7.1 sdist, a Linux CMake build with the Prusa backend and
no supplied source checkout configured the outer project but failed during
Prusa configuration with `Prepare upstream sources using scripts/build_wheel.sh`.
The build script fetches pinned upstream Git checkouts; this test did not run
that script or establish an offline rebuild from the packaged source archives.
This is the separate source-build issue described in GitLab issue #16; its
UVTools portion no longer applies because that integration was removed.
On macOS 27.2.1, configuring Prusa and Orca against filtered pinned source
trees initially exposed missing CMake modules, version metadata and other
configuration inputs. After including them, both configurations succeeded
using dependencies from the earlier CI builds. A separate CMake archive
extraction check confirmed the newly required files match the selection
patterns. Both native entry targets then compiled successfully from filtered
trees with the same selection and CI dependency installations. This did not
build from the complete sdist or establish an offline build of dependencies.
In a second macOS build, the resulting Prusa and Orca modules and shared
libraries replaced those in an isolated installation of pipeline 4933's wheel.
The loader reported the rebuilt core libraries, and estimates for `cap.stl`
matched the unmodified wheel for Prusa FDM, Prusa SLA and Orca. This check
used the existing CI dependencies and covers one model and default settings.
A subsequent local sdist built on macOS from a reduced project checkout had
SHA-256 `23d6c2f38aa23a859d41824dea1ad63cbe1dd71b1d8717a55a59c02f170164d4`.
Its nested source archives contained all nine selected Prusa and nine Orca
configuration and source files checked, including the newly added files.
The reduced checkout and selected-file check are not a CI artifact or a
complete distribution verification.
The complete Git tree at commit `81091720` also produced a macOS sdist with
SHA-256 `2b591d3d870bb74c439a098adfcd80b37a876ffca9ccef60a7c77cdd1be72901`.
The exact source-distribution archive-check script from that tree passed
locally. This is not a CI artifact or a published release.
Pipeline 4943's source-distribution job produced an sdist with SHA-256
`17c61b8b3614fd2e0bcd0d326f0233ae64fbe16e8f01ccecaa4d601903d735da`.
Its nested archives contain all 790 Prusa and 836 Orca upstream inputs
previously recorded by the macOS compiler. This is a CI artifact, not a
published release or proof that other build inputs are complete.
The macOS wheel from the same pipeline has SHA-256
`2ab9c6dc92d08c5b87ac1d00fd820421d6f8f4bef1ea4b052f9565e843ed3709`.
Its Orca notice matches the source file byte for byte, and `otool -L` shows
separate libnest2d dependencies for both Prusa and Orca. The macOS job passed
506 tests, with seven skipped and 100% measured coverage.
The Linux Prusa and Dragonfruit native builds passed, but the Orca build hit
the one-hour job timeout after configuring the native project. Linux tests
did not run in that pipeline. The native-build timeout was raised to three
hours for uncached builds; a subsequent pipeline must verify the change.
Pipeline 4945 built Orca in 53 minutes and reused the Linux Prusa and
Dragonfruit artifacts. Its Linux test job passed 507 tests with six skips and
100% measured coverage. The resulting wheel has SHA-256
`69ee8e57895c8b58a809c0c9740fe00838d33c967364cc5d846d408600966773`.
It contains separate Prusa and Orca libnest2d libraries, and `readelf -d`
shows each core requires its matching library. The Orca notice in the wheel
matches the repository file by SHA-256. These checks do not establish complete
license compliance or verify the final release artifact.
A further macOS sdist from commit `72beeb53` had SHA-256
`d8bf143a66769c70b2891fb0dd13eed9f116a473c9e0742dba53ab21a207758a`.
Prusa and Orca native entry targets compiled directly from its extracted
upstream archives using existing CI dependencies. In an isolated installation
of pipeline 4933's wheel, the loader confirmed both rebuilt libraries were
used; estimates for `cap.stl` matched the original Prusa FDM, Prusa SLA and
Orca results. This does not verify a clean dependency build, an entire wheel
built from sdist, other models or the eventual release artifacts.
Another local macOS sdist passed the exact archive-presence checks configured
for the source-distribution CI job. Its SHA-256 is
`9ceb78c896ccbb938a6b86cec8a6cf477a84fcb1c14f0b92f8fec45d7dafeca5`;
this local check is not a CI pipeline result.

Linux native-build logs from pipeline 4933 identify 272 distinct Prusa and
287 distinct Orca upstream C and C++ source paths in object build messages.
All exist in the pinned upstream trees and fall within the expanded sdist's
selected directories. This comparison does not enumerate included headers,
generated sources, separately built dependencies or unlogged inputs.

The source-filter change modifies the root `CMakeLists.txt`, which is part of
every native artifact key. The local worktree's sparse checkout omitted four
native files, which the earlier key script silently skipped. Recomputing with
those files from Git produced the exact base keys used by pipeline 4939. The
key script now rejects missing inputs. All three keys changed with the source
filter alone, and GitLab's package API returned no matching Linux artifacts on
10 December 2026. The key script change also invalidates the keys. A full
checkout is expected to rebuild all three backends; CI remains to be checked.
A temporary checkout containing all native inputs produced identical keys with
the old and new key algorithms. After deleting `api.hpp`, the new algorithm
rejected Prusa and Orca inputs while Dragonfruit remained calculable.

In the pipeline 4933 Linux wheel, `readelf` shows that Orca's main library
needs `libpysl1c3r_orca_nest.so`; its dynamic symbol table defines no
`libnest2d` namespace symbols. The packaged Orca notice was clarified to
distinguish this candidate from the earlier inspected static build. This does
not establish the terms of other dependencies or validate a later wheel.

A local macOS wheel assembled from pipeline 4933's native files and the
updated Orca notice had SHA-256
`2c1b044d8f6fee3b52021f7fdd994e2580c9ad7747211f2e94e8033d8284e63c`.
All 30 native-artifact unit tests passed against its isolated installation,
including the four packaged-notice checks. The notice was updated in the
prebuilt files for this local check; the test did not rebuild the native
artifacts or measure coverage.

Pipeline 4945's source distribution has SHA-256
`6cee129340f93064f0c200bc24a977e17f84109530c8b41c183145a0a12ad392`.
Its five OCCT archives and metadata, toolkit file and two Orca patches match
the hashes pinned in CMake. The included Prusa and Orca source archives
contain respectively 2,395 and 2,702 files, including libslic3r and CMake
inputs. This confirms archive contents, not a clean build or complete license
compliance.

On macOS 27.2.1 arm64, installing that pipeline 4945 sdist with `uv pip
install --no-deps` into a fresh Python 3.12.16 environment failed during
Prusa configuration: `SLICER_ENGINE_SOURCE` was empty and CMake requested
`scripts/build_wheel.sh`. The included archives are not selected automatically
by the standard build. This failure occurred before dependency discovery and
does not show whether a manually configured build would succeed.

With a candidate CMake change, a macOS configuration using an explicit Prusa
source path passed that path to the native build and did not extract the
bundled archive. This is a configuration check, not a build of that path.

A separate macOS configure test modified an extracted Prusa source file and
reconfigured the candidate build. The modification remained intact; CMake
did not replace the source tree on reconfiguration.

The macOS CI configuration now includes an sdist configure check for both
backends. The same check passed locally using pipeline 4945's extracted sdist
with the candidate CMake file substituted; this is not yet a CI result.

A macOS CMake configuration with placeholder prebuilt bindings did not
extract the bundled sources. GitLab CI lint accepted the candidate pipeline
configuration. Neither check exercises a prebuilt wheel or a CI pipeline.

The local macOS sdist configure check also passed after modifying files in
both extracted source trees and reconfiguring; both modifications remained.
The CI check now covers this behavior as well.

On macOS 27.2.1 arm64, a wheel was built from the extracted pipeline 4945
sdist after substituting the candidate source-selection CMake file. The build
used previously installed CI dependencies; it was not an independent clean
dependency build. The raw wheel SHA-256 is
`b8e66d75a0590384ac4edf1f77bd0b81837578af3374b5b161c375641192a19a`.
After `delocate-wheel`, its SHA-256 is
`5a1db310405c1660bb23c6709e1cb21191ec156757a37228c3ffa77f7269849b`.
The later change preserving extracted files on reconfiguration was checked
separately, not in this build.

The delocated candidate wheel passed the macOS test suite with 506 passed,
seven platform-specific skips and 100% measured coverage. Pyright reported no
errors and one warning about the source of a native binding. The test suite
used the sdist plus its omitted `75mm_frances (1).stl` fixture from the CI
checkout. This is a local candidate, not an RC or a clean dependency build.

Pipeline 4950, commit `e6df6c9c`, passed on Linux (507 passed, six skipped)
and macOS (506 passed, seven skipped), both with 100% measured coverage.
The MR pipeline 4954 also passed. Artifact SHA-256 values:

- Linux wheel: `4ec07caa07d8fb4d1b2607f81f30211758faadc6a8f7866993d568fb3f64e04b`
- macOS wheel: `367cdf777df74c8a67834df825e08ef514a936d350888f081266c800f6bfc3dd`
- sdist: `c69cc851f774bd1a0c0298c236ff7ba9176172c62edcdd6532ef49ba01907922`

Both wheels and the sdist contain all 474 repository notice files with matching
hashes. The wheels each contain 491 license files. The Orca benchmark notice
and both libnest2d licenses also match the repository. The sdist's pinned OCCT
archives, Prusa toolkit and Orca patches match their expected hashes.

`readelf` and `otool` show separate libnest2d dependencies for each backend;
the macOS Orca core exports no global libnest2d symbols. They show GMP and MPFR
dependencies for both cores, and NLopt for both on macOS and Prusa on Linux.
On macOS, the code sections of GMP, GMP C++, MPFR, NLopt, oneTBB, TBB allocator
and Orca's libnoise match their CI dependency builds. Ten selected GMP, MPFR,
NLopt and oneTBB notices match their sources: seven byte-for-byte, three ignoring
whitespace. The libnoise notice matches its source header. The wheel and sdist
contain identical GMP, MPFR, NLopt and libnoise source archives, whose hashes
match their pinned recipes.

On macOS 27.2.1, rebuilding libnoise from the wheel's source archive at `-O1`,
replacing it and verifying its loader path passed Orca's fuzzy-skin test. All
26 Prusa OCCT 7.6.1 and 23 Orca OCCT 8.0.1 libraries were separately rebuilt
from the sdist, replaced in the wheel and confirmed loaded. STEP estimates,
slicing and project export passed for Prusa FDM, Prusa SLA and Orca; fuzzy skin
also passed. The STEP estimates matched with either rebuilt TKMath preloaded
globally. These tests cover one STEP fixture, not arbitrary modifications.

Both backends also built from the sdist with existing CI dependency prefixes;
the documented combined build targeting macOS 27.0 passed the same four
integration cases. Editing
Prusa's extracted `MeshBoolean.cpp` and rerunning the documented command
recompiled that file. This was not an offline dependency build.

The macOS Prusa compiler dependency log includes libigl's `ply.h`, whose notice
restricts sale. No matching PLY reader, writer or `guess_extension` symbols
were found in the rebuilt `MeshBoolean.cpp` object or the wheel's exported
symbols; this does not exclude inlined code. A diagnostic lambda calls
`writePLY` and is itself called only under `#ifndef NDEBUG`; the build used
`-DNDEBUG` and `-O3`.
[Stanford's ZipPack page](https://www.graphics.stanford.edu/software/zippack/)
offers PLY 1.1 under its BSD-based license for downloads since 2007. Its archive
(SHA-256 `d6ce7a4541d52ee60fde93ffe199ffdb40cf884e40101ab2e6de07a20d5a9583`)
contains the same Stanford notice as Prusa's header, which also includes a 2005
University College London notice. The page does not establish terms for that
contribution or Prusa's derivative.
In a macOS-only experiment, replacing that diagnostic PLY writer with the
existing OBJ writer allowed the Prusa backend to compile without `ply.h`;
its debug object compiled and five STEP and support tests passed. At that
point, the diagnostic format change had not been tested on Linux or included
in the distributed source archive.
The user approved OBJ. The candidate now applies this patch to Prusa builds and
omits `ply.h` from its source archive. On macOS 27.2.1 the patched Prusa backend
rebuilt without the header and five STEP and support tests passed using the
rebuilt library. The remaining libigl PLY reader and extension-guessing source
still references that omitted header; those functions are not rebuildable from
this archive. A locally built macOS source distribution contains the patch and
omits the header; its SHA-256 is
`0a2024f80dde6411c48cb61eafb0570c6f15cd0eef81db3fc61a418e8944a7a6`.
The patch extracted from that archive applied cleanly to its bundled Prusa
sources and changed the diagnostic call to `writeOBJ`.
The source artifact from pipeline 4964 also omits `ply.h`, and its bundled
patch applies cleanly. Its SHA-256 is
`86789fdad0fa77a950a335c2bf0851db493204e0b90b5d523092b4f5bbdcda0a`.
The tested macOS wheel from the same pipeline passed archive integrity checks,
contains 491 license entries and the Prusa binding and shared libraries, and
has SHA-256 `95fd397ac8e85df422db3c89e31cf931df89889f62349229a2315a014d263b50`.
All 474 notice files from the tested commit match the wheel contents by
SHA-256. This checks packaging, not the completeness of the notices.
The Linux test job's wheel also passed an archive integrity check and its 474
repository notices match the same commit by SHA-256. Its SHA-256 is
`20756499a25d719be81f408704a50f7b69ce495ebb1fab0a345c33b667016aab`.
The wheel downloaded from the completed job has the same hash. Pipeline 4964
passed its Linux suite with 507 passed, six skipped and 100% measured coverage;
its macOS suite passed with 506 passed, seven skipped and 100% coverage.
`readelf` on that wheel shows each Linux backend needs its own libnest2d
library, as well as shared GMP and MPFR; Prusa also needs shared NLopt.
All 118 shared-library files under `engines/lib` match pipeline 4950's wheel
byte for byte; the backend-specific libraries outside that directory were not
part of this comparison. Of seven Prusa and Orca backend-specific shared
libraries, five match and both main backend libraries differ.
On Linux x86_64, GCC 15 syntax checks passed for the patched `MeshBoolean.cpp`
without `ply.h`, with and without `NDEBUG`. A full object compilation failed
because the temporary filesystem filled while writing assembly. Retrying with
`-pipe -O1` produced an x86-64 ELF object, SHA-256
`3849eecda76d84ec14d7b764c90973f5b54eb47bfb46cf6d53f88ae6037b9aa8`.
This does not test the complete Linux build or runtime. The change has not run
in a release pipeline.
The Orca source archive also contains MCUT 1.2.0. Its included license offers
GPL and commercial alternatives; both that notice and the GPL text are in
the wheel. The GPL text matches the source byte-for-byte; the other notice
matches ignoring whitespace. The macOS rebuild compiled MCUT's `kernel.cpp`,
and its link command force-loads the archive. A separate link map marked all
symbols from that object as dead; this does not establish what survives from
other MCUT objects or in the independently built CI wheel.

These are CI artifacts and focused tests, not published RC verification or a
complete assessment of source distribution and license obligations.

Pipeline 4975's `1.0.0rc1` sdist has SHA-256
`e4be94f957771e073df8974109dfa06ac163e699ecc04f1d6fec183f524afa9e`.
Its eight Open CASCADE source and patch files match the hashes pinned in CMake.
Its GMP, MPFR, NLopt and libnoise archives match the hashes in their README;
those archives and the README also match the copies in the macOS wheel.
The bundled Prusa and Orca source archives contain the same 2,394 and 2,702
files, respectively, as pipeline 4964's sdist, with matching file contents.
On macOS 27.2.1 arm64, both Prusa and Orca targets built from that extracted
sdist using previously prepared native dependencies. Their six rebuilt binding
and backend libraries replaced those in an isolated installation of the
pipeline's macOS wheel, SHA-256
`c4dfed36f1536e83f5fed11c9dac391b0e30ece1b9f2996c31cc1354868a7784`.
The loader confirmed the replacements were loaded. Prusa FDM, Prusa SLA and
Orca returned identical estimates to the original wheel for `cap.stl` and
`box.step` with default settings. All 474 repository native notice files matched
both that wheel and the pipeline's Linux wheel byte for byte; the Linux wheel passed
archive integrity checks and has SHA-256
`c4c0b74c6881d498c654a5242c6db2811d360633d03989b7ddfb354c4f429341`.
ELF dependency entries show separate `libnest2d`, GMP and MPFR libraries for
both Linux backends and NLopt for Prusa. The macOS backends dynamically link
their respective `libnest2d`, GMP, MPFR and NLopt libraries; Orca also links
`libnoise` dynamically.
All 126 shared-library files under `pysl1c3r/engines` in the Linux wheel match
pipeline 4964's wheel, and all 74 in the macOS wheel match pipeline 4968's
wheel, byte for byte.
In a separate Orca arrangement test, changing the `libnest2d` first-fit
template in the extracted source, rebuilding, and replacing only Orca's
`libnest2d` dylib made the test report the injected diagnostic. The original
source and library were restored, and the same arrangement then succeeded.
This verifies replacement for that code path, not every possible modification.
Repeating the unmodified Prusa build and install on macOS emitted five
`install_name_tool` RPATH errors while returning exit status zero. Setting
`BUILD_WITH_INSTALL_RPATH` on the three binding targets removed those errors in
a local experiment but made the build-tree modules fail to load. Adding the
build-tree relative search path to the entry module's install RPATH preserved
both layouts in a second experiment. Repeated installs of both backends then
completed without stderr; build-tree modules loaded, and STEP estimates and
arrangement passed with the installed libraries. The installed entry module
also searches its parent directory for native libraries.
The rebuild check covers two models and does not rebuild the native dependencies,
establish complete corresponding source, or resolve licensing.

Pipeline 4983's Linux and macOS wheels passed archive integrity checks; the
492 entries whose paths contain `license` or `notice` match the previous
candidate wheels byte for byte. Their SHA-256 values are
`72bdfd6e954380bc2d54afec7d14283e099dd569f14026d01ea5efacf243b379`
and `c2d9104f01de73c048bffe202977934170473c5a7d03539bc771df044023528b`.
Its sdist's nested Prusa and Orca sources match pipeline 4975's file contents.
On macOS, the new wheel ran Prusa FDM, Prusa SLA and Orca estimates for STL
and STEP, and Dragonfruit's STL estimate matched the previous wheel apart from
calculation time. These are CI artifacts, not published release artifacts.

In a separate Prusa experiment, a temporary core build enabled arrangement
rotation, which the wrapper does not enable by default. After rebuilding and
replacing only its `libnest2d` library with a diagnostic change to `fitIntoBoxRotation`,
the loader used the replacement and the diagnostic executed. Both the baseline
and modified runs rejected the tested model as outside the build volume. The
original sources and wheel libraries were restored. This checks one altered
code path with an experimental core, not the complete release or all changes.

A clean macOS 27 arm64 build from pipeline 4983's sdist completed with newly
built native dependencies. The build script fetched pinned upstream checkouts
and dependencies over the network and used Homebrew; it was not offline. Its
wheel, SHA-256 `4b3612b227423445f07f037b797e2e7f7db7c0a7788b3c4c0aabbfb1172e7f0e`,
installed in a new Python 3.12 environment. Prusa FDM, Prusa SLA and Orca STL
and STEP estimates matched the pipeline 4983 wheel for the tested models;
Dragonfruit's STL estimate also matched apart from calculation time. This does
not establish complete corresponding source or resolve license questions.
The clean build's compiler dependency records list 787 files from the Prusa
checkout and 836 from the Orca checkout. All match the previously extracted,
patched sdist sources byte for byte. This comparison covers recorded checkout
files, not external dependencies, toolchains or unrecorded inputs.
On the same Mac, `cargo vendor --locked --versioned-dirs` obtained 162
dependency versions from the Dragonfruit lockfile. A fresh-target
`cargo check --offline --locked --workspace` succeeded using those vendored
sources. This checks source availability and compilation for the host, not
an offline rebuild of the entire distribution or license compliance.
For the macOS normal dependency tree, the clean wheel has notices for all 119
external crate versions. The 219 packaged notice files with names also present
in the vendored crate sources match after whitespace normalization. Two crates
without their own notice files use the existing Dragonfruit plugin notices; the
`objc2` framework crates use their existing fallback notices. This does not
resolve the Apple SDK-derived bindings question described above.
The pipeline 4983 Linux wheel has notices for all 116 external versions in
its normal Rust dependency tree. All 218 notices with matching filenames in
vendored sources match after whitespace normalization; the same two Dragonfruit
plugin fallbacks cover the remaining crates without their own notice files.
