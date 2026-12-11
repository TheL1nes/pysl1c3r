# Prusa SLA comparison: issues #6 and #9

The confirmed thread-dependent default-support routing and branching-sampler
variability were fixed with regressions. The cross-platform support and
hollowing differences described below remain unexplained; the measurements do
not establish a general tolerance or physical print accuracy.

## Published 0.7.1 wheel control

The published Linux x86_64 and macOS 27 arm64 wheels (SHA-256
`5d34e847be6145ecbb3df1a7f0568bc29876e202f168c9df4dfa1c1ef8b86a98` and
`4a917a5f03c12b7a180b4ac5bc2fbde93be651923c1248ba105877c8ec9d1f26`)
were tested on `cap.stl` with one thread, the default support tree, pad and
hollowing, and a 256 × 256 display. An independent estimate matched the slice
result on each platform:
Linux returned 69.531553900 ml, macOS 69.540925735 ml, and both returned
8966.450004310 s. Linux's export and the official Flathub PrusaSlicer 2.9.7
export described below contained 1,157 byte-identical corresponding PNGs;
macOS's export and a new export from the official macOS 2.9.7 executable did
too. Each pair's `config.ini` differed only in creation timestamp, job
directory and version suffix. The macOS official archive SHA-256 was
`3230defed0c7ef47409832bf2f2138922754d0100cf2fda45326f17d81f1b1d3`.

Across the two published-wheel exports, `prusaslicer.ini` matched byte for
byte, but 890 of 1,157 decoded layers differed in 46,693 pixels. The maximum
grayscale difference was 255; 19,125 pixels crossed zero and 2,238 crossed
128. These measurements do not establish physical print effects.

With 0.2 mm layers including the initial layer, and supports, pad and hollowing
disabled, all 259 PNGs matched across platforms. Enabling only hollowing
changed 40 of 259 decoded layers, affecting 1,442 pixels; 439 crossed zero and
530 crossed 128.
`prusaslicer.ini` matched in both controls. Hollow model volumes were
60.923272895 ml on Linux and 60.976615399 ml on macOS. The official macOS
Prusa export of this hollow-only case matched the wheel's 259 PNGs and
settings. Its SHA-256 was
`64adbefd9a326b67f7ce5bd3a346f55abd9f63addf5754dadd12bbfe960856cd`.
This isolates an effect of hollowing for this case, not its underlying cause.
The Linux wheel links OpenVDB 10.0; the macOS binding contains OpenVDB 8.2
type symbols. The effect of that version difference has not been established.

After the Prusa thread-limit fix, a Linux package assembled with the native
archive from CI job 25926 again produced all 1,157 `cap.stl` layer PNGs
identical to the one-thread official PrusaSlicer export described below. It
reported 69.5315538996646 ml and 8966.450004310096 s. This check compares one
model and configuration. [Pipeline 4897](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/4897)
passed the installed-wheel suite on Linux and macOS with the regression tests.

The following observations use the published 0.7.0 wheels: Linux x86_64 SHA-256
`92a8f37e5110fa217d4cc2e95d89b0b440fc4b71aa766fa84ac865230dd41393` and
macOS 27 arm64 SHA-256
`e2a5fd4c662ffb68351214559429b0d9061e5f5b7b88c1f1b09a0c2becb494e9`.

## Default supports

For `cap.stl` (SHA-256
`ac846489d96529e820d5f4e1618b8f191e68406bf763dcfad122f4a8269a33ae`),
with supports and pad enabled, a 256 × 256 display and two threads, the macOS
wheel estimated 69.5547598435 ml and 8966.4500043101 s. The signed official
PrusaSlicer 2.9.7 export reported 69.554760 ml and 8966.450004 s. Its
executable SHA-256 was
`3cd83fba86b4e4f1293412e907f4deede8bbe01600de0dde0a165bb57327495d`.
The exported configurations and all 1,157 decoded layer images matched.

