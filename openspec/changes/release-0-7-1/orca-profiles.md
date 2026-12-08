# Orca CORE One profiles: issue #10

The published 0.7.0 wheel uses a 40° support threshold for the CORE One 0.4
mm / 0.20 mm SPEED profile. The profile in pinned Orca revision
`40c05129f566f3aef354ef4f9a6b3761fc678365` specifies 35°. With supports
enabled for `75mm_frances (1).stl` (SHA-256
`b6a6553b317714bc9271d7194ae35b3a4dbd29ce387ccc8f8a9c20b94b577e14`),
the published profile estimated 2.6771 g of supports on Linux, while an
explicit 35° override estimated 2.6626 g. On macOS, the corresponding values
were 2.6771 g and 2.6626 g. The 35° estimate and movement commands also matched
the profiles resolved by the pinned Orca backend on each platform.

Changing this threshold does not make the entire profile match Orca 2.5.3.
Other effective settings and vendor presets differ, including filament and
machine settings; those are covered by the separate open task 3.5. The
regression checks the effective threshold and support estimate for this model,
not every profile or printing configuration.
