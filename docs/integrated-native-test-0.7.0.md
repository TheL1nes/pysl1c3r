# Integrated native test for 0.7.0

## Dragonfruit from the rehearsal source distribution

The source distribution from rehearsal pipeline 4099 (SHA-256
`234acc737385d3ab356a8d82628363384cb848e6da9089d99e27e3baf3875db6`)
was extracted and built on Linux x86_64 with only the Dragonfruit backend
selected. The build used Rust 1.97.0, cached Cargo and Python build dependencies,
`CARGO_NET_OFFLINE=true` and `UV_OFFLINE=1`; no prebuilt native directory was
provided. The resulting wheel SHA-256 was
`3e18968c363e8c42469e87e18503b503e73c58aa35d0b0a91314959ce370f9a3`.

The rebuilt binding SHA-256 was
`153a4002a2ea1eb10e3170b09e27af6802a3e17904faa3bfa0ccb109bf679d32`,
different from the CI binding's
`201065413fbc765041c319a51e82cf4cd2b2f45dad53c5400e89cb59138a19fc`.
Both ELF comment sections identify Rust 1.97.0 and LLD 22.1.6, but the
CI binding records Ubuntu GCC 13.3 and the rebuild records Ubuntu GCC 15.2.
Their `.text` and `.rodata` sections also differ in size. This identifies
a toolchain difference but does not establish the cause of every binary change.
Replacing the Dragonfruit binding in the independently verified rehearsal
wheel with the rebuilt file passed 31 selected Dragonfruit integration tests.
Both bindings produced the same CaliCat estimate after excluding calculation
time. The test used the other backends from the rehearsal wheel and an
existing Python environment; it does not prove byte-reproducible binaries,
clean dependency builds, macOS behavior or license compliance.

A second offline rebuild used an existing Ubuntu 24.04 build image with GCC
13.3, matching the GCC version recorded by CI. Its binding SHA-256 was
`917072d99df86a1429a133a8cf247e14d6c3d89f8d5e74f1e6b8b7a8632fc87e`.
Its `.text` section had the same size as CI's, but different bytes; using the
same recorded compiler version therefore did not reproduce the CI binary.
Substituting this binding in the same rehearsal wheel passed the same 31
selected integration cases. This build reused cached Cargo dependencies and
a host Python environment, so it is not a clean toolchain or dependency build.

A third offline rebuild used the same Ubuntu image and GCC version, but mounted
the extracted source at `/builds/l1nes/slicer-engine`, Cargo home at
`/tmp/.cargo`, and the build directory at the paths recorded by CI job 20860.
The resulting binding was byte-identical to the CI binding: both SHA-256
values were `201065413fbc765041c319a51e82cf4cd2b2f45dad53c5400e89cb59138a19fc`.
The prior two binaries contain absolute Cargo registry source paths, so build
path differences affect the artifact; this test changes multiple paths and
does not isolate each one. It used cached Cargo dependencies and a host Python
environment, and does not establish a clean system or dependency build.

A fourth offline build started with an empty Cargo home and used the separately
prepared `dragonfruit-sources.tar.gz` vendor directory described in
[Dragonfruit source rebuild](dragonfruit-source-rebuild.md). Its 162-package
vendor set and the rehearsal source distribution contain the same `Cargo.lock`
(SHA-256 `71b30c37921ba19e719e970c619063a8a5a5e37dc16ca8a61e4903cc17a193dc`).
The resulting binding SHA-256 was
`9f23dd95562e32965a24aa0509ae9bb4d141f59fdf34e09c253b8c6aa4215f0f`,
and replacing the rehearsal wheel's binding with it passed the same 31
selected integration cases. The hash differs from CI; the vendored dependency
paths also differ. The vendor archive is a local experiment and is not included
in the release source distribution. The build reused the container image,
Rust toolchain and host Python build environment; it does not establish a clean
system build or source-distribution compliance.

A fifth offline build combined both checks: it extracted a fresh rehearsal
source distribution and used an initially empty Cargo home populated only
from the local vendor archive. Its 162 vendored directories were arranged as
`name-version` under the registry source path recorded by CI, with Cargo
configured to use that directory as a vendored source. Built with the recorded
CI source and build paths, the resulting binding was byte-identical to the CI
binding, SHA-256
`201065413fbc765041c319a51e82cf4cd2b2f45dad53c5400e89cb59138a19fc`.
All 162 original `.crate` archives were checked against their `Cargo.lock`
SHA-256 values; 131 were available in local Cargo caches and 31 were fetched
from `static.crates.io`. The 10,973 files in the vendored checksum manifests
match their counterparts in those verified `.crate` archives byte for byte.
This proves the binding can be reproduced from that local vendored source set
under the tested conditions. The vendor archive is not currently
included in the release source distribution, and the existing image, Rust
toolchain and host Python environment were reused.

## Local Linux release candidate

A candidate assembled from commit `7f68d49` used existing Prusa and UVTools
libraries and locally rebuilt Orca and Dragonfruit bindings. Its installed
wheel passed 727 tests with three macOS-only skips and 100% Python coverage.
An offline Ubuntu 24.04 smoke test passed for all four backends, STEP, CORE One
and UVTools. Twine checks passed for the wheel and source distribution; both
also survived a local HTTP upload and download with matching SHA-256 digests.

The wheel and source distribution SHA-256 digests were
`2ce45bcc462620a6e6346391dbe529e4f109c761c071b1465e15fe8410c8dbef` and
`3911c3101516e798c083882e94fdccfec29ef0a772818beb2a0b78fc78c2a83c`.
This was a local candidate, not a clean dependency build, GitLab release
rehearsal, published package or macOS verification. It does not include the
precise Photon M7 Max width correction in [!232](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/merge_requests/232): this candidate uses the rounded 298 mm value.

