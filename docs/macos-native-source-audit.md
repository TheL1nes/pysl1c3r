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
