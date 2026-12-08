# UVTools issues in 0.7.0

Issues #7 and #13 describe process termination in the removed UVTools/.NET
integration. The published 0.7.0 wheels examined on 2026-12-08 do not contain
the `pysl1c3r.engines.uvtools` module or a UVTools, CoreCLR, hostfxr, or
hostpolicy path. Their Python dependency metadata does not list UVTools or a
.NET runtime:

| Wheel | SHA-256 |
| --- | --- |
| `pysl1c3r-0.7.0-cp312-cp312-linux_x86_64.whl` | `92a8f37e5110fa217d4cc2e95d89b0b440fc4b71aa766fa84ac865230dd41393` |
| `pysl1c3r-0.7.0-cp312-cp312-macosx_27_0_arm64.whl` | `e2a5fd4c662ffb68351214559429b0d9061e5f5b7b88c1f1b09a0c2becb494e9` |

The wheel inventories and `Requires-Dist` entries were inspected directly.
`importlib.util.find_spec("pysl1c3r.engines.uvtools")` also returned `None` in
Python 3.12 environments on Linux x86_64 and macOS 27.2 arm64. These
environments used wheels rebuilt from the 0.7.0 source distribution with the
published native binaries; the wheel inventory is the direct evidence for the
published artifacts.

The reported UVTools calls therefore cannot be made in these wheels. This
does not establish that all native libraries are free of OpenSSL conflicts or
that 0.7.0 can read encrypted CTB archives. No UVTools replacement is implied.
