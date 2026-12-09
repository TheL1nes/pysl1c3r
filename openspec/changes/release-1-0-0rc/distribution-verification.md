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
