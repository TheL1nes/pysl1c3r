NLopt 2.5.0 is selected by the pinned PrusaSlicer macOS dependency recipe.
Its source archive is
`https://github.com/stevengj/nlopt/archive/v2.5.0.tar.gz`, SHA-256
`c6dd7a5701fff8ad5ebb45a3dc8e757e61d52658de3918e38bab233e7fd3b4ae`.
The COPYING, COPYRIGHT and README files here are unchanged upstream files.
`LICENSE_LGPL_21.txt` is the LGPL 2.1 text copied from OCCT 7.6.1's sources;
NLopt identifies LGPL 2.1 or later for its compiled library.

Earlier macOS builds linked NLopt statically. The current build recipe requests
a shared library. Source and relinking arrangements, the Luksan notice's
exclusions, and custom dependency versions still require review before release.
