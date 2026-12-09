# Bambu AliZ filament profiles

The published 0.7.0 macOS arm64 wheel accepts the five AliZ profiles, but
each estimate raises a `KeyError` for its missing base before reaching the
backend. The regression reproduces all five failures on that wheel.

The five base files are copied from `OrcaFilamentLibrary` in pinned Orca
revision `40c05129f566f3aef354ef4f9a6b3761fc678365` and registered in the
existing Bambu profile manifest. Their remaining parent profiles already
exist in the bundled manifest. The integration regression estimates a model
with each of the five public filament names.
The regression passed on Linux with a local diagnostic wheel and on
macOS with the published 0.7.0 libraries after overlaying the corrected data.

This restores profile resolution; it does not establish full parity between
the older bundled Bambu profiles and the pinned upstream profiles. That
comparison remains part of task 3.5.
