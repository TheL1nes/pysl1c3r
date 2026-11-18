# macOS native source audit

This documents historical local experiments on earlier artifacts. The build
cache described below has since been removed; current candidate artifacts use
separate GMP, MPFR and NLopt dynamic libraries. The remaining source and
distribution audit is tracked in OpenSpec tasks 7.1 and 9.2.

The local macOS 26-targeted Prusa and Orca bindings link GMP, MPFR and NLopt
as static archives. `otool -L` lists no GMP, MPFR or NLopt dynamic library for
either binding. This observation concerns the tested build, not custom
dependency prefixes or other platforms.

The local Prusa wheel contains no `.o` or `.a` files. Its source distribution
contains `scripts/build_wheel.sh`, pinned revision files and 12 core patches,
but no GMP, MPFR or NLopt C/header source files. The separate build cache
contains 22 downloaded dependency archives (426 MiB); that cache is not part of
the wheel or sdist.

The included license notices and source URLs do not by themselves establish
that the distribution's source and relinking arrangements are sufficient.
Review the applicable licenses, including the relevant options in section 6 of
[LGPL 2.1](https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html), and
prepare and verify the arrangements before publishing. These observations do
not complete the audit of other dependencies.

A local, unpublished source-input prototype for the tested Prusa and Orca
builds was assembled on macOS 27. It contains the two patched source trees,
the project sdist, 27 dependency downloads, XZ and OpenSSL source archives,
and five build-configuration scripts. The compressed archive is 773 MiB and
its SHA-256 is
`7a44b53ebe1265dce26889d07461db98754fd7478b07a2b88ac6caf002e51470`.
All 27 dependency downloads, both extra source archives, five scripts, four
selected patched source files and the sdist were checked against the inputs by
checksum; Git metadata was excluded.

This is an experimental local bundle, not a release artifact or a verified
offline rebuild. Other files in the two source trees were not compared
individually, and it does not include every toolchain or platform dependency,
object files, or the Dragonfruit and UVTools source inputs. Source and
relinking arrangements remain open.

## Local relinking experiment

On macOS 27, the original native build directories and their linker commands
were used to link new Prusa and Orca bindings with separate copies of GMP,
GMPXX, MPFR and NLopt. A small object containing a test symbol was added to the
copied NLopt archive, and the linker was told to retain that symbol. `nm`
found it in both resulting bindings. Both declared minimum macOS 26.0.

The bindings' two dynamic-library paths were adjusted to the libraries in a
copy of the installed wheel and the modules were signed locally. On that host,
Prusa FDM, Prusa SLA and Orca estimates ran, and the native and geometry
integration tests passed 78 cases. This was a local overlay, not a rebuilt
wheel or a clean-machine test.

The experiment used the existing build trees, SDK and local libraries. The
extra NLopt object did not change optimizer behavior, and the separate source
prototype does not contain the required object files or a relinking procedure.
It therefore demonstrates a local technical step, not reproducible offline
relinking or satisfaction of distribution obligations.

A second local prototype collected the link inputs and a relink script into a
separate 118 MiB compressed archive, SHA-256
`b279e4ea88bc543622c7a8c105ddfa4558effac83713c81e7fc3249bc336e233`.
It contains 78 distinct Prusa inputs, 73 Orca inputs and an NLopt copy with the
same test symbol. After extraction to another directory, both bindings were
linked using those inputs while a macOS sandbox denied network access and reads
from the original source, build and dependency directories. Independent probes
confirmed those denials. The Apple compiler and SDK on the same host remained
available. The symbol appeared in both outputs; an overlay using them passed
78 native and geometry integration tests on macOS 27.

An additional local probe rebuilt the pinned NLopt 2.5.0 source with its
`nlopt_optimize` function deliberately changed to return `NLOPT_FORCED_STOP`.
Both bindings were relinked with that archive under the same sandbox. For this
probe only, the NLopt functions were exported so a small test could call them.
The original bindings completed a one-dimensional optimization with status 5;
both modified bindings returned -5 without running it. This deliberately broken
NLopt was not used in the wheel or in the integration tests.

The archive is unpublished and experimental. A different machine or SDK and a
complete wheel rebuild were not tested. This does not establish legal
sufficiency or complete the source and relinking arrangements.

For an integration check, the notice changes were combined locally with the
CTB estimate changes at `46fcba1`. The resulting Git tree
`ff1ccb1e9ecf707d04f0ec4802e2078796699e02` had no merge conflicts. On Linux,
45 unit tests for macOS notices, native artifact validation and Rust notices
passed, and the 0.7.0 OpenSpec change passed strict validation. This does not
test a rebuilt native artifact or the final release packages.

The source prototype omits Git metadata, while the current build script checks
out and verifies pinned Git revisions. A local experiment created a bundle from
the shallow Prusa checkout and cloned it without network access. The clone's
missing parent caused `git fsck` to fail until the pinned commit was explicitly
marked as the shallow boundary; after that, `git fsck --full --strict` passed.
The four Prusa patches on this branch applied and passed reverse checks. The
resulting tracked diff differs from the source tree used for the earlier local
wheel, so this does not establish that the original build inputs were recovered.
No corresponding Orca test or offline build was performed.

A follow-up restored both pinned Prusa and Orca revisions from bundles created
on the same Mac. After explicitly marking each shallow boundary, both clones
passed `git fsck --full --strict`. Applying the combined checkout's six Prusa
patches and six Orca patches produced the same SHA-256 of `git diff --binary
HEAD` as the respective source checkout used for the local wheel. Both source
checkouts reported no untracked, non-ignored files. This compares tracked
changes; it does not check ignored files or establish that all build inputs
are available offline. No compilation was performed with the restored trees.
