# OrcaSlicer 2.5.1 Elegoo profile comparison

The Elegoo profiles were generated with the native resolver from OrcaSlicer 2.5.1, revision `eef7710cb102fdb51a9bcdbd9efd61047f44774a`. The source profile directory and manifest digest is `1d6fc8461616b0ccb4de347e129241b2f6bfba2d6eed1f364552527e0d7ac056`. On Linux, all 556 instantiated upstream profiles matched a separate native-resolver pass after resolving their generated inheritance. The 172 instantiated profiles removed from the upstream Elegoo manifest retain their previously resolved settings. Four new filament names differ only in case from existing names; they are stored under distinct paths for case-insensitive filesystems.

For one estimate, `CaliCat_Platform.stl` (SHA-256 `48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`) was centered on the bed. Both paths used the default OrangeStorm Giga 0.4 mm printer, Elegoo PLA and 0.20 mm Standard profiles, two threads, and disabled supports. The binding estimated without exporting G-code; the official OrcaSlicer 2.5.1 Linux release exported it in an offline Ubuntu container. The three resolved profile SHA-256 values were `3134a97a5a11396624d508a2e0ce63461a446b55a9f001864a23436730a5957a`, `5e6aa5436b0508e54d58b7a8a33151f903dca2a819a9354e8b503b85b50096b4`, and `e96af4bef33c1ff7d5623861de3ec6b8d458fc5e9dbfafdf6ce0c1938889d4c9`.

| Result | Material (g) | Material (ml) | Time (s) |
|---|---:|---:|---:|
| Binding | 2.356435 | 1.885148 | 399.178 |
| Official G-code footer | 2.36 | 1.89 | 399 |

The difference is within the footer-rounding tolerances of 0.0051 g, 0.0051 ml and 1.01 s. The regression uses the original model position and the same profiles. This compares one model and configuration; it does not establish physical accuracy or an error bound for other models.
