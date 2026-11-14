# Integrated native test for 0.7.0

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

## Combined regression after support and profile changes

On 2026-11-14, a temporary local checkout combined !196, !203–!219 and the earlier integration base without merging any merge request. Its Git tree was `7ff498b57007af15e95a33aa7bb83aeb02dc5138`. The Prusa routing branch has different history and produces Git conflicts against this checkout; resolving those conflicts by retaining the checkout's files yields the same tree, including the routing patch. The Python files used by the tests matched this checkout.

| Host | Python | Result |
|---|---|---|
| Linux x86_64 | 3.12.14 | 542 passed; 100% Python coverage |
| macOS 27.0 arm64 | 3.12.16 | 540 passed, two skipped; 100% Python coverage |

Each result is from a single run covering `src/tests` and `scripts/schema_generation`. On macOS, `--import-mode=importlib` was needed to load the locally assembled package rather than the source directory without bindings. Both hosts used existing Orca, Dragonfruit and UVTools binaries and a locally relinked Prusa binding containing the sequential default-tree routing and local branching random generator. The macOS binding was not rebuilt with the debug-only PLY include change. The Orca filament-flow regression passed on both hosts. These runs do not verify newly built release artifacts, macOS 26 compatibility, all static dependency licenses, or physical support quality.

## Linux wheel with combined Prusa changes

A later local test linked the Prusa binding with both the sequential and locally seeded support changes and the release build's PLY include restriction. Twenty-seven selected Prusa support, geometry, plate and settings tests passed against that binding. A wheel and sdist were then assembled from the locally staged components with `scripts/build_wheel.sh`; their SHA-256 values were `48594a57d56e8867619ca2139478fcc308588cf89ddef189bad00fb30c24e961` and `ad48ea4c8fd4f6938f228180bb0c0761184990903e9b90484f70644834116a2f`, respectively. This was a relink and assembly of existing objects, not a clean native rebuild.

The wheel passed the Ubuntu 24.04 clean-container smoke test described above, including all four estimate and export paths, both STEP readers, Orca CORE One, geometry validation and UVTools archive diagnostics. The container had no network or system ICU. This result does not replace a release build or complete the license review.

## macOS wheel with combined Prusa changes

On macOS 27 arm64, the PLY-related release object was compiled and linked with the same two support changes. The resulting locally assembled binding passed the same 27 selected Prusa tests. A wheel was built and delocated through `scripts/build_wheel.sh` with `MACOSX_DEPLOYMENT_TARGET=27.0`; its SHA-256 was `cc85dc452d1b1e3d942dc862bb98ae4c77773feede940ccd745157fcd751c1df`. The accompanying sdist SHA-256 was `7e54e3b823054c5e48f1af59d8ed85514494b795927052c4fdd51c0fca6ae342`.

The wheel installed offline into a new virtual environment on the same Mac. The smoke script passed estimate and export for all four backends, both STEP readers, the Orca CORE One profile, geometry validation and UVTools archive diagnostics. This was not a clean macOS host or a native rebuild of every component, and it does not establish compatibility with macOS 26 or complete the license review.

## Combined CTB and UVTools regression

A local checkout combined the post-review integration tree with the Dragonfruit CTB branches through !239 and the UVTools branches through !240. Resolving conflicts was necessary in the UVTools binding, stub, tests and documentation; the resolution retained the UVTools branch's binding changes and both sets of functionality. No merge requests were merged. The tested Git tree was `effcdf493e42fb2c71decc080361720e8ab21b34`; its README was edited locally to describe the combined behavior. A later documentation-only commit on !239 removes the obsolete statement that encrypted CTB metadata is unavailable.

On macOS 27.0 arm64 with Python 3.12.16, 557 tests passed and five Linux-specific tests were skipped. These tests used a local Python overlay, a rebuilt Dragonfruit release binding, and the rebuilt UVTools managed and native bridge. Prusa and Orca binaries were reused from the earlier local integration build. The run did not measure Python coverage.

