# Release package verification

The following are prerelease artifacts, not published release files:

| Artifact | Source | SHA-256 |
| --- | --- | --- |
| `pysl1c3r-0.7.0-cp312-cp312-linux_x86_64.whl` | [Pipeline 4804 Linux job](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/25500) | `566ea5d540aeab759c860f47760e622e591372911df854787b6336f7932d83e3` |
| `pysl1c3r-0.7.0-cp312-cp312-macosx_27_0_arm64.whl` | [Pipeline 4804 macOS job](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/25499) | `2059b06aff8a0f77049ed877c2663216945df19053b4aa18d9e6d15f82cfc7a7` |

Both wheels pass ZIP integrity checks, include all three backend bindings and contain the project license, Prusa and Orca license files, Dragonfruit plugin licenses and dependency notices. Their metadata specifies `pysl1c3r` 0.7.0, Python 3.12 and AGPL-3.0-or-later. Pipeline 4804 installed and tested the wheels on their respective platforms. The Linux source archive built for the package migration includes native source files and the project license, and contains no old `slicer_engine` package directory. The migration and removal of the old import are documented in the README.

[Pipeline 4805](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/4805) rebuilt the native libraries and tested the resulting wheels on Linux x86-64 and macOS 27 arm64. Each platform passed 438 tests with 100% measured Python coverage.

## Release blockers and limits

- The macOS wheel targets macOS 27 arm64; it is not an artifact for macOS 26. The native artifact key now distinguishes `MACOSX_DEPLOYMENT_TARGET`; build and test an artifact for any additional intended target before claiming its support.
- The license files were checked for presence, not independently audited for every transitive native dependency.
- `twine check` passed for both pipeline 4804 wheels and the local prerelease source archive. Run it again on the final release artifacts; the CI release job performs this check.
- Intel macOS and Windows are not covered by the release tests. The Linux wheel requires glibc 2.39 or newer.
