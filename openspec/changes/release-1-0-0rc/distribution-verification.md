# Published 0.7.1 wheel verification

The published wheels were fetched from the Nexus PyPI group and installed with
their Python dependencies into clean Python 3.12 virtual environments. On the
Mac, the wheel fetched from Nexus on Linux was transferred to the host and its
SHA-256 was checked before installation; direct access from the Mac returned
an authentication error. Python dependencies were installed from PyPI.

| Platform | Python | Wheel SHA-256 |
| --- | --- | --- |
| Linux x86_64, Ubuntu glibc 2.43 | 3.12.14 | `5d34e847be6145ecbb3df1a7f0568bc29876e202f168c9df4dfa1c1ef8b86a98` |
| macOS 27.2.1 arm64 | 3.12.16 | `4a917a5f03c12b7a180b4ac5bc2fbde93be651923c1248ba105877c8ec9d1f26` |

On both systems all four engines estimated CaliCat STL (SHA-256
`48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`)
and returned positive material and time. Prusa and Orca produced G-code with
movement commands; Prusa SLA produced an SL1 archive containing PNG layers;
Dragonfruit produced a CTB whose first layer was read back as PNG. SLA tests
used 0.25 mm layers, 128 × 128 pixels and disabled supports. These are smoke
tests of the published 0.7.1 wheels, not validation of physical print quality
or evidence for other platforms. Full CI ran against the release build on
Debian 13 x86_64 and macOS 27.2.1 arm64 in pipeline 4909. The Linux native build uses Ubuntu 24.04.

The 0.7.1 source distribution was also downloaded from Nexus; its SHA-256 was
`aba1337ef20a5541c9d5fc425fa64d130bdc8139eba598522cb8fca125f93a3d`.
This check does not establish that it builds independently. The 1.0.0rc
artifacts must be verified separately after publication.

