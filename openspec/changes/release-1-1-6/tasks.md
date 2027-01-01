# Tasks

## 1. Printer profiles

- [x] 1.1 Resolve omitted Orca profiles from the selected printer; test defaults, explicit profiles, edited materials and 3MF projects.

## 2. Diagnostics

- [ ] 2.1 Aggregate duplicate warnings and preserve source and plate; test duplicate and distinct warnings.
- [ ] 2.2 Include effective print parameters in compact output; test a real slice and output size.
- [ ] 2.3 Rename misleading G-code analysis JSON fields and preserve Python aliases; test both contracts.

## 3. Print inspection

- [ ] 3.1 Generate inspection previews and verify layer selection, limits and failure cases.
- [ ] 3.2 Detect unsupported islands using geometric evidence; test supported and unsupported adjacent-layer cases.
- [ ] 3.3 Calculate bed contact area from reliable geometry; test known contact areas and unsupported input.
- [ ] 3.4 Assess support removal accessibility; test open and enclosed supports and insufficient evidence.
- [ ] 3.5 Detect long bridges using a documented threshold; test bridge geometry and threshold boundaries.
- [ ] 3.6 Implement the remaining strict validation checks where evidence permits; test checked, failed and unsupported states.

## 4. Release

- [ ] 4.1 Run lint, type checks, tests and platform release pipelines; verify the 1.1.6 artifacts and publish.
