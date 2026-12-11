# Published 0.7.1 Prusa FDM comparison

The published Linux x86_64 and macOS 27 arm64 wheels estimated and sliced a
20 mm cube (STL SHA-256
`bd896cc3419f2a7a7547f63686cbaf7e66128e2d7ce69d5a4e8de084aee60efa`).
Both used one thread and the bundled Bambu Lab P1P, P1P Standard 0.20 mm and
Bambu PLA profiles, with start and end G-code explicitly empty. Each estimate
matched its slice result: 3.874593499 g, 3.124672176 ml and 446.591003418 s.

Official macOS PrusaSlicer 2.9.7 (executable SHA-256
`3cd83fba86b4e4f1293412e907f4deede8bbe01600de0dde0a165bb57327495d`)
loaded the Linux wheel's emitted configuration and sliced the same cube with
one thread, arrangement disabled and the model centered at the configured
bed bounding-box center (129, 128 mm). Its G-code matched the Linux wheel's
file byte for byte, SHA-256
`dee8340c064c9ebf0e6e78f65d8265113f740a597144924bcfc5df58873477cf`.
The macOS wheel's configuration block and all 6,032 commands excluding
comments and M73 progress matched that official export; its only line-level
difference was the creation timestamp. These observations cover one model and
configuration, not general equivalence or physical print quality.

A separate run with the bundled start and end G-code retained also had matching
commands after excluding comments and M73, and matching rounded footer values.
The official processor logged invalid toolchanges `T1000` and `T255` from
custom G-code; this comparison does not establish whether its time estimate
accounts for their printer-specific effects.