An additional local Linux wheel assembled from the CI-built Orca, Dragonfruit
and UVTools artifacts and the earlier Prusa artifact passed the same installed
suite: 727 passed, three macOS-only skips and 100% Python coverage. It passed
the offline Ubuntu 24.04 smoke test, Twine checks and a local HTTP transfer.
The wheel SHA-256 was
`c8140359a9431c8c21fb178970afa9cea965ddb3f02ea2f84f157c5e704c6cec`;
the source distribution SHA-256 was
`0a3d6274b1f50ca6ea5d7250ebd6f193fc0d361af3b2fdcd1a02ed1d205fb50e`.
The source distribution was also installed offline with the same prebuilt
native directory and existing Python build tools. Its installation passed the
four-backend, STEP, CORE One and UVTools smoke checks. This did not compile the
native dependencies from source.

The Prusa archive used source key `69fb6459bbba07c4a355d01dd21445cba75e174ce38319d34db8c75b85366b4d`;
the current key is `a34a7b6aaf58616dc3e6455efbfff8ad1fe9b4a8be84a2458251a2b39a7c1e58`.
The only Prusa-keyed source change is in `runtime.cpp`, within Orca-only
conditional code. Compiling the current source for Prusa produced a byte-identical
object to the earlier build on Linux and macOS. The object SHA-256 values were
`89041840135fc60073f6990afbafaa90182ebb37c27a97497763a6c17afebc1d` and
`669b7485234cd9cfac6d53d6dadb4719b8b012b4a3c970817425cdc21f6e26f6`,
respectively. This supports the local test but does not create or validate a
Prusa archive for the current key. The candidate also omits !232 and does not
establish clean dependency builds or a release.

## Native dependency replacement check

The Linux Prusa and Orca bindings in the combined wheel below each declare
`libgmp.so.10`, `libmpfr.so.6` and `libnlopt.so.0` as dynamic dependencies.
Their RPATH points to the bundled `engines/lib` directory. In an extracted
copy of that wheel, GMP and MPFR were replaced with the host's different
libraries with the same SONAME. The replacement GMP and MPFR SHA-256 values
were `fda9699eef15deda5f1c626e9140377a7f5d88c41516a54278ac02429cb20fa5`
and `1aed080b3143049fbe016cd82cdc5fb47db386386556cc1bb37cfccc133c0fae`;
the original bundled libraries had hashes
`0ccdfb6d6f5c039465f6d002cf7e4c072d48ac6a2cffc8dd6c748dec31592804`
and `2156351fa3dedd04a7381c6ac7a8a26efa2d6fb08b80f8a2d644ccdd653710ae`.
`/proc/self/maps` confirmed that the replacements from the extracted wheel
were loaded. Both backends estimated `CaliCat_Platform.stl`: Prusa reported
2.4429060378 g and 553.502197 s; Orca reported 2.4072073342 g and
717.355142 s. Restoring the bundled libraries reproduced those results.

This is one Linux host and one model, not a compatibility guarantee for
arbitrary replacement builds. NLopt was not replaced. The macOS 27 Prusa and Orca CI bindings examined in this earlier experiment
listed no GMP, MPFR or NLopt dynamic dependencies; `nm` showed local symbols
from those libraries in each. Later builds use shared versions of these
dependencies; the current macOS Prusa artifact contains the corresponding
dynamic libraries; the Orca build in CI job 20863 was still running when this
was checked. The earlier macOS
relink experiment is documented on its [independent draft branch](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/blob/fix/macos-blosc-z3-notices/docs/macos-native-source-audit.md).
Source distribution and relinking arrangements
for the final release remain open in tasks 7.1 and 9.2.

On macOS 27 arm64, an unpublished prototype built shared GMP 6.2.1,
MPFR 4.2.1 and NLopt 2.5.0 from the same dependency archives used by the
native SDK. The current Prusa and Orca object files were relinked with those
libraries; the resulting bindings loaded all four shared libraries, including
GMP's C++ library. A CaliCat estimate matched the original installed wheel
for each backend. Twenty selected integration cases passed, including STEP,
painted supports, SLA display bounds and multi-plate material attribution.

To check replacement without relinking, a separate NLopt build was changed
to return `NLOPT_FORCED_STOP` from `nlopt_optimize`. After substituting that
shared library, a direct call changed from `-2` to `-5`; the Prusa and Orca
binding hashes remained unchanged. The original library was restored. This
diagnostic build deliberately changed behavior and was not distributed or
used in the integration tests. The prototype still references temporary
absolute library paths and the existing SDK; it is not a releasable wheel or
a complete license audit. Integrating pinned shared builds, packaging,
clean-machine validation and source availability remains open.

## Current Linux and macOS artifact verification

The combined source tree `41137567de57329ad6c3949e4b19845546f0a7d1` was
assembled locally without merging MRs. Its native runtime sources and patches
match the CI-built Prusa, Orca, Dragonfruit and UVTools archives. The additional
notice collection and macOS prebuilt-wheel packaging changes were exercised
while assembling the test wheels. The SDK source keys are the same as those
in the combined candidate report below, with platform prefixes
`cp312-linux_x86_64` and `cp312-macosx_11.0_arm64_27`.

| Target | Wheel bytes | Installed tests | Python coverage |
| --- | ---: | --- | --- |
| Linux x86_64 | 158,240,847 | 584 passed | 100% |
| macOS 27 arm64 | 109,628,459 | 582 passed, 2 Linux-only skips | 100% |

Both installed-wheel runs reported zero Pyright errors and warnings. Their
SHA-256 values are, respectively,
`3a7c7b0453151f1dfd34736430381d4ea8724a627321230422822dd13911b7e9`
and
`e7a459cfe58197c3b99cb22132f1eec4e12391473857eccc30e584cfd419e411`.
Both wheels retained all 232 checked Prusa/Orca source-notice files and the
three estimate-result model modules with bytes matching the checkout.
Rust notices were generated for each target: Linux lists 126 crates and
macOS lists 130. The Mac also passed all 22 Rust library tests.

