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
candidate still needs package and CI verification before release.