On Linux x86_64 with Python 3.12.14, all 562 tests passed using a release-mode Dragonfruit binding built from the combined checkout and a rebuilt UVTools bridge; Prusa and Orca were reused from the earlier integration build. The first run used a debug Dragonfruit binding and was stopped during the expensive Sappho regression; it is not counted as a result. Pyright reported zero errors and 33 missing-native-source warnings in the source checkout.

These are local overlay tests of `src/tests`, without coverage measurement. They do not verify a newly published wheel, clean hosts, macOS 26 or physical print quality. In particular, five macOS skips cover Linux-only ICU and OpenSSL tests.

## Combined CTB motion, encrypted metadata and Sappho contacts

A subsequent local checkout combined the latest CTB motion and encrypted metadata branches through !244 and the Sappho contact regression !241. Conflicts in the README and OpenSpec notes were resolved locally; no merge requests were merged. The tested Git tree was `af2738d45af83200b7fa1213cbeb9c780cadfef4`.

The Dragonfruit release binding was rebuilt from that checkout on Linux x86_64 and macOS 27 arm64. Targeted CTB motion, UVTools API and Sappho integration tests passed: 58 on Linux, and 53 on macOS with five Linux-only tests skipped. These runs used existing Python overlays and reused the earlier Orca, Prusa and UVTools binaries. They did not measure coverage or validate release wheels, other operating system versions or physical print quality.

## Combined CTB estimate changes

A later local checkout also included the CTB estimate changes from !245. The tested Git tree was `eff703516fe6b8a5a19dc92b513420657b658d74`; README and OpenSpec conflicts were resolved locally, and no merge requests were merged. Both hosts used locally rebuilt Dragonfruit release bindings with the existing Python overlays and reused the previous Orca, Prusa and UVTools binaries.

The full `src/tests` run passed 601 tests on Linux x86_64 and 596 on macOS 27 arm64, with five Linux-only tests skipped on macOS. The first macOS attempt had one failure because the temporary environment lacked `psutil`; the reported run includes it.

A separate run of `src/tests` and `scripts/schema_generation` with Python coverage passed 607 tests on Linux and measured 8,167 statements with zero missed. The corresponding macOS coverage process also exited successfully with the 100% threshold; a subsequent coverage report showed 8,167 statements and zero missed. Its text log was unavailable after coverage cleanup; the log and coverage data shared a filename prefix, so the test count for that run was not retained. These checks do not establish native-code coverage, release-wheel contents, macOS 26 compatibility, or physical print quality.

## Wheels with combined CTB estimate changes

The same checkout was packaged using `scripts/build_wheel.sh` and locally assembled prebuilt stages. Dragonfruit was rebuilt from the combined source; Prusa, Orca and the UVTools runtime were reused from earlier stages. The Linux x86_64 wheel SHA-256 was `e83a9182a0b26fba99bee093902bde8e223e6ad6948d3ff997f360c2089fa71a`; the delocated macOS 27 arm64 wheel SHA-256 was `143904ff52e1f4f7910045dd0bec8895a9f92c16502a06efcb6b755018b51755`. Both builds produced an sdist with SHA-256 `6393d14352a901f04c6a5d2266d29408b4c79acf202bc11dd801c5dba9f6a637`.

Each wheel was installed offline into a fresh virtual environment outside the checkout. On each platform, the four-backend estimate and export, STEP, CORE One, geometry and UVTools smoke checks passed, followed by 42 selected CTB, encrypted metadata and Sappho integration tests using the installed package. The Linux wheel also passed the same four-backend smoke check in the network-isolated Ubuntu 24.04 container described above, without system ICU. Its Dragonfruit binding, UVTools bridge and managed probe matched the tested native overlay byte for byte.

These are locally assembled test wheels, not release artifacts or clean builds of every native dependency. The macOS check ran on the build host and only covers macOS 27 arm64. The license audit and release artifact verification remain open.

