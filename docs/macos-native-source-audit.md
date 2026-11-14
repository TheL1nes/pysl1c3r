# macOS native source audit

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