Repeating the export with one thread produced 69.540926 ml in both the wheel
and the official slicer, with matching configuration and decoded layer images.
These are observations for this model and settings; they do not establish a
general tolerance or physical print quality.

The Linux wheel from CI job 25882 (SHA-256
`22be2575356f92450e4f2314c81a9f5decc3f21b25878804cbeb231e76ae7279`)
was compared with the Flathub PrusaSlicer 2.9.7 binary (SHA-256
`02151a62cb13b2515599e5387888a438a2303c38dd6c841c6eb3f909fbc4f158`),
using the same model, profile and one thread. Configuration and all 1,157 PNG
entries matched byte-for-byte; both archives report `69.531554` ml and
`8966.450004` s. The wheel's estimate retains `69.5315538996646` ml.
The macOS CI wheel from job 25881 also matched the official macOS export for
one thread, and produced identical PNGs and estimates with one and two threads.
Pipeline 4852 passed the full installed-wheel tests on both platforms.

A Linux candidate with the unmodified default support tree was also tested in
fresh processes using this model and settings. Two one-thread estimates each
returned `8.76469790284603` ml of support and pad, whereas two two-thread
estimates returned `8.78371233511822` and `8.783100282538042` ml. A regression
that runs the two thread counts in a fresh process failed against that backend.
The subsequent fix serializes the shared-pillar routing step.

A macOS 27 arm64 module locally relinked with that routing change returned
`8.77409704054694` ml for both one and two threads in separate processes.
Its SHA-256 was
`9d7c60f3641510b2b7628f7010bb1bcaf7fca080cdb34d1b3f4bbc1c63eab3c4`.
It is a diagnostic module, not a release artifact. Its result differs from the
Linux one-thread observation above; the cause remains unconfirmed. The new
thread-count regression passed with this module on macOS, with a pytest marker
warning because the isolated test directory did not include project config.
Its one-thread export also matched the official PrusaSlicer one-thread export:
configuration bytes, all 1,157 PNG entries, material and time were identical.

A diagnostic comparison of Linux and macOS with identical configuration and
one thread found differences in support geometry: `1.372842` versus
`1.311788` ml with hollowing and pad disabled. When supports were also disabled,
all 259 decoded layer images matched. With hollowing enabled and supports
still disabled, the model estimates were `60.923273` and `60.976615` ml.
The platforms use OpenVDB 10 and 8.2 respectively, but their contribution to
the hollowing difference has not been isolated. Support routing depends on
spatial index traversal order; forcing the Linux order in a macOS diagnostic
with substituted Linux intermediate geometry brought support volumes within
`3.2e-14` ml. This is not a release build or a general cross-platform fix.

## Branching supports

For `75mm_frances (1).stl` (SHA-256
`b6a6553b317714bc9271d7194ae35b3a4dbd29ce387ccc8f8a9c20b94b577e14`),
with branching supports and pad enabled, a 256 × 256 display and one thread,
three consecutive estimates returned the following support volumes in ml:

| Platform | First | Second | Third |
| --- | ---: | ---: | ---: |
| Linux x86_64 | 1.626963534 | 1.615827622 | 1.614785834 |
| macOS 27 arm64 | 1.608667220 | 1.606525517 | 1.628967637 |

Model volume and estimated time stayed constant on each platform. In a separate
diagnostic, resetting the process-wide C random generator to seed 123 before
each estimate reproduced the same volume; seed 456 produced a different volume
on both platforms. Consuming 10,000 random values between resetting the seed
and estimating also changed the result. Resetting global state was only a
diagnostic and is not a concurrency-safe production fix.

The pinned Prusa source calls libigl's `random_points_on_mesh` from branching
support sampling. The earlier !218 patch applies to this source but changes
sampled support points. Those observations alone did not establish a fix or
physical support quality.

A local macOS 27 arm64 rebuild with the candidate patch returned
`1.6305912945063785` ml for each of three consecutive estimates and a following
export of the same Frances model. The rebuilt Prusa module was tested with a
0.7.1 candidate package and local native dependencies. The integration
regression passed with this module.

