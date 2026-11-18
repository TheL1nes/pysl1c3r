# NLopt 2.5.0 macOS build inspection

This inspection concerns earlier local static builds. Current candidate
artifacts use a separate NLopt dynamic library; the dependency audit remains
open.

The tested Prusa and Orca macOS bindings link the static NLopt 2.5.0 archive
from the pinned Prusa dependency recipe. The inspected `libnlopt.a` SHA-256
was `264a9fc6af21e7dda07dccef5987613abf06cd070160a12fa1c93f17ccf93a55`.

NLopt's Luksan `COPYRIGHT` excludes PBUN, PNEW, PVAR and PSEN from the stated
LGPL grant. Its `README` says PBUN, PNEW and PVAR were not converted; it does
not make the same statement about PSEN. A case-insensitive search for those
four names found no matches in the 11 C, header and Fortran files in the
Luksan source directory. `nm` also found no matching symbol names in the
static archive. The archive contains `plis`, `plip`, `pnet`, `mssubs` and
`pssubs` objects from that directory.

Name and symbol searches do not rule out code copied or renamed from another
routine. The provenance and distribution terms of the compiled code still
require review, as do source and relinking arrangements for this static
library. This inspection covers the identified macOS archive, not every
possible dependency prefix or platform build.