The installed-wheel JUnit reports on both hosts include the Sappho geometry
and Dragonfruit support/export regressions, FDM painted-support enforcers and
blockers in Prusa and Orca, Prusa SLA nearby islands with both tree types,
and Dragonfruit support collision detection and recovery. They also cover
the real painted multi-plate Orca project, Prusa plate selection, CORE One
profiles and an Orca two-filament MMU3 estimate and export. These tests use
the combined checkout, including independent support-test and notice MRs;
they do not imply those branches have been merged. The later native-artifact
validation change in !285 was tested separately and is absent from the wheels.

Known differences remain: the second plate of the Orca reference has a
documented wipe-path/time difference; Prusa SLA branching supports are not
fully deterministic; and the Mac sandbox uses the same host OS rather than a
fresh machine. See the Orca comparison and Prusa branching reports for scope
and tolerances. These regressions verify task 9.1; package and licensing
acceptance remains tracked by task 9.2.

The Linux package passed the offline Ubuntu 24.04 smoke check described below.
The Mac package passed the same operations while a sandbox denied network
access and reads from `/opt/homebrew`, Command Line Tools, original CI SDK
build directories and the native staging directory. Independent probes
confirmed the read denials. Estimation/export for all four engines, STEP,
CORE One selection, geometry and UVTools metadata/diagnostics passed. This
uses the same Mac and its system frameworks, not a newly installed OS.

CI independently passed installed-wheel tests of the current source chain:
Linux jobs 17808 and 17830 each passed 577 tests with one skip; macOS jobs
17855 and 17859 passed 576 tests with two skips, and job 17860 also succeeded.
All reported 100% Python coverage. Orca macOS build 17852 completed after the
retry fix. Release transport was verified separately in pipeline 3609 below.
These results complete task 7.2's platform build/test verification. Source,
relinking and license arrangements, plus final release acceptance, remain
tracked by tasks 7.1 and 9.2. No package was published and no MR was merged.

## Combined candidate with CI center-transform libraries

The combined checkout's staged tree `52f79711a1276748f6245fe21862e30d02f6a1de`
includes !280, !281 and !282 alongside the earlier notice and support tests.
Its Linux wheel was assembled from all four CI native archives. Prusa and
Orca now use source-key digests
`dbdc45e363c15c9432c5781dcf7eaef06c31210bc982d19e15cf79b7aa9ee286` and
`7304d21c3f35c83b1a5ef14ba5f51d61201c961652f5e2c47a3351121ba2f15d`;
Dragonfruit and UVTools retain the digests in the earlier candidate table.
The separate source-notice changes were added to the native stage.

The wheel was 158,240,847 bytes, SHA-256
`3a7c7b0453151f1dfd34736430381d4ea8724a627321230422822dd13911b7e9`.
After installation, the isolated test script passed 584 tests with 100%
Python coverage and zero Pyright errors or warnings. All 232 Prusa/Orca
source-notice files and the three estimate-result model modules matched
the checkout's bytes. The same package passed the offline Ubuntu 24.04
smoke check with a 4 GiB memory limit, standalone Python and no system ICU.
This is a local combined candidate, not a published package or a completed
macOS/source-distribution audit.

## Release transport rehearsal (!281)

[Pipeline 3609](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/3609),
commit `21b38c2`, completed with `SLICER_ENGINE_RELEASE_REHEARSAL=1`.
The installed Linux and macOS wheels passed 574 tests (one skipped) and
573 tests (two skipped), respectively, with 100% Python coverage and zero
Pyright errors or warnings. Job 17803 downloaded both wheels and the sdist
through a separate job token, verified their manifest SHA-256 values and
passed `twine check` for all three. The rehearsal suppressed Nexus upload.
The tested packages exclude !280's native changes and !282's estimate
metadata; this verifies the transfer mechanism rather than the final
combined release packages.

## macOS Orca retry: retain the complete source patch

On 2026-11-14, job 17765 stopped after the runner reported a full trace-buffer
filesystem. The GitLab job stayed active after the compiler had exited; its
runner log repeatedly reported the failed buffer write. After confirming that
writes worked and no compiler was running, the stale job was cancelled and
the runner service restarted. Job 17834 then failed during CMake configuration.

The CI entry had restored only `src/libslic3r/CMakeLists.txt` in the cached
Orca checkout. That file belongs to the multi-file headless patch. Its reverse
check failed because one file was original; a forward apply failed because
the other files were already patched. The pinned checkout was
`40ecc66f78ed72dc368e0c1ebe40d77f00cc8a19`.

Applying only the missing file's hunk restored the complete patch: the full
reverse check changed from exit 1 to exit 0. The prepared tracked source diff
then had SHA-256
`c1aabb1b8be432f48183d5393e70a93ab558eb8493c8d261cc47d4ec2b7e71b5`.
CI now retains the source patch and lets the existing CMake reverse checks
handle reuse. No native source, patch, dependency or artifact key changes.
A subsequent build and installed-wheel validation are still required.

## Typed estimate settings and native duration

On 2026-11-14, the estimate-settings checkout extended the public estimate
results with typed settings and native calculation duration. Prusa FDM/SLA
and Orca keep their resolved global print options; Dragonfruit retains the
effective estimator settings. The slice result structure is unchanged.

The local Linux suite passed all 578 tests with 100% Python coverage
(8,265 statements), and Pyright reported zero errors and warnings. A later
four-case lifecycle run also checked JSON round trips of the complete
estimate results, including their settings. These checks used the local
native overlay from the center-transform work, not an installed CI wheel.