## Dragonfruit native artifact targeting macOS 26

On the available macOS 27 arm64 host with SDK 27.2, `SLICER_ENGINE_BACKEND=dragonfruit` and `MACOSX_DEPLOYMENT_TARGET=26.0` produced a backend build wheel tagged `macosx_26_0_arm64`. Its only native library is the Dragonfruit binding; `vtool` reports minimum macOS 26.0, and delocate accepted its dependencies. The wheel SHA-256 is `c4d1c166c8710449b37e7eb5981e4e170bd3b7b472f3f016d3c258e34f74b97d`. `scripts/native_artifacts.py` extracted a Dragonfruit native archive with SHA-256 `b8240aecd3e6be994cb326b0443bfafb931927dd64c5519a7f804d9397b0ebcb` and checked the presence of the binding and license.

The 26-targeted binding passed the 42 selected CTB, encrypted metadata and Sappho tests on the macOS 27 host when placed in the previously tested full package. That mixed package includes macOS 27 libraries and is not a macOS 26 wheel. Prusa, Orca and UVTools still need 26-compatible native dependencies; in the existing stage their bindings, Emgu CV, OpenSSL and XZ libraries include components declaring minimum macOS 27. No test was run on macOS 26.

As a dependency experiment, [XZ 5.8.4](https://github.com/tukaani-project/xz/releases/tag/v5.8.4) and [OpenSSL 3.5.9](https://github.com/openssl/openssl/releases/tag/openssl-3.5.9) were built from source on macOS 27 with `MACOSX_DEPLOYMENT_TARGET=26.0`. XZ used `./configure --disable-static --enable-shared`; OpenSSL used `./Configure darwin64-arm64-cc shared no-tests`. The downloaded source SHA-256 values matched the Homebrew formula records: `0014c7886930454fe8bd4228665b51af55eeae560ea135c9c4cd33f55b2591d9` and `603f5602e2eef00d77fbd429d34dcd5822bb301757a1bc9cdb24c670f1eb859a`, respectively. `vtool` reported minimum macOS 26.0 for both produced libraries.

Replacing XZ and OpenSSL in a temporary copy of the macOS 27 package passed the four-backend estimate/export, STEP and UVTools smoke checks on that host; dyld confirmed that the replacement libraries were loaded. XZ exported all symbols from the inspected Homebrew XZ library. The OpenSSL build omitted 38 symbols exported by the Homebrew build; none matched undefined symbols in the Orca binding. This limited check does not establish full ABI compatibility or macOS 26 execution, and these experimental libraries were not packaged for release.

A second OpenSSL 3.5.9 build used the Homebrew formula's `enable-ec_nistp_64_gcc_128`, `no-ssl3`, `no-ssl3-method` and `no-zlib` options, plus `no-tests`. With the same macOS 26 deployment target, its exported symbol names matched the Homebrew library exactly. The mixed package passed the same smoke checks and 73 native integration tests on macOS 27. The build embeds temporary `OPENSSLDIR`, engine and module paths, so it is not a release-ready library. Matching exported names and passing these tests do not establish complete ABI or macOS 26 compatibility.

A third OpenSSL build kept those options and used `/usr/local` as the installation prefix and `/etc/ssl` as `OPENSSLDIR`, with installation staged under a temporary `DESTDIR`. Its `libcrypto.3.dylib` reported minimum macOS 26.0 and had the same exported symbol names as the inspected Homebrew library. An experimental overlay replaced the Orca library, adjusted its install name and signed it locally. On macOS 27, an Orca estimate passed and dyld confirmed loading the replacement; 26 selected orientation, profile, geometry and prepared-mesh tests also passed. The first test attempt failed during collection because the test fixtures were absent from `PYTHONPATH`; the reported run included them. Standard absolute engine and module paths do not make the library relocatable, and this experiment does not establish full ABI compatibility, macOS 26 execution or release readiness.

## UVTools native artifact targeting macOS 26

An experimental Emgu CV mini build used upstream tag `5.0.0` at `a2309f10cd43ef2ca1b4fa0f3d3548eacfa0b5be` and its pinned OpenCV revision `2b862f17fc625948d75840300a3837c4d0defa7a`. The OpenCV build information in the original Emgu 5.0.0.6584 NuGet library reports the same OpenCV revision. The build used the upstream macOS mini module configuration, static OpenCV and ARM optimizations, with `MACOSX_DEPLOYMENT_TARGET=26.0`. Its exported symbol names matched the original `libcvextern.dylib`; the original package does not record an Emgu source commit, so this does not by itself prove identical source or ABI.

The new library replaced the NuGet copy in a locally rebuilt UVTools bundle. The native bridge and Emgu library both report minimum macOS 26.0. A scan of all 18 Mach-O files in the extracted native artifact found none declaring a minimum above 26.0; delocate also accepted the backend build wheel. Its SHA-256 was `4328eedfd19ab17c6f51d9a4668d4683ddb2b916edd82160b4e20678787dd92c` and the locally extracted UVTools native archive's SHA-256 was `fc97b6719977b8ccb3651af8501d672408c1edb79f41b2338802d4d84faa1701`.

On macOS 27, the extracted bundle passed relocation and SL1/CTB empty-layer repair checks, 53 integration tests with five Linux-only skips, SL1-to-CTB conversion and selected CTB layer checks. A mixed-package smoke test also passed and dyld confirmed loading the new bridge and Emgu library. A local full-wheel attempt combining this bundle with the 26-targeted Dragonfruit, XZ and OpenSSL experiments was rejected by delocate only for the Prusa and Orca bindings, which still declare macOS 27. The test used experimental OpenSSL with temporary embedded paths. No resulting artifact has been tested on macOS 26, independently audited for licenses, or published.

## Combined wheel targeting macOS 26

Prusa and Orca were subsequently rebuilt from the pinned sources for macOS 26 arm64, using separately built dependencies with the same target. A sample object from each of 92 static dependency archives declared minimum 26.0; this sampling does not establish the target of every object. The Prusa wheel included explicitly supplied XZ notices; the Orca wheel included XZ and OpenSSL notices. Their native archives were combined with the previously built Dragonfruit and UVTools archives using the artifact extractor's conflict checks.

The combined wheel passed delocate's architecture and deployment-target checks. Its SHA-256 was `54e3bdd1827a9ce34b526ba5aa65f599d7f6f713b0f44291135520c157ee9303`. Inspection of all 24 Mach-O files found eight declaring minimum macOS 26.0, two declaring 15.0 and 14 declaring 12.0. It installed offline in a new virtual environment on macOS 27.0 arm64, where estimates from all four slicers ran successfully.

The selected native, geometry, Orca, Prusa, CTB and UVTools integration tests produced 149 passes and five Linux-only skips. One UVTools test initially failed because the isolated test directory lacked its helper script; after adding the script to that directory, the test passed separately. Subsequent runs against the installed wheel passed the full integration directory (263 tests, five Linux-only skips) and unit directory (333 tests). The new external macOS notice test passed separately. These runs did not measure coverage. This wheel is experimental: it has not run on macOS 26, undergone the complete license and source-obligation audit, or been published.

A later combined run against the installed wheel, including unit tests, integration tests and schema-generator tests, passed 603 tests with five Linux-only skips. It measured 8,167 Python statements, zero missed, using the repository's coverage configuration, which excludes abstract methods. The first attempt had three missing native-source files in the isolated test tree and did not load that coverage configuration; after correcting both, the reported run passed. The updated Homebrew and external notice tests also passed separately. This does not measure native-code coverage or establish execution on macOS 26.

On the same Mac, `scripts/benchmark_runtime.py` ran 30 estimates per backend in separate processes using the installed wheel, two threads, default settings and memory release enabled. The input was `CaliCat_Platform.stl`, SHA-256 `48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`. The first time below is the first estimate after engine construction; warm values are medians of the other 29. RSS is process memory; CPU time is process time.

| Backend | First wall s | Warm wall median s | Warm CPU median s | Peak RSS MiB | RSS after first / last MiB | Errors |
|---|---:|---:|---:|---:|---:|---:|
| Prusa FDM | 0.024 | 0.012 | 0.020 | 88.3 | 86.9 / 87.8 | 0 |
| Orca | 0.070 | 0.046 | 0.083 | 94.5 | 93.2 / 94.3 | 0 |
| Prusa SLA | 0.393 | 0.375 | 0.701 | 242.4 | 201.6 / 219.3 | 0 |
| Dragonfruit | 0.006 | 0.002 | 0.002 | 80.1 | 79.9 / 80.0 | 0 |

These are local measurements of one small model without CPU isolation, not general performance or memory bounds. The first and last RSS values do not establish whether the SLA increase is retained memory, a leak or a stable plateau; longer and varied workloads are needed. The run did not exercise error recovery or macOS 26 execution.

A follow-up ran 200 consecutive Prusa SLA estimates in one process on macOS 27, alternating that CaliCat and an 8 × 8 × 5 mm box (SHA-256 `c22013f4f47918018ee46a8e9eabf621a46d1fd72c09ce0d9443c80908f2201d`). It used two threads and memory release; there were no errors and peak RSS was 239.09 MiB. Median RSS after each group of 20 estimates was 214.66, 215.09, 215.52, 215.63, 215.97, 214.64, 214.69, 209.25, 209.26 and 214.91 MiB. For this short two-model workload, RSS fluctuated rather than increasing monotonically after the initial rise. This does not rule out leaks with larger or longer workloads.

## Prusa SLA comparison with the official macOS release

On macOS 27.0 arm64, the combined wheel's existing Prusa binding was compared with the signed official PrusaSlicer 2.9.7 macOS executable. The comparison used two threads, the bundled profiles, supports and pad enabled, and a 256 × 256 SLA display. The reference exported SL1 archives; the binding estimated without exporting. Each pair used the same input and settings. The executable SHA-256 was `3cd83fba86b4e4f1293412e907f4deede8bbe01600de0dde0a165bb57327495d` and the binding SHA-256 was `d649bbf13c36b7569f549cec3c90db396f49a6296e4a33a9bf276ce5e39b053c`.

| Model | Estimate ml | Official SL1 ml | Difference ml | Time difference s | Within tolerance |
|---|---:|---:|---:|---:|---|
| cap.stl | 69.540925735 | 69.554760 | -0.013834265 | +0.000000310 | No |
| CaliCat_Platform.stl | 3.377606849 | 3.377607 | -0.000000151 | -0.000000255 | Yes |
| 75mm_frances (1).stl | 3.588377306 | 3.588377 | +0.000000306 | +0.000000287 | Yes |

The thresholds were 0.00001 ml and 0.00001 s. A second independent `cap.stl` comparison produced the same values. This confirms a difference from the official release for this configuration; it does not establish its cause or physical print accuracy. Earlier comparisons with a patched CLI are documented in `prusa-2.9.7-estimate-comparison.md`.

An additional `cap.stl` comparison kept supports enabled and disabled the pad in both paths. The binding estimated 62.396654792 ml; the official SL1 recorded 62.410489 ml, a difference of -0.013834208 ml, with a time difference of +0.000000236 s. The volume difference remained nearly identical to the supported run with the pad enabled. This narrows the observed case but does not prove the cause of the discrepancy. The comparison used a temporary copy of `scripts/compare_upstream.py` with `pad_enable=False` and `--pad-enable=0`; the official executable was a new copy with the same SHA-256.

With the same support and no-pad settings but one thread in both paths, the binding again estimated 62.396654792 ml and the official SL1 recorded 62.396655 ml. The difference was -0.000000208 ml and +0.000000236 s, within the existing tolerances. This single-threaded result is consistent with the previously observed sensitivity of upstream support-tree routing to parallel execution; it does not prove the exact mechanism or bound differences for other models. The temporary comparison script set the binding and official `--threads` to one; the official executable retained the same SHA-256. One earlier reference attempt timed out during startup and produced no comparison result.

With both supports and pad disabled, a further comparison used the same three models and thresholds:

| Model | Estimate ml | Official SL1 ml | Difference ml | Time difference s | Within tolerance |
|---|---:|---:|---:|---:|---|
| cap.stl | 60.743841702 | 60.743842 | -0.000000298 | -0.000000137 | Yes |
| CaliCat_Platform.stl | 1.863519939 | 1.863520 | -0.000000061 | +0.000000298 | Yes |
| 75mm_frances (1).stl | 1.646310218 | 1.646310 | +0.000000218 | -0.000000160 | Yes |

This run used a copy of the same official executable outside the disk image; its SHA-256 matched. The earlier executable on the mounted image stopped responding during startup, including for `--help`. These results isolate neither the supported `cap.stl` discrepancy nor all support and pad configurations.

A further comparison used the real `Alien.stl` fixture (SHA-256
`8c71246acce3b6b00b6041e3d522df0ae1b4d008665d83fb96aea45ff416df84`),
the same SLA profiles, supports and pad enabled, and a 256 × 256 display. It
used the same official executable and a later locally assembled macOS 26-targeted
wheel running on macOS 27; its Prusa binding SHA-256 was
`142b984eddeb26e90cfe3debe86ac8856300634a40ce20bb002c5a3acdd97cfb`.

| Threads | Estimate ml | Official SL1 ml | Difference ml | Time difference s | Within tolerance |
|---|---:|---:|---:|---:|---|
| 2 | 21.391667587 | 21.282214 | +0.109453587 | -0.000000286 | No |
| 1 | 21.391667587 | 21.391668 | -0.000000413 | -0.000000286 | Yes |

Two further independent two-thread runs returned the same estimate and official
volume as the first. The one-thread row is one run using a temporary copy of
the comparison script with the thread count changed in both paths. Tolerances
remain 0.00001 ml and 0.00001 s.

To isolate our default-tree routing change, an experimental binding restored
Prusa's parallel execution policy for that step, recompiled the changed source
file and relinked it into a copy of the existing native inputs. At two threads,
it estimated 21.442079567 ml; the official export in that comparison recorded
21.282214 ml. Three further estimates in separate processes repeated the same
binding value. A control binding relinked from the unchanged native inputs
estimated 21.391667587 ml, matching the installed wheel. The experimental and
control binding SHA-256 values were
`b7bd92250842e43c8a6561428ff7643de32d6281e7bc3cd3fa7baa74ae14d9df` and
`42727f92a7b39a4e1593e49bfd3c7eebcf75de236fb1297d5bc34884daa2712e`.

Restoring parallel routing changes this model's result, but does not reproduce
the official two-thread volume. Other build or execution differences remain
possible; these measurements do not establish the full cause, a general error
bound or physical print quality. The experimental binding was not packaged.

For the official supported exports with pad, pixel comparison of the 256 × 256
layer images found differences on 1,943 of 2,339 layers between the one- and
two-thread runs. With supports and pad both disabled, the two official exports
had identical pixels on all 2,219 layers and each agreed with the estimate to
within 0.00001 ml. With supports enabled and pad disabled, the estimate was
18.911664237 ml in both runs; official exports reported 18.911664 ml with one
thread and 18.834917 ml with two. Their images differed on 1,923 of 2,319
layers. Each of these comparisons used one export per thread count. The image
check identifies different layer pixels at this resolution; it does not isolate
the support-tree operation that produced them or establish print quality.
