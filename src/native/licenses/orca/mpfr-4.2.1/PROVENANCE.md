These upstream files are from MPFR 4.2.1, selected by the pinned PrusaSlicer
macOS dependency recipe. Source archive: `https://www.mpfr.org/mpfr-4.2.1/mpfr-4.2.1.tar.bz2`
SHA-256 `b9df93635b20e4089c29623b19420c4ac848a1b29df1cfd59f26cab0d2666aa0`.
Earlier macOS builds linked this library statically. The current build recipe
requests shared MPFR; custom prefixes may use other versions.
Source and relinking arrangements and other dependencies remain under review.