On macOS 27 arm64, 28 selected tests passed: 22 wrapper tests, the four
native lifecycle cases and both plates of the real Orca project. That overlay
used the current Prusa CI artifact (`dbdc45e363c15c9432c5781dcf7eaef06c31210bc982d19e15cf79b7aa9ee286`),
the locally linked Orca center-transform binding, and existing Dragonfruit
and UVTools CI artifacts. It was not a clean-machine or installed-wheel
validation of this change. No native source or build inputs changed.

## Explicit center transform: local checks

On 2026-11-14, the center-transform checkout added explicit XY placement
through the existing Prusa and Orca transform settings. The real Orca
project regression now keeps the physical 256 × 256 mm bed while matching
the reference model centers. It retains the earlier second-plate 2 s bound
and does not resolve the documented wipe-path difference.

The Linux suite passed 578 distinct tests with 100% cumulative Python
coverage (8,237 statements). Six generator tests needed a retry with `ruff`
on PATH. Pyright reported zero errors and warnings, and Ruff and strict
OpenSpec validation passed. Eight selected regressions also passed on
macOS 27 arm64: both FDM engines with and without arrangement, the two
real-project plates, and both SLA display orientations with an explicit
center. The FDM tests inspect exported extrusion coordinates and reject
out-of-bounds centers through validation and estimation.

These checks used temporary Python/native overlays. Prusa and Orca bindings
were linked locally against existing upstream build caches, with the changed
runtime and SLA sources compiled on each host; the other backends came from
CI artifacts. These are development checks, not clean installed-wheel or
release-artifact validation of the center change. No MR was merged and
nothing was published.

## Combined CI-native candidate with CORE One profiles

On 2026-11-14, the combined checkout described below was extended with !278 and !279:
the generated Prusa manufacturer profiles and refreshed geometry output
schemas. Its staged Git tree was `0eefb0a2355c4724ca75fd584626250b772cd038`.
No MR was merged. The local wheel used all four native archives downloaded
from GitLab Registry, rather than the locally linked Prusa binding used in
the earlier check. Their `cp312-linux_x86_64` source-key digests were:

| Backend | Digest |
| --- | --- |
| Prusa | `f065fc92c88183716b4544505e22ed72059b94e2b46f39dfdca75304256a507b` |
| Orca | `8b2e0975838babff9b8d826aec62462626abf0f9cbddde0671eb7c9df0e489ef` |
| Dragonfruit | `9ef9a5547158862e6473c060d9b1c331037acda165c1aa177f334629e1df65d9` |
| UVTools | `ec8698bd0ec3077c02a766b686933e5a715c6f5ec3a9d0daae5c89c61483edc3` |

The wheel was 158,236,485 bytes, SHA-256
`56da9f5ed29adacf683aa47e134bcb9a241c6b374645919fc095250b6128d545`.
After installation in a separate Python 3.12.14 environment, it passed all
579 tests, with 100% Python coverage (8,235 statements) and zero Pyright
errors or warnings. All 232 files from the checked Prusa/Orca source notice
directories matched their packaged bytes; the Rust notice registry contained
126 entries. The generated profile-name module and both refreshed output
schema modules also matched the source checkout.

The same wheel passed the offline `ubuntu:24.04` smoke check described below:
four-backend estimation and export, STEP import, CORE One selection, geometry
validation and UVTools metadata/diagnostics. It used a standalone Python
distribution and a wheelhouse, with a 4 GiB container memory limit and no
system ICU or host native libraries. The host suite used Pydantic 2.12.5;
the clean installation used 2.14.3. This local candidate does not verify
the tag-only release transfer, macOS candidate, or completeness of the
dependency/source-distribution audit. Nothing was published.

## Display and support bounds: combined Linux check

On 2026-11-14, a temporary checkout based on `161f384` combined the existing
notice changes from `fix/macos-blosc-z3-notices`, `fix/orca-shiny-stb-notices`
and `fix/prusa-static-notices`, and the island/contact/clearance tests from
`test/dragonfruit-support-clearance`. Its staged Git tree was
`2c7fc28c7c4e322a14e2cfdc7256792c06ee2d5c`. No MR was merged.

In the local Ubuntu build container, `python3 -m pytest --no-cov -q
src/tests scripts/schema_generation` passed 577 tests; one permission test was
skipped because the container ran as root. The container had no network access.
It used a native overlay with the new Prusa display/support checks and the
other three backends from the previously tested native artifacts. The Prusa
binding was linked locally against the 2.9.7 build with sequential default
support routing. This was not an installed-wheel, clean-system, macOS or
coverage check.

The new support-bound regression failed against the previous Prusa binding:
an 8 × 8 mm model on a 10 × 10 mm display succeeded despite clipped support
layers. With the change, both estimate and export reject the placement, with
or without the pad, and no archive is created. A 20 × 20 mm display succeeds,
with matching estimated/exported support usage and nonzero layer pixels
strictly inside the image boundaries. This checks the tested placement; it
does not establish mechanical support quality or complete task 4.4.

A subsequent local test wheel included these changes and the combined notice
files. Its size was 158,224,165 bytes and SHA-256
`46b5905f10521b11b5c78ba99e935a320739a17fade535b1d970ace03a70fadb`.
After installation in a separate Python 3.12.14 environment on the Linux host,
`scripts/run_local_tests.sh` passed all 578 tests with 100% measured Python
coverage (8,205 statements) and zero Pyright errors or warnings. The test script
copied its suite outside the source checkout. This run used Pydantic 2.12.5.
All 114 Prusa and 118 Orca files from the checked source notice directories
were present in the wheel with identical bytes; its Rust notice registry had
126 entries. These checks establish packaging of those files, not completeness
of the dependency or source-distribution audit.

The same wheel was installed offline into a new environment in `ubuntu:24.04`
with a 4 GiB memory limit, no system ICU, and no host environment or native
libraries mounted. A standalone Python distribution, the wheelhouse, fixtures
and `scripts/validate_clean_install.py` were mounted read-only. That smoke
check passed estimation and export for all four backends, Prusa/Orca STEP
import, the Orca CORE One preset, geometry validation, and UVTools metadata
and diagnostics. Its dependency resolution used Pydantic 2.14.3. This was a
local test package, not a release-pipeline artifact or a macOS validation.

