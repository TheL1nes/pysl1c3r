# Changelog

## 1.1.7 — 2027-01-02

- fix: correct compact settings and paginate inspection previews (!504)
- docs: refresh changelog for 1.1.6 (!503)

## 1.1.6 — 2027-01-02

- chore: prepare 1.1.6 release (!502)
- fix: improve release diagnostics across slicers (!501)
- feat: preview G-code inspection layers (!500)
- feat: include print settings in compact results (!499)
- fix: aggregate duplicate Orca warnings (!498)
- fix: clarify G-code analysis names and units (!497)
- fix: select Orca printer default profiles (!496)
- ci: respect the 1 GiB GitLab helper limit for GitHub releases (!487)

## 1.1.5 — 2026-12-31

- Release 1.1.5 with strict print settings, diagnostics and G-code previews with support legends (!495)

## 1.1.4 — 2026-12-31

- fix: release 1.1.4 with OrcaSlicer G-code 3MF export and typed profiles (!486)
- ci: bound Renovate build logs while preserving native failures (!473)
- ci: publish GitHub releases from GitLab (!485)

## 1.1.3 — 2026-12-28

- fix: keep slicer progress on one line (!484)

## 1.1.2 — 2026-12-27

- Release pysl1c3r 1.1.2 (!483)
- Update PrusaSlicer to 2.9.8 and OrcaSlicer to 2.5.4 for 1.1.2 (!481)
- Generate CHANGELOG.md after stable releases (!482)
- Linux ARM64 wheels for 1.1.2 (!480)

## 1.1.1 — 2026-12-26

- Release pysl1c3r 1.1.1 (!478)
- Support upstream printer presets and fix large 3MF previews (!475)
- ci: wait for Windows builds before Wine tests and record preview verification (!471)

## 1.1.0 — 2026-12-24

- 1.1.0 unified slicer CLI (!468)

## 1.0.3 — 2026-12-21

- Improve interactive slicer help for 1.0.3 (!470)

## 1.0.2 — 2026-12-20

- ci: batch dependency updates and publish patches (!467)
- chore(deps): update rust crate aes-gcm to 0.11 (!464)
- chore(deps): update dependency pydantic-extra-types to v2.11.1 (!458)
- chore(deps): update rust crate aes to 0.9 (!463)
- chore(deps): update dependency semver to v3.2.1 (!459)
- release: reconcile published 1.0.1 (!466)

## 1.0.1 — 2026-12-19

- release: reconcile published 1.0.1

## 1.0.0 — 2026-12-16

- Record published rc3 Windows verification (!462)
- Wait for all Windows backend artifacts before Wine tests (!461)
- Release 1.0.0rc3 with Windows Wine verification (!460)
- Document Windows Wine validation (!457)
- Windows wheel validation (!456)
- Cache Windows native artifacts per backend (!455)
- Verify mixed Windows backends under Wine (!454)
- Build Orca Windows binding and verify under Wine (!453)
- fix(deps): update coupled Pydantic packages (!452)
- chore(deps): update rust crate serde_json to v1.0.157 (!443)
- fix(deps): update annotated-types lock and export (!451)
- fix(deps): update coupled Rust time packages (!448)
- Build Prusa bindings for Wine (!447)
- chore(deps): update dependency typing-inspection to v0.4.5 (!441)
- chore(deps): update rust crate serde to v1.0.230 (!442)
- Build Dragonfruit binding for Windows (!440)
- Prepare Windows native dependencies (!439)
- Prepare Windows toolchain under Wine (!438)
- Document source distribution build verification (!437)
- Fix typing checks for installed wheels (!436)
- Document published 1.0.0rc2 verification (!435)
- Release 1.0.0rc2 (!434)
- Restore Orca extrusion mode after filament changes (!433)
- Initialize Orca retraction cache (!432)
- Document published Dragonfruit regression verification (!431)
- Document published Orca sequence verification (!430)
- Document continuous operation on published 0.7.1 (!428)
- Test Orca project overrides without exact timing (!429)
- Verify published Prusa FDM and SLA results (!427)
- Document Orca control with matching output configuration (!426)
- Document published Orca multi-plate comparison (!425)
- Document CTB verification on published 0.7.1 wheels (!424)
- Document source-build verification for issue 16 (!423)
- Record release artifact provenance (!422)
- Record macOS Nexus TLS verification (!421)
- Record published 1.0.0rc1 verification (!420)
- Release 1.0.0rc1 (!419)
- Document native distribution audit results (!418)
- Verify native sources and fix repeated macOS installs (!417)
- Prepare 1.0.0rc1 release metadata (!416)
- docs: document verified installation platforms (!415)
- Package native sources for distribution (!414)
- Define API compatibility policy for 1.0 (!413)
- Make native dependencies replaceable (!412)
- Verify published wheels on Linux and macOS (!411)
- Document public errors and backend limits (!410)
- Document current Python API for 1.0 RC (!409)