In a separate Ubuntu 24.04 x86_64 container with glibc 2.39 and Python 3.12.14,
the published Linux wheel was installed into a clean virtual environment with
its dependencies and passed the same estimates and exports. The documented
`pip install` command was subsequently run in another clean environment using
Nexus PyPI Group and `.netrc`; all four estimates and the G-code, SL1 and CTB
export checks passed in that environment. On macOS 27.2.1, the Mac's existing
`.netrc` received HTTP 401 after supplying a trusted CA bundle. A clean
environment using working Nexus credentials then rejected the server
certificate through pip's system certificate validation. With `PIP_CERT`
set to that CA bundle and `--use-deprecated=legacy-certs`, installation from
Nexus and the same estimates and exports passed with TLS verification enabled.
The Nexus certificate observed on 10 December 2026 has no extended key usage;
[Apple's requirements](https://support.apple.com/en-us/103769) require
`serverAuth`. A controlled test on the Mac with the same CA and otherwise
identical local server certificates rejected the certificate without EKU with
the same error and accepted the certificate with `serverAuth`. This supports
the diagnosis; retest Nexus without the legacy option after correcting its
certificate.
On 10 December 2026 the Nexus index listed only the Linux
x86_64 and macOS 27 arm64 wheels for 0.7.1. The Linux wheel tag does not
declare a minimum glibc version.

## Published 1.0.0rc1 verification

Pipeline [5006](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/5006)
passed its required checks. The release job initially failed during TLS upload;
its retry [27182](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/27182)
published both wheels and the source distribution. All three were fetched from
the package registry and their SHA-256 values matched the index:

| Artifact | SHA-256 |
| --- | --- |
| Linux x86_64 wheel | `9db651a1c8396132f653a37f850b2df79e148af3cd9c51bd300d00c13b2aec70` |
| macOS 27 arm64 wheel | `c1f8a61ee8d477e44b84afd89187ba7cd599f50c9676ba36be9386f78ac0cc16` |
| Source distribution | `287e53a87a36262b8d91543da59e4e490e8961cc22b55fb3fcee1d580a964341` |

Each of the 474 files under `src/native/licenses` matches the corresponding
file in both published wheels byte for byte. This confirms inclusion of the
repository notices, not that every licensing obligation has been resolved;
the remaining questions are recorded in [the native audit](native-license-audit.md).

The published wheels were installed in clean environments with dependencies
from PyPI. The macOS wheel was fetched from the registry on Linux and
transferred to the Mac, where its hash was verified again. The Linux wheel
was fetched separately for each container. The following environments passed:

| Environment | Python | Execution |
| --- | --- | --- |
| Ubuntu 24.04.5 x86_64, glibc 2.39 | 3.12.14 | Container on Linux |
| Ubuntu 26.04 x86_64, glibc 2.43 | 3.12.16 | Container on Linux |
| Debian 13 x86_64, glibc 2.41 | 3.12.16 | Container on Linux |
| macOS 27.2.1 arm64 | 3.12.16 | Native host |

On each environment, all four engines estimated and sliced CaliCat STL
(`48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`).
FDM outputs contained G-code moves, Prusa SLA's SL1 contained PNG layers, and
Dragonfruit's CTB first-layer preview was a PNG. The smoke configuration used
0.25 mm layers, 128 × 128 SLA pixels, and disabled SLA supports. These checks
do not establish physical print quality or independently rebuild the source
distribution. The Linux wheel does not encode its glibc minimum in its tag;
importing it on Debian 12 with glibc 2.36 failed as expected.

On 11 December 2026 the Nexus certificate was renewed with the server
authentication usage. On macOS 27.2.1, an authenticated HTTPS request using
the internal CA downloaded the published macOS 1.0.0rc1 wheel directly from
Nexus and matched its SHA-256 above. A clean Python 3.12 environment then
installed the wheel directly from Nexus with pip and the internal CA; its
Python dependencies came from PyPI. All four engines returned positive material
and print time for the CaliCat model. The export tests above used the
transferred wheel. Clients must still trust the internal CA and authenticate
to the private index.

The published Linux wheel, macOS wheel and source distribution match the
release pipeline's test and source-distribution job artifacts byte for byte,
respectively, by SHA-256. All 126 Linux and 74 macOS native libraries under
`pysl1c3r/engines` in those published wheels also match the audited pipeline
4983 wheels byte for byte. This connects the earlier dependency audit to the
published binaries; it does not resolve its remaining licensing questions.

## Published 1.0.0rc2 verification

The tag pipeline [5067](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/5067)
passed and published to Nexus. The Linux tests passed 517 cases with six
skips, and the macOS tests passed 516 cases with seven skips; both reported
100% Python coverage. All three artifacts fetched from Nexus matched the
corresponding pipeline artifacts by SHA-256:

| Artifact | SHA-256 |
| --- | --- |
| Linux x86_64 wheel | `b916abf520b4065d0d29292716dd284580cea57c8b6a35d4bfb03f2caedad99f` |
| macOS 27 arm64 wheel | `959f04a85eded99388cd0271a385c43c0eb65eb16c6fc1492e324fb87fcd30df` |
| Source distribution | `e7a7a6361edb8f30936f4745d0af20d605c0206c9e95bf50b4e4dba2e841199e` |

On macOS 27.2.1 arm64, the published wheel was installed in a new Python
3.12.16 environment with its dependencies. On Ubuntu 24.04 x86_64, Python
3.12.14 loaded the complete published wheel extracted in a container with
existing Python dependencies. Both passed the four-engine CaliCat estimate and
export checks described above. The Orca four-colour absolute-extrusion case
from [issue 18](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/18)
reported 14.23384 g on Linux and 14.23358 g on macOS, instead of about
1121 g on the affected Linux 0.7.1 wheel.

For [issue 17](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/17),
24 estimates of the same four-colour project on macOS all returned
1956.5924844291208 seconds. This finite sample supports the regression fix but
does not prove general determinism or resolve cross-platform differences.

These checks do not independently rebuild the source distribution or resolve
the remaining native licensing questions in the audit.

## Source build verification for issue 16

The published 1.0.0rc2 source distribution identified above was extracted on
macOS 27.2.1 arm64. With prepared third-party development dependencies and no
prebuilt slicer bindings, CMake built all three backends from the bundled
sources. The resulting wheel was repaired with `delocate` and installed into a
new Python 3.12 environment. Prusa FDM, Prusa SLA, Orca and Dragonfruit all
estimated CaliCat; Prusa FDM and Orca also exported G-code and 3MF projects.
The repaired wheel SHA-256 was
`e2c5539b88403915f09577fc992cb3120d41b608e233e50bcbe5e51c296763c1`.
This verifies one macOS host with prepared dependencies, not an offline build.

On Ubuntu 24.04 x86_64, [job 27811](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/27811)
extracted the same published source distribution and ran its build script
without prebuilt slicer bindings. The script downloaded the pinned upstream
checkouts and built the native dependencies. Its wheel was installed in a new
Python 3.12 environment; all four engines estimated CaliCat, and Prusa FDM and
Orca exported G-code and 3MF. The wheel SHA-256 was
`0ba67c83228f4c70b7128f7a233cce566c41d6b0f33b7a34de87b1d355153650`.
The job log reached GitLab's output limit, so these checks were also executed
and recorded directly in the running container. The Linux check used the build
script's downloaded slicer sources; it did not test a direct or offline build
using only the slicer sources bundled in the source distribution.
