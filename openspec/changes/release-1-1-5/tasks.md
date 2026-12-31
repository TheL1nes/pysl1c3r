# Tasks

## 1. Input correctness

- [x] 1.1 Reject unknown fields across user input models, including nested groups, assignment and defaults. Test Python, CLI and settings files with the misplaced tree support request.
- [x] 1.2 Reconcile adaptive_layer_height, smooth_coefficient, internal_bridge_support_thickness, overhang_totally_speed and fuzzy_skin_point_dist against pinned Orca options. Test every exposed option against native acceptance in CI.
- [x] 1.3 Reject invalid scales, align angle types and orient/arrange descriptions, and identify unsupported assemble, convert_unit, repetitions, clone_objects, skip_objects and allow_multicolor_oneplate by name.

## 2. Diagnostics and validation

- [x] 2.1 Isolate native logs from stdout. Test installed --json subprocesses for successful and failed operations, including Bambu T1000, T1100 and T255.
- [x] 2.2 Return structured native and slice_info.config warnings, preserving 1000C001, severity, source and plate. Verify default and explicit print_settings_id.
- [x] 2.3 Add --strict and repeatable --require-check with explicit coverage and nonzero incomplete validation results.
- [x] 2.4 Add stable error codes for settings, profiles, bed, geometry, bounds, output, engine, preview, validation and configuration mismatch. Remove empty exception placeholders.
- [x] 2.5 Add compact output targeting under 2 KiB for standard single-plate fixtures, full settings export and progress events. Keep warnings intact.
- [x] 2.6 Check temporary storage and target conflicts early. Test --overwrite, write failures, races and filesystems without hard links.

## 3. Configuration and automation

- [x] 3.1 Expose resolve_configuration and compare resolved and observed values. Test disabled supports despite an enabled request separately from enabled supports requiring no extrusion.
- [x] 3.2 Support independent AMS slot profiles, colors and temperatures. Verify PETG and PLA overrides stay isolated.
- [x] 3.3 Add filtered schema search and typed printer, nozzle, material, color, bed, quality and support shortcuts to existing commands.
- [x] 3.4 Compare print variants for the same input with reproducible settings and estimates.
- [x] 3.5 Simplify CLI delegation and serialization. Measure startup and imports, preserve type information, explicit values and defaults.

## 4. Preview and analysis

- [ ] 4.1 Verify direct sliced 3MF input, plate selection, feature and tool colors, support interfaces and an optional embedded legend on installed wheels.
- [x] 4.2 Add travel and role filters, adjacent overlays, multiple layers and grids. Test identical framing and correct legends.
- [x] 4.3 Add isometric and section views and speed and flow palettes with labelled units.
- [x] 4.4 Expose tool gcode-analyze and tool support-analysis, critical layers and native findings for islands, accessibility, bridges and bed contact. Test unsupported metrics explicitly.

## 5. Release verification

- [ ] 5.1 Document runnable uv tool run examples, migration guidance and Python parity. Exercise the installed CLI on real slicer fixtures.
- [ ] 5.2 Verify lint, imports, typing, coverage, native builds and package matrix. Prepare the 1.1.5 version and generated changelog after all acceptance checks pass.
