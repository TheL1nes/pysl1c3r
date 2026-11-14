# macOS native build validation

Issue: [GitLab #5](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/work_items/5).

The 0.7.0 candidate has been tested on macOS 27 arm64 with Python 3.12,
without Rosetta. Intel and earlier macOS versions have not passed this
candidate's validation. Physical print calibration is outside the wrapper's
acceptance criteria; geometry and support regressions remain required.

## Verified results

The four backend archives were built separately in CI. A combined wheel
assembled from them passed 582 installed-wheel tests, with two Linux-only
ICU tests skipped, 100% Python coverage and zero Pyright errors or warnings.
Dragonfruit's Rust library tests passed all 22 cases. See
[the integration report](integrated-native-test-0.7.0.md) for source keys,
wheel hashes, CI jobs and remaining limitations.

A separate runtime smoke check passed estimation and export for all four
engines, STEP import in Prusa/Orca, geometry validation and UVTools metadata
and diagnostics. A macOS sandbox denied network access and reads from
Homebrew, Command Line Tools, original SDK build directories and the native
staging directory. Independent file-read probes confirmed the denials.
The Python interpreter, installed wheel and macOS system frameworks remained
available. This tests dependency isolation on the same Mac, not a fresh OS
installation or another macOS major version.

## CI reproduction

The `macos` runner checks Darwin and arm64. Source compilation requires
Homebrew and Xcode Command Line Tools. Native build jobs share a resource
group and default to one compiler job.

- `native-build-macos-arm64: [prusa]` builds Prusa FDM and SLA.
- `native-build-macos-arm64: [orca]` builds Orca FDM.
- `native-build-macos-arm64: [dragonfruit]` builds Dragonfruit and runs Rust tests.
- `native-build-uvtools-macos-arm64` builds the UVTools bridge and runtime bundle.
- `test-macos-arm64` downloads all four matching archives, builds the wheel
  with current Python sources and runs installed-wheel tests and Pyright.

Run a backend's manual build job when its source key is absent, then retry
the test job. Python-only changes reuse existing archives. The keys include
Python/platform ABI and the macOS major version; do not substitute a wheel
or native archive built for another target. Inspect them in the checkout:

```bash
uv run --no-project --python 3.12 python scripts/native_artifacts.py key all
```

The build scripts pin upstream revisions and dependency recipes. Custom
Prusa and Orca dependency prefixes are supported for cache reuse; record
the selected paths and versions with the result. System toolchains and
Homebrew packages can change, so these procedures do not promise
byte-identical binaries across different build environments.

Branch test failures may be non-blocking. Tag pipelines require macOS tests
to pass; the release-rehearsal change also makes its macOS check blocking.
Publication of 0.7.0 remains subject to the separate source/license and
release-package audit.

## Local installed-wheel diagnosis

Use the complete assembled wheel, rather than a backend-only build
intermediate. From its corresponding source checkout:

```bash
bash scripts/run_local_tests.sh /path/to/pysl1c3r-0.7.0-cp312-cp312-macosx_27_0_arm64.whl -n0
```

The script installs the wheel in an isolated environment, copies the test
suite outside the package sources and checks 100% Python coverage. Preserve
the source commit or staged tree, wheel SHA-256, macOS/CPU/Python versions,
test counts, skips and Pyright result. Build tools are not runtime requirements.
A clean venv on a Mac with Homebrew alone does not prove dependency isolation;
inspect Mach-O dependencies or run an explicit sandbox check as above.
