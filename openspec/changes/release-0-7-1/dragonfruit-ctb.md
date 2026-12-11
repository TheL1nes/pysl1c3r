# Dragonfruit CTB comparison

The published 0.7.0 Linux and macOS wheels were tested with the same closed
3 × 3 × 0.4 mm box, 0.05 mm layers, 64 × 64 pixels and supports disabled.
With a 6 mm lift, they returned 214.7 seconds and 0.0036 ml. Independent CTB
readers reported 196 seconds, a 12 mm lift and 6 ml in the file. A separate
test confirmed that CTB exposure overrides changed the encoded layer
exposures without changing the returned estimate.

On Linux, the candidate was checked with the same geometry and effective CTB
settings of 20 and 4 seconds exposure, two bottom and two transition layers,
and waits of 0.5 and 0.2 seconds. It returned 144.8 seconds and 0.0036 ml.
Encrust 0.9.0 read 145 seconds, 3.6 mm³ and eight layers for each of v4, v5,
v3enc, v4enc and v5enc. For v2 and v3, which cannot encode a wait after
exposure, the same test with that wait set to zero returned 143.2 seconds;
Encrust read 143 seconds, 3.6 mm³ and eight layers. Header time is stored in
whole seconds.

The candidate was also compiled on macOS 27 arm64 with the project's PyO3
extension feature. The v4/v5 regression passed there. For the encrypted v5
fixture, the returned estimate was 144.8 seconds and Encrust read 145 seconds,
3.6 mm³ and eight layers from the file generated on macOS.

This compares one synthetic model and reader. It does not validate print
quality, physical printer compatibility, or all motion configurations. The
candidate was subsequently included in the release as described below.

## Published 0.7.1 wheels

The published Linux x86_64 and macOS 27 arm64 wheels were installed in clean
Python 3.12 environments. Their SHA-256 values were respectively
`5d34e847be6145ecbb3df1a7f0568bc29876e202f168c9df4dfa1c1ef8b86a98` and
`4a917a5f03c12b7a180b4ac5bc2fbde93be651923c1248ba105877c8ec9d1f26`.
Both sliced the same eight-layer box with the v5 encrypted CTB settings above
and returned 144.7999999 seconds and 0.00360000005 ml. Encrust 0.9.0 on Linux
decoded all eight layers of each file and read 145 seconds and 3.6 mm³ from
each header. The macOS output was copied to Linux for this independent check.
The rounding and units explain the displayed differences; the values are
stored metadata rather than a physical measurement of a print.

The CTB files' SHA-256 values were
`1488ede5ec459f6aa8a7895c30e3ae1fcd5021312ecbf442eedb9e6fee56233b`
and `e2f003de4fcc5c079debd21f0cb2f0b870e7c76846fbc43dca03e72cb75fe8ea`,
respectively. This verifies one configuration and format version; it does not
establish printer compatibility or correctness of every CTB setting.
