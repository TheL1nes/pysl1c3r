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
