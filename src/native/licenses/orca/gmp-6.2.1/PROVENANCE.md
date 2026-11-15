These upstream files are from GMP 6.2.1, selected by the pinned PrusaSlicer
macOS dependency recipe. Source archive: `https://gmplib.org/download/gmp/gmp-6.2.1.tar.bz2`
SHA-256 `eae9326beb4158c386e39a356818031bd28f3124cf915f8c5b1dc4c7a36b4d7c`.
Earlier macOS builds linked this library statically. The current build recipe
requests shared GMP libraries; custom prefixes may use other versions.
Source and relinking arrangements and other dependencies remain under review.