An earlier Linux x86_64 module from !218, which includes this patch and other
changes, returned `1.630591314383745` ml for three estimates and a following
export of the same model. Its binding has an older interface, so it was tested
with its matching Python package, not the current 0.7.1 candidate. Neither
module is a release artifact. The patch changes sampled supports relative to
upstream and does not establish physical print quality or behavior for other
models.

The Prusa Linux native archive built by CI job 25803 (SHA-256
`b5bca9a3de23bf13b932e565dc78f611206aa199a56503aeb4ca39f014832b09`)
was also tested with the Python files from an earlier 0.7.1 candidate wheel.
For Frances, three estimates and an export each returned `1.630591314383745`
ml of supports and pad. For `CaliCat_Platform.stl` (SHA-256
`48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`),
the corresponding four values were `1.744011409771969` ml. Both used the same
branching settings and thread count as above. Repeating the CaliCat estimates
with C random seeds 123 and 456 produced the same values. A CaliCat estimate
also left the tested process-wide C random sequence unchanged. Three estimates
and an export with two threads returned the same support volume for each of
the two models. These checks used an assembled test environment, not the final
wheel.

The macOS wheel from CI job 25809 (SHA-256
`2df01ea6b4a47b2ff2403ab4947898f0639e2209d3c880cdb5e29a216e362e7c`)
was checked in its CI test environment with the same two models and
single-threaded settings. Three estimates and an export each returned
`1.6305912945063785` ml for Frances and `1.7440157195383006` ml for CaliCat.
That job failed because the original regression referenced a fixture excluded
from the test package; the regression now creates its own mesh.

For `CaliCat_Platform.stl`, the candidate produced identical PNG layers on
repeated Linux exports with one, two and four threads. A separate macOS run
also produced identical layers for those requested thread counts, although TBB
reported that no worker threads were available, so this does not verify actual
parallel execution on macOS. Comparing the decoded
pixels between Linux and macOS found differences in 22 of 200 layers: 273
pixels differed in total. The serialized print settings were identical; the
support volumes were `1.744011409771969` ml and `1.7440157195383006` ml,
respectively. The source of the cross-platform difference remains unconfirmed.
The first ten values of the seeded random generator matched on both platforms,
which alone does not establish that all subsequent calculations match.

The integration regression now compares actual exported layers as well as
support volume across repeated exports and thread counts. It passed on Linux
and macOS using the candidate native modules. A separate Linux reproduction
with the published 0.7.0 wheel produced different layer hashes and support
volumes across four equivalent exports of the regression mesh.

A follow-up isolated the difference using the same model, 256 × 256 display
and identical settings on both platforms. With supports and pad disabled, all
80 decoded layers matched. With branching supports and no pad, 10 of 180
layers differed by one grayscale level in 22 pixels total. With both supports
and pad enabled, 22 of 200 layers differed in 273 pixels, by at most six
levels. This points to support or pad geometry or its rasterization; it does not
establish the exact cause. Cross-platform equality remains unresolved.

Repeating the isolation with Prusa's default support tree, which is not changed
by this patch, also showed cross-platform differences: 12 pixels in nine
layers without a pad, and 130 pixels in 20 layers with a pad. The same million
outputs from the seeded sampler matched bit for bit on Linux and macOS. These
checks rule out the observed differences being limited to the branching-tree
sampling change, but do not identify their precise origin.

For those four cross-platform support comparisons, none of the differing
pixels crossed either the zero or 128 grayscale thresholds. This does not
make the grayscale layers identical or prove the underlying geometry matches.
On Linux, eight additional CaliCat exports with one, two, four and eight
requested threads all had the same layer-content hash and support volume.

In a fresh process initialized with eight requested threads, eight CaliCat
exports on each platform produced identical layer hashes within that platform
while varying requested thread counts from eight to one and back. On macOS, a
separate locally relinked module without the persistent Prusa thread limit also
produced identical hashes when initialized with one thread and then raised to
eight. These observations cover this model and these runs only.
