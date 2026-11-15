# OrcaSlicer 2.5.1 Bambu Lab profile comparison

The Bambu Lab profiles were generated with the native resolver from OrcaSlicer 2.5.1, revision `eef7710cb102fdb51a9bcdbd9efd61047f44774a`. The source profile directory and manifest digest is `ff6c2a276f1c89d25ae39bc3575a2b5d41284f0a1aa4d827b91a863ee5965895`; the Orca filament library digest is `f44893ee9c259c93436508cf903c860dc2b6ae41012f6390fd5e0c3cb057cb6d`.

On Linux, all 2,217 instantiated Bambu Lab profiles in the source manifest and five existing AliZ filament names from Orca's filament library matched a separate native-resolver pass after resolving their generated inheritance. The prior bundled AliZ files referenced missing parent profiles. The two instantiated names absent from both upstream manifests retain their previously resolved settings. Existing profile names remain available.

The extended generator was also run on the pinned Prusa profiles in a separate directory. Its complete profile tree, manifest and Python type aliases were byte-identical to the existing generated files.

For one estimate, `CaliCat_Platform.stl` (SHA-256 `48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`) was centered on the bed. Both paths used the Bambu Lab P2S 0.4 mm printer, Bambu PLA Basic and 0.20 mm Standard profiles, two threads, and disabled supports. The binding estimated without exporting G-code; the official OrcaSlicer 2.5.1 Linux release exported it in an offline Ubuntu container. The three resolved profile SHA-256 values were `ed384065f2c5558877ccb3cdf3ec1a62ef1e346e61a86748779cd3cba4c8a2b4`, `c696c49c90e576a7580fdfec45dc6beca5d9f8fe95bd0251a7328aeeba31669c`, and `b91efb9bf0a888189b1c77325f75b818a64a72fa8728ac468bc4dbf7df577af6`.

| Result | Material (g) | Material (ml) | Time (s) |
|---|---:|---:|---:|
| Binding | 2.073408 | 1.645562 | 947.767 |
| Official G-code footer | 2.07 | 1.65 | 947 |

The difference is within the footer-rounding tolerances of 0.0051 g, 0.0051 ml and 1.01 s. The regression uses the original model position and the same profiles. This compares one model and configuration; it does not establish physical accuracy or an error bound for other models.

A separate two-filament overhang used the P1P 0.4 mm printer, 0.20 mm Standard process, Bambu PLA Basic and Generic PLA, with support and interface assigned to the second filament. The centered STL SHA-256 was `8b565927116269a03a2a33cfacc397de57f3200b0ad905b45edb4850ca3a93aa`. Both paths used the same generated profiles and explicit support, temperature, purge and cut-retraction settings. Native totals were 3.719539 / 3.136042 g and 2.952015 / 2.529066 ml; the official footer reported 3.72 / 3.14 g and 2.95 / 2.53 ml. Native time was 2994.143 s versus 2994 s in the footer. The official G-code's positive relative XY extrusion in support and interface sections totaled 0.671420725 ml on the second filament, versus 0.671420763 ml in the estimate. The G-code SHA-256 was `dda956e4b3a3687d5f53417fd04440e3710fbfff8417746da56c1cdde0d27571`. These results cover this configuration, not all multi-material prints.

For the `kuwait-multiplate.3mf` regression, both paths used the P1P printer and process and four Generic PLA slots. An Orca-compatible copy of the project was used for the official CLI (SHA-256 `1033a17d4d7a3483d0f9e80c884479d157bed86dbfa7f84d019d71ef09c424fe`); selected settings were aligned explicitly. Without supports, estimated per-slot weights matched the official footers to their 0.01 g precision: 5.64 / 4.81 / 2.73 / 2.56 g for plate 1 and 4.90 / 4.78 / 2.65 / 4.76 g for plate 2. Native times were 6618.738 and 6897.736 seconds; the footers reported 6619 and 6897 seconds. On plate 2 with supports, the official G-code contained 2.1377840 ml of support and interface on slot 2 when both used that slot; assigning the interface to slot 3 produced 2.0131470 and 0.1185344 ml on slots 2 and 3. The estimator matched these amounts within 0.00001 ml. Reference G-code hashes without supports were `461cb636b2a41386c1754d89b2e5f173473adbde7c8468ed572c2f791149d79f` and `37fb259174a6ace8dc95244d7585bda9f060af5966a22ac654e18828b8194647`. The generated G-code configuration blocks do not match entirely: for example, the native run used the profile's default filament colors, whereas the CLI export retained the project's four colors. The comparison does not establish equivalence for all settings.

## Plate 2 across Linux and macOS

The same second plate was tested with the current generated P1P profiles on Linux x86_64 and macOS 27 arm64. The original input SHA-256 was `09e1ae5f4c9fb0e90a3393821bb7312eeb4ab10d1c1fbf439ef863c7c6ebabbb`. Both runs used four Generic PLA slots, a textured bed, a prime tower at (15, 150), model center (185.425, 142), no supports and two threads. The 730 recorded G-code configuration entries matched between the two bindings. The Linux binding SHA-256 was `9e43cd871b1e72293eed4914810eb781a2ad5164e3de43ea64fe40c5bdd0bec7`; the macOS binding SHA-256 was `c6d034c5eaf07adf815c89962e33ac0c613a6fadb5e1cd3cf5dc8b87a835e21c`.

| Seam position | Linux estimate (s) | macOS estimate (s) | Difference (s) |
|---|---:|---:|---:|
| aligned | 6897.736 | 6896.238 | 1.498 |
| back | 6900.938 | 6900.783 | 0.156 |

The slice and estimate times matched on each platform. With aligned seams, three estimates each at one, two and four threads returned the same value within each platform. The Linux and macOS exports contained 638 and 630 wipe blocks, respectively, with 2,577 and 2,460 XY moves inside them. Changing only the seam setting to `back` yielded 667 and 666 wipe blocks with 2,462 and 2,461 XY moves. The different seam setting changes routing and does not prove the cause of the platform difference.

The earlier Linux wrapper used four copies of the profile's default color and its default purge settings. Explicitly setting the project colors alone did not change its time or material values for this fixture.

A later comparison retained the project's four colors, 280 mm³ off-diagonal purge volumes and multiplier 1.0. With the same P1P profiles and aligned settings, the native estimate reported 9.360459 / 9.243410 / 4.879710 / 6.989922 g and 8250.887 seconds for plate 2; the official OrcaSlicer 2.5.1 Linux export reported 9.36 / 9.24 / 4.88 / 6.99 g and 8250 seconds. The official G-code SHA-256 was `a1cbf7bbf3ce3487771351d73056a30666d33d3b73412844786c7ed9dd2bcef7`. The input and official-compatible copy were the same as above. The wrapper now loads these saved material settings for a single project; an explicit `PrintOptions` value takes precedence. A different filament or nozzle count requires a compatible matrix, and color changes require one supplied by the caller. Other project settings and automatic color-based purge recalculation remain outside this comparison.

The 90,000 initial random double values generated by the pinned sampling code's seeded generator matched bit for bit in an isolated test with the Linux and macOS toolchains. This does not establish that triangle selection or subsequent geometry calculations match. The platform difference remains under investigation in [issue #11](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/issues/11); this is one project, not a general accuracy bound.
