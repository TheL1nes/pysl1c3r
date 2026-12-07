# Release regression results

Pipeline [4803](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/4803) tested commit `782ee005` with Python 3.12 using the packaged native bindings:

| Platform | Job | Result |
| --- | --- | --- |
| Linux x86_64 | [test](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/25491) | 437 passed; 100% Python coverage |
| macOS arm64 | [test-macos-arm64](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/25490) | 437 passed; 100% Python coverage |

The integration suite exercises Prusa FDM, Prusa SLA, Orca FDM and Dragonfruit SLA. It covers estimation, slicing, export, recovery after errors and model formats, including a STEP fixture. The Sappho model regression checks Dragonfruit support volume against its exported mesh and verifies slicing and preview. Project regressions include the Prusa `prusa-fdm-roundtrip.3mf` and Bambu `kuwait-multiplate.3mf` fixtures, plus constructed projects for plate selection, material assignments, painting, creation and normalization.

These are automated software regressions, not physical print measurements or proof that arbitrary models are printable. The Bambu fixture requires explicit settings overrides for Orca estimation; slicing it without them is expected to fail. As documented in the README, geometry self-intersections and some 3MF profile conditions are not checked, and normalization reports unsupported or omitted data. Windows is outside the release scope. Python coverage does not measure native C++ or Rust coverage.

Both jobs report a Pyright `reportMissingModuleSource` warning for the packaged native bindings; neither reports type errors. An earlier Linux test job and an earlier macOS test job were canceled after stalling and retried; the linked jobs are the successful attempts.