On 2026-11-13, an integration wheel was assembled on Linux x86_64 from locally built PrusaSlicer 2.9.7, OrcaSlicer 2.4.2, DragonFruit 0.2.2 and UVTools bindings. It was built from the `fix/installed-wheel-ascii-stl-test` branch using a locally assembled native directory. The package still reports version 0.6.5: it is a test build, not a 0.7.0 release artifact.

The wheel was 158 MiB and its SHA-256 was `e0a501658e21fd1e64efb419a30be7bc70077f3a63133c19c64269a584cbe4e7`. Installing it into a separate Python 3.12 environment and running `scripts/run_local_tests.sh` passed 496 tests with 100% Python coverage and no Pyright errors. This included the UVTools archive test. The test script excluded the large raw STL directories; small project and archive fixtures were included. `ldd` resolved the four extension modules without missing libraries on this host; this does not prove compatibility with other Linux distributions.

A separate `ubuntu:24.04` container without system ICU passed the four slicer lifecycle tests but terminated the Python process on UVTools diagnostics. The .NET runtime reported missing ICU; the same single diagnostic call succeeded with globalization-invariant mode enabled. That experiment does not establish that invariant mode is suitable for UVTools. See [issue #7](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/7).

With app-local ICU bundled and loaded before the runtime, a second local Linux wheel passed seven tests in the same clean Ubuntu container, including archive diagnostics and repeated missing-ICU exception regressions. The final wheel also passed 498 tests with 100% Python coverage and Pyright. The native UVTools artifact retained the ICU libraries and license after packaging and extraction. Coexistence with a .NET runtime already initialized by another library has not been tested. This wheel was 172 MiB and SHA-256 `6c80da996c5a8ae795f3bd02ab02754443e8b8970fd1b28c7a3071788dac2aab`.

On macOS arm64, the same four backends were loaded together from a local native overlay. Four lifecycle cases and the UVTools archive test passed, as did the four ASCII STL regression cases. The updated UVTools bundle was also rebuilt and passed its archive repair check. These were not installed wheel or clean-system tests. The local Orca binary referenced Homebrew libraries, so these results do not verify wheel dependency bundling.

A locally assembled macOS 27 arm64 wheel was delocated and installed in a separate Python environment. Four lifecycle cases, four ASCII STL cases and the UVTools archive test passed; the Linux-only missing-ICU test was skipped. Five further installed-wheel cases passed for STEP import and Orca orientation of STEP and 3MF projects. `otool` inspection of 25 native files found no dependencies pointing to Homebrew or build directories, excluding each library’s own install name. This test wheel was 103 MiB, SHA-256 `a0c685f8e9f0b6d85af79e38f898297eb9cab678908de4b1cdfd517d2e209033`. It was not tested on a clean Mac and did not include the complete Prusa, Orca and DragonFruit license set.

Release verification still requires complete per-backend license packaging, clean-environment tests on both platforms, full license review and the unresolved upstream comparison in [issue #6](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/6). The comprehensive per-platform and real-model release tasks remain open.

## Combined draft changes

A later local integration of the unmerged changes assembled wheels from separately built native components: PrusaSlicer 2.9.7 with sequential default support routing, OrcaSlicer 2.5.0, DragonFruit 0.2.2 and UVTools with the existing-runtime checks. The Python distribution and import package are `pysl1c3r`. The builds also include the three Prusa static-dependency license notices. These wheels were not produced by the release pipeline.

The Linux x86_64 wheel SHA-256 was `e6af0598074902384ea4e9c574eedb0fe07009d7bd0ecd8badd44fdc73087547`. Installed in a separate Python 3.12 environment, it passed 518 tests with 100% measured Python coverage. Pyright against the installed wheel reported no errors or warnings; Ruff, import-linter and strict OpenSpec validation passed.

The macOS 27 arm64 wheel SHA-256 was `b42bfb3b980962db3895ce8d50504c74d2e98a82e5ebccb4814ff182dd3f25f8`. Installed in a separate Python 3.12 environment on the available Mac, it passed 516 tests with 100% measured Python coverage; two Linux-only ICU tests were skipped. This was not a clean-system or macOS 26 test, and this wheel was not independently delocated for release.

The wheels were assembled from local binaries rather than rebuilt as a single release artifact. Their tests do not complete the static-dependency license audit, establish compatibility with other systems, or resolve the branching support variability tracked in [issue #9](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/9).

## Combined draft validation after geometry and profile changes

A further local integration checked the unmerged changes from !196 and !203–!210 together. It used integration base `a19e41b`, the geometry and CORE One branches, and temporary applications of the remaining draft diffs. Conflicts in documentation and the Prusa license test fixture were resolved only in the local test checkout; no merge request was merged. The tested source and test tree was `56511e9232588c023586d33ba083ef46a8e9207d`. The rebased !196 and !203 retain the tested changes, and !204 gained an unsupported-format regression during this check.

The wheels were assembled locally from separately built components: the combined Orca binding, Prusa with the geometry binding, Dragonfruit and UVTools. They included the staged license notices. These are test wheels, not release artifacts:

| Host | Wheel SHA-256 | Python | Test result |
|---|---|---|---|
| Linux x86_64, Ubuntu 26.04.1 | `321b42a72af1fc30f5474c5b162eb0418872229547eaf805ee9b742cb1c49c01` | 3.12.14 | 533 distinct tests passed; 100% Python coverage |
| macOS 27.0 arm64 | `567ad5b2571c4341dc6f5fa76cc57193fda5c33f11e7d894e06b78c67d84f043` | 3.12.16 | 531 distinct tests passed, two skipped; 100% Python coverage |

The initial `src/tests` run passed 527 tests on Linux and 525 on macOS, with two skips on macOS. A subsequent run including `scripts/schema_generation` initially failed six tests on both hosts because `ruff` was absent from the test process `PATH`. The geometry validator's unsupported-format branch was also uncovered. After adding that regression and putting the environment's `ruff` on `PATH`, the six generator tests and the updated geometry test passed on both hosts. The reported coverage combines the original and retry runs with `--cov-append`; it was not obtained from a single uninterrupted run. Pyright reported zero errors and 16 missing-module-source warnings when pointed at the installed Linux wheel.

These results do not establish clean-system compatibility, validate a macOS 26 wheel, complete the dependency license review, or replace release-pipeline artifacts. The unresolved Prusa branching behavior and manufacturer-profile limitations still apply.

## Orca 2.5.1 integrated CI

Pipeline [3669](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/3669) tested commit `1b52fc1ec473cc365bd45e4acb3fbf0a90cd45b3` with Orca 2.5.1 and the Prusa, Dragonfruit and UVTools artifacts. The installed-wheel suite passed 584 tests with one skip on Linux x86_64 and 583 tests with two skips on macOS 27 arm64. Both reported 100% Python coverage and Pyright reported zero errors and warnings. The suite includes real projects and models, plate and material selection, STEP, painted supports, SLA support cases and Sappho.

The Orca native archives used by CI were checksum-verified after upload: Linux SHA-256 `6bd7e679f669a96d143824fb7de2159d33b5f7137aac11803c7a288e1c015c6e`, macOS SHA-256 `b4497377b351eb8d6479523ad64f187a51cb7815745e2290fd5dc5e5126c1cc5`. The other backend artifacts were verified and reused from the parent revision. The Mac build used the pinned static GMP, MPFR and NLopt recipes with a reused SDK; it was not a clean SDK build. The first macOS job was canceled when free disk space fell below 1 GiB; the retry passed after temporary build files were backed up and removed.

These are private CI artifacts, not release packages. They do not resolve the source and license audit, manufacturer-profile gaps, Prusa branching variability, or Orca's cross-platform timing and wipe-path differences tracked in issues [#8](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/8), [#9](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/9) and [#11](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/11).

## Combined CI candidate after Prusa support and notice changes

[Pipeline 3839](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/3839), commit `7296bb4909ea58b06d1cf2e5ca501c7c7c2e6de2`, passed Python quality and installed-wheel tests. Linux job 19013 passed 661 tests with four skips; macOS 27 arm64 job 19121 passed 663 with two skips. Both reported 100% Python coverage, and the Mac job reported zero Pyright errors and warnings. These are private test packages, not a release.

The Linux and macOS Prusa native archive SHA-256 values were `09ec1940b504b214a3763ffa26055a1a9b41725580a3f29fadbc0750bc0f9c9b` and `2d6404fd4d29a08076159d7bd9a979ddfb05e83da5e6fb4c3dc9cd11dd7da0ab`. Each reused the preceding verified build and dependencies. The changed mesh-boolean and branching-sampling objects were rebuilt and relinked; the macOS binding and runtime objects were also rebuilt from the current source. The Mac library dependencies matched the parent archive byte for byte. Local tests using the macOS candidate also passed with network, Homebrew and the build prefix denied. These incremental builds do not establish a clean build or complete the source and license audit.

## Prusa Linux source rebuild

A separate Linux x86_64 build used a clean checkout of PrusaSlicer 2.9.7 revision `450d70dd81c9b8990bc6bc8e690e31f82ddceb11` and the native source from commit `9dbb479852be5afd4fdd2db16a51722ca7af648d`. The source check passed before and after CMake applied the repository patches. The build ran without network access, using the existing LibBGCode, heatshrink and NanoSVG dependency prefix and the build image's system packages. The image ID was `sha256:7f40dcdb84ae0136fc986b6108f5f7db69a59c9693c1aa9074360129031433e3`; it supplied GCC 13.3.0, CMake 3.28.3, Python 3.12.3 and glibc 2.39. pybind11 was 3.1.0.

After CMake installation, the Prusa binding SHA-256 was `0c7aa87d2af5b5f38b35c4796a37c793136efb2da6855a34297ac2b1b15be0bf` and the STEP wrapper SHA-256 was `5898054ef7a8fc3fc42f3e83c9afe7c741856db6e051aebd97f4a87b7743eaf6`. Both files were byte-identical to those in the current Linux Prusa CI archive. Six selected FDM, SLA, STEP, support-island and CORE One profile tests passed with the rebuilt modules. On an overhang model, estimates and resolved settings also matched the existing archive for FDM and SLA with supports enabled and disabled.

This verifies these Linux modules for the stated toolchain and reused dependencies. It does not prove the archive's original source provenance, verify macOS, or complete the source, relinking and license review.

The three non-system dependencies were subsequently built in a fresh directory using the same image, one build job, a 2 GiB memory limit and no network. The cached source archives matched the hashes in the pinned Prusa dependency definitions: LibBGCode `68f82acf1855227d0db8b2af847638dfba0973dab6f568ce879bbb418b732266`, heatshrink `2e2db2366bdf36cb450f0b3229467cbc6ea81a8c690723e4227b0b46f92584fe`, and NanoSVG `e859938fbaee4b351bd8a8b3d3c7a75b40c36885ce00b73faa1ce0b98aa0ad34`. The dependency definitions and CMake modules matched the pinned source. All 36 installed files were byte-identical to the previously used prefix; neither prefix contained symlinks. A SHA-256 of the JSON map from relative filename to file SHA-256, serialized with sorted keys and compact separators, was `8c75f99d07c01c0a2b94f9ac3caf5c7193a9451f61de32a540e7aafa8d574a3e` for both prefixes.

On 2026-11-17, a separate clean checkout and empty dependency directory used
the same image and downloaded those three source archives again. Their hashes
matched the values above, and the 36 installed files produced the same
`8c75f99d07c01c0a2b94f9ac3caf5c7193a9451f61de32a540e7aafa8d574a3e`
manifest. This independently checks those downloads and outputs; it still uses
the image's preinstalled system dependencies.

The CMake configuration selected only those three dependencies and used `DEP_MAX_THREADS=1`, `CMAKE_BUILD_TYPE=Release`, `PrusaSlicer_deps_SELECT_ALL=OFF`, and separate `PrusaSlicer_deps_DEP_DOWNLOAD_DIR` and `PrusaSlicer_deps_DEP_INSTALL_PREFIX` directories. A subsequent offline link reused the object files and link flags from the preceding Prusa build, replacing the four dependency archive paths with paths under the new prefix. The linked module before installation was byte-identical to the previous build output; both had SHA-256 `ad6f7adc7b5c5f7fd0c620a2917514e3e0f833f61e8991dd46d07fd6255c9596`. The image's system packages and previously compiled object files were reused. This does not establish provenance for the originally published archive or a clean macOS build.

## Prusa Linux rebuild with both support patches

On 2026-11-16, a fresh checkout of PrusaSlicer `450d70dd81c9b8990bc6bc8e690e31f82ddceb11` and an empty build directory were configured for the native sources in commit `7beee45`. CMake applied the repository patches, including the PLY and branching-sampling patches; the corrected source checker in `2f92535` passed on an equivalent clean checkout and on the patched checkout after the build. The same Ubuntu 24.04 build image and the independently rebuilt three-library prefix described above were reused. Compilation ran offline, one job at a time, with GCC 13.3.0 and pybind11 3.1.0.

With absolute `PRUSA_SOURCE`, `BUILD_DIR`, `DEPS_PREFIX`, `PYBIND11_DIR` and `INSTALL_DIR` paths prepared in that image, the native build used:

```sh
python3.12 scripts/check_native_source.py prusa "$PRUSA_SOURCE"
cmake -S src/native/core -B "$BUILD_DIR" -G Ninja \
  -DSLICER_ENGINE_SOURCE="$PRUSA_SOURCE" -DSLICER_ENGINE_BACKEND=prusa \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH="$DEPS_PREFIX" \
  -DPython_EXECUTABLE=/usr/bin/python3.12 -Dpybind11_DIR="$PYBIND11_DIR"
cmake --build "$BUILD_DIR" --parallel 1
python3.12 scripts/check_native_source.py prusa "$PRUSA_SOURCE"
cmake --install "$BUILD_DIR" --prefix "$INSTALL_DIR" --component python
```

The installed STEP module matched the CI artifact byte for byte (`5898054ef7a8fc3fc42f3e83c9afe7c741856db6e051aebd97f4a87b7743eaf6`). The freshly installed Prusa module had SHA-256 `1db14305b92ebcf244d0c70bfc604b399333ff27feef1f4814df9b6a2e0d6616` and contained the same path twice in its RPATH. After replacing the duplicate `$ORIGIN/../lib` entry with one entry, its SHA-256 was `990a3c7f112982ba7fd557a433c0ab7f01d5acc79ec5b4618507a54c124cf6e5`, identical to the CI archive module. Its `.text` and `.rodata` sections matched before RPATH normalization.

Ten selected FDM, SLA, STEP, CORE One and support regressions passed, including branching estimate/export comparisons for two real models. Four single-threaded FDM/SLA estimates with supports on and off exactly matched the CI candidate. Tests used the packaged shared libraries; the 81 library names common to the fresh install and package matched byte for byte. The image's system packages and the previously rebuilt dependency prefix were reused; this does not establish a clean system-dependency build, macOS reproducibility or complete license provenance.

## Orca Linux source rebuild

On 2026-11-16, OrcaSlicer 2.5.1 revision `eef7710cb102fdb51a9bcdbd9efd61047f44774a` was built from a fresh checkout and empty object directory using the headless sources and patches at commit `f26f91a`. Configuration, compilation and installation ran without network access in the same Ubuntu 24.04 image used for the Prusa rebuild. The source checker passed before configuration and after the patches were applied. The build used GCC 13.3.0, CMake 3.28.3, Python 3.12.3, pybind11 3.1.0 and one compiler job. It reused the existing Orca and Prusa dependency prefixes and the image's system packages; no `uv` executable was downloaded for the disabled GUI.

With absolute paths to the checkout, build and install directories and both existing dependency prefixes, the native build used:

```sh
python3.12 scripts/check_native_source.py orca "$ORCA_SOURCE"
cmake -S src/native/core -B "$BUILD_DIR" -G Ninja \
  -DSLICER_ENGINE_SOURCE="$ORCA_SOURCE" -DSLICER_ENGINE_BACKEND=orca \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH="$ORCA_DEPS_PREFIX;$PRUSA_DEPS_PREFIX" \
  -DPython_EXECUTABLE=/usr/bin/python3.12 -Dpybind11_DIR="$PYBIND11_DIR"
cmake --build "$BUILD_DIR" --parallel 1
python3.12 scripts/check_native_source.py orca "$ORCA_SOURCE"
cmake --install "$BUILD_DIR" --prefix "$INSTALL_DIR" --component python
```

The installed binding SHA-256 was `305033ead9b9d6af741b25a8f55edbdbc80bc33b0c5f6f8d79c285d0d823ac7b`, versus `5cc958fb44a3e025ab9e64ff384a341df2994dbb68c940830efb3bdb856e0386` in the CI archive. The installed RPATH contained `$ORIGIN/../lib` twice; normalizing it to one entry still produced a different file. The `.text` and `.rodata` sections and dynamic-library dependency names matched. After RPATH normalization, the only compared file-backed ELF sections with different bytes were `.note.gnu.build-id`, `.dynstr` and `.dynamic`. This is not a byte-for-byte reproduction.

The archive binding was previously relinked with CMake's temporary `-Wl,-rpath,::::::::::::::` placeholder removed. Repeating that link from the freshly built objects, with the same placeholder removed and a different output path but no other changes to the generated link command, produced a binding with SHA-256 `5cc958fb44a3e025ab9e64ff384a341df2994dbb68c940830efb3bdb856e0386`: byte-identical to the CI archive. This reproduces that earlier relinking procedure using fresh source and objects; it does not make the unmodified CMake install byte-identical or verify the reused dependencies.

The freshly built binding passed four selected Linux integration cases: both plates of the real multi-material project, native estimate/slice/project export, and STEP import through a Unicode path. The test overlay used the existing packaged shared libraries; the 78 library names common to that overlay and the fresh install matched byte for byte. An initial test run failed because the user's `/tmp` quota was exhausted; the passing run used a temporary directory on the project filesystem. These checks do not establish a clean dependency build, macOS reproducibility or complete license provenance.

## Clean Ubuntu 24.04 smoke test

The Linux test wheel above was installed into a new virtual environment in `ubuntu:24.04` image `sha256:2198e4c65076e9cb0b3d695219df667c0e3b0072da64ca3c2648aca17dcecaf5` (glibc 2.39) with no network and a 4 GiB container memory limit. The container had no system ICU. A separately mounted Python 3.12.14 distribution and a wheelhouse supplied Python and dependencies; the installed versions included Pydantic 2.14.3. No host Python environment or native libraries were mounted.

`scripts/validate_clean_install.py` estimated and exported `CaliCat_Platform.stl` with all four backends, read `box.step` with Prusa and Orca, estimated the model with the Orca CORE One profile, ran mesh validation, and read and diagnosed `prusa-native-estimate.sl1` with UVTools. The outputs included two G-code files, one SL1 and one CTB. The STL, STEP and SL1 SHA-256 values were respectively `48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`, `1317fd9119c64858d077b792e70988ae983386aa0826d19cf0c1dfcdcc3f0b4d` and `bc70f0bd68529c678c375bf7c38bda9e508e756f2487dd4e22281bd51108808c`. This smoke test checks execution and file creation; it does not verify physical print quality, all archive features, or other Linux distributions.

To repeat, provide directories containing the standalone Python distribution, the combined wheel, and wheels for its declared dependencies as `PYTHON_ROOT`, `WHEEL_DIR`, and `WHEELHOUSE`. From the project root:

```sh
docker run --rm --network none --memory 4g \
  -v "$PYTHON_ROOT:/python:ro" -v "$WHEEL_DIR:/wheel:ro" \
  -v "$WHEELHOUSE:/wheelhouse:ro" -v "$PWD/src/tests/test_data:/fixtures:ro" \
  -v "$PWD/scripts/validate_clean_install.py:/smoke.py:ro" ubuntu:24.04 \
  sh -ec '/python/bin/python3 -m venv /tmp/venv; /tmp/venv/bin/python -m ensurepip; /tmp/venv/bin/python -m pip install --no-index --find-links=/wheelhouse /wheel/*.whl; cd /tmp; /tmp/venv/bin/python /smoke.py /fixtures/raw_data/fdm_stls/CaliCat_Platform.stl /fixtures/models/box.step /fixtures/models/sla/prusa-native-estimate.sl1 /tmp/slices'
```

## Combined macOS arm64 candidate

On macOS 27 arm64, a local wheel was assembled from commit `8dab90c`, with the Photon M7 Max profile and its tests from commit `3f6b3b8` overlaid. This composition is not an existing branch or a published release. Its SHA-256 was `a0cecac96e7978552319cdf26c46830cda60a0d15ffa8b955792524a3f725bc9`.

The wheel used the CI Dragonfruit and UVTools artifacts and the current Orca artifact from [job 20397](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/20397). Orca was rebuilt with existing dependency prefixes, not from clean dependencies. The Prusa archive used the older cache key because an archive for the current key was unavailable. The only changed Prusa-keyed source was Orca-only code in `runtime.cpp`: compiling it with the Prusa flags on this Mac produced the same object as the cached Prusa build. This is evidence about that object, not a current-key CI artifact or a clean Prusa rebuild.

The installed wheel passed `scripts/validate_clean_install.py` for all four engines, STEP import, the CORE One profile, geometry validation, UVTools archive inspection and slice export. The test also passed with macOS sandbox rules denying network access and reads from Homebrew and the native build directory. It used the existing Python environment and its installed dependencies; it was not a clean macOS installation.

With the wheel installed and the source test fixtures available, the full suite passed: 725 passed, six Linux-specific tests skipped, and 100% Python coverage. The initial run failed the benchmark test because `psutil` was absent from the test environment; after installing that development dependency, the full suite was rerun successfully. These tests do not replace a current-key Prusa artifact or release-pipeline rehearsal.

## Source archive with prebuilt native artifacts

On Linux, the source archive generated from commit `745ed5d` was extracted and `scripts/build_wheel.sh` was run from the extracted directory with `SLICER_ENGINE_NATIVE_DIRECTORY` pointing at the earlier combined CI artifacts. The resulting wheel SHA-256 was `4d7bbe892a2a8a140d5da265d6238f65a1e946dd07100e5b7ba88bde704bd161`. The Prusa, Orca, Dragonfruit and UVTools bindings and `Probe.dll` matched the supplied artifacts byte for byte. The wheel was extracted and its package passed the UVTools integration check on the SL1 and CTB fixtures using the existing Python environment.

The first build attempt exhausted the `/tmp` quota; the passing build used `TMPDIR` on the project filesystem. This verifies the source archive and wheel assembly with prebuilt artifacts. It does not verify a clean native source build, artifact provenance or a release wheel.
