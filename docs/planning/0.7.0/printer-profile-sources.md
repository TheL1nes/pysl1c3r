# Printer and material profile sources

Initial source check: 2026-11-13; the Orca profile reference was updated on 2026-11-15. These observations are inputs to task 4.1, not complete slicer profiles. Select an exact printer revision, nozzle, material and process profile before claiming manufacturer equivalence.

## Prusa CORE One+ and Prusament PLA

- [Prusa's CORE One+ product page](https://www.prusa3d.com/core-one/) gives a 250 × 220 × 270 mm build volume.
- [Prusa's MMU3 compatibility page](https://help.prusa3d.com/article/mmu3-compatibility_470808?product=mmu3) lists CORE One/+ as compatible with MMU3. This does not provide the Orca multi-material profile, purge settings or tool assignments.
- [Prusa's PLA guide](https://help.prusa3d.com/article/pla_2062?product=mk3-5) recommends 215 °C for the first layer, 210 °C for subsequent layers and a 60 °C bed. It is a general PLA guide, not a complete CORE One+ Prusament PLA process profile.

[PrusaSlicer 2.9.7's pinned manufacturer profiles](https://github.com/prusa3d/PrusaSlicer/blob/450d70dd81c9b8990bc6bc8e690e31f82ddceb11/resources/profiles/PrusaResearch.ini) identify `COREONE` as “CORE One && CORE One+” and also list the MMU3 variant. They provide separate printer, filament and process sections, including `Prusa CORE One 0.4 nozzle`, `Prusament PLA @COREONE` and `0.20mm SPEED @COREONE 0.4`; the filament and process sections inherit other settings. Resolve that inheritance before using their values.

[OrcaSlicer 2.5.1's pinned 0.4 mm machine profile](https://github.com/OrcaSlicer/OrcaSlicer/blob/eef7710cb102fdb51a9bcdbd9efd61047f44774a/resources/profiles/Prusa/machine/Prusa%20CORE%20One%200.4%20nozzle.json) selects Orca's `Prusament PLA @CORE One` and `0.20mm SPEED @CORE One 0.4` presets. It names the printer CORE One, without explicitly claiming CORE One+ or equivalence to the PrusaSlicer presets. Verify that mapping and the resolved settings before presenting an Orca configuration as manufacturer-equivalent.

## Photon Mono M7 Max and Anycubic Standard Resin

- [Anycubic's M7 Max manual](https://wiki.anycubic.com/m7-max/photon_mono_m7_max-en-v0.0.2.pdf) gives a 297.5 × 164 × 300 mm build volume and 6480 × 3600 pixel resolution. Its [product listing](https://store.anycubic.com/collections/new-arrivals-for-fans) rounds the width to 298 mm; the configuration uses the manual's more precise value.
- [Anycubic's recommended parameters](https://store.anycubic.com/pages/resin-user-manual) list the same M7 Max values for Standard Resin and Standard Resin V2: 0.05 mm layers, 2 s exposure, 30 s bottom exposure, five bottom layers, 8 mm lift, 6 mm/s lift and retract speeds, and 0.5 s light-off time. The table does not distinguish resin colors. Other resins have separate rows; for example, ABS-Like Resin 3.0 specifies 3.2 s exposure for this printer.

The source calls the 0.5 s value light-off time; it must not be equated to a particular wait-before-exposure field without verifying the printer and slicer timing semantics. The table alone does not establish the selected grey resin's density or a complete profile.

Anycubic's [general troubleshooting guide](https://us.anycubic3d.com/blogs/3d-printing-guides/fix-incomplete-resin-prints) describes Photon Workshop off time as a delay after the UV light turns off and before the platform moves. It does not identify an M7 Max firmware or Workshop version, or establish how the table value maps to this engine's separate waits, so the helper still requires those waits explicitly.

The newer [Photon Workshop manual for Photon P1, page 14](https://wiki.anycubic.com/photon-p1/%E5%88%87%E7%89%87%E8%BD%AF%E4%BB%B6/Anycubic%20Photon%20Workshop-EN-V1.0.0.pdf) instead lists Off Time and Wait Before Lift separately. It describes the latter as the interval after exposure and before lifting, whereas it describes Off Time as a period between layers. This manual targets a different printer and does not establish whether the M7 Max table uses the same timing semantics. The sources therefore do not justify assigning the table value to a specific Dragonfruit wait.

The [Anycubic resin settings page](https://wiki.anycubic.com/en/filament-and-resin/resin-settings) additionally recommends increasing exposure time by 30% and reducing Z-axis speed by 30% below 20 °C. The helper uses the table values and does not detect or compensate for temperature.

The [M7 Max manual, pages 20–21](https://wiki.anycubic.com/m7-max/photon_mono_m7_max-en-v0.0.2.pdf), says the default off compensation can add time and adjust speed for large layer areas; optional intelligent release can also change printing speed. Dragonfruit's estimate uses fixed movement and wait settings, so it does not model these printer-side adjustments. Its calculated time should not be presented as an exact prediction with those functions enabled.

Anycubic's [Standard Resin user manual](https://cdn.shopify.com/s/files/1/0245/5519/2380/files/Anycubic_Standard_Resin_User_Manual_V1.0-EN_1.pdf?ref=loox-pr&v=1663574587) gives a density range of 1.05–1.25 g/cm³, while its [2024 safety data sheet](https://cdn.shopify.com/s/files/1/0245/5519/2380/files/EN_SDS_Standard_Resin___SDS_SGS_GHS_ANNEXII_CLP_20241014_SGS-SHENZHEN-38_Shenzhen_Anycubic_Technology_Co._Ltd_df02f237-004e-497d-b10f-db32fb5d9bd9.pdf?v=1753970739) says density is unavailable. Neither source specifies an exact value for the selected grey resin.

Anycubic's [Standard Resin Mix & Match listing](https://store.anycubic.com/products/standard-resin-mix-match-deal), checked on 2026-11-17, offers a grey variant and states a density of 1.13 g/cm³ in its general product specifications. The page does not identify a batch or give a separate density for each colour. This is a manufacturer-published value for that listing, but it does not establish the density of every bottle labelled Standard Resin or resolve the differing safety data below. Use 1.13 g/ml only when the listing matches the material being estimated.

For a grey Standard Resin listing, [123-3D](https://www.123-3d.co.uk/collections/resin/products/anycubic-standard-resin) reports 1.13 g/cm³ and links a [2023 safety data sheet](https://www.123-3d.co.uk/cdn/shop/files/DLQ06013_SDS_EN.pdf?v=6727824131683282836) identifying Anycubic as its supplier, describing the resin as grey and reporting 0.8–0.9 g/cm³. The product page uses seller SKU `DLQ06013`; the sheet does not identify a matching manufacturer SKU or batch. These conflicting published figures do not establish the density of a particular bottle or whether the sources describe the same formulation. The caller must supply a density appropriate to the material in use.

`photon_mono_m7_max_standard_resin` constructs Dragonfruit settings from the machine dimensions and standard-speed exposure, layer and motion values above. It requires the caller to supply `material_density_g_ml`, `wait_before_exposure_s` and `wait_after_exposure_s`; these are not asserted to be manufacturer recommendations. Other Dragonfruit settings, including support geometry, retain library defaults and are not manufacturer-verified. Anti-aliasing and separate bottom-layer motion are not represented by these estimate settings. This is a starting configuration, not a verified complete print profile.

## Sonic Mega 8K V2 and Anycubic resin

[Phrozen's printer setup table](https://helpcenter.phrozen3d.com/hc/en-us/articles/6316129319705-How-to-Manually-Add-Your-3D-Printer-to-Slicer-Software) lists 330.24 × 185.76 × 400 mm and 7680 × 4320 pixels for this model. This establishes machine dimensions, not exposure and motion settings for Anycubic Standard Resin. No manufacturer profile for that specific printer and resin combination has been verified here; those values and material density remain unverified rather than manufacturer recommendations.

Phrozen's [Sonic Mega 8K V2 resin profile page](https://info.phrozen3d.com/pages/resin-sonic-mega-8k-v2) loads its entries from the `resin.phrozen3d.info` API for that machine. On 2026-11-17 its [`resins` endpoint](https://resin.phrozen3d.info/api/resins?machine=Phrozen%20Sonic%20Mega%208K%20V2) returned 33 entries, all branded Phrozen, and [`resin-variants`](https://resin.phrozen3d.info/api/resin-variants?machine=Phrozen%20Sonic%20Mega%208K%20V2) returned 58 variants; neither response contained an Anycubic entry. The responses' SHA-256 digests were `df3883182f6cdc9fe320278be8bd0b0f0a862f8a7c12d64584f3f5a0cad653fd` and `6487e2470202e539ef8f6d4594f5ec5267ef46805e775fe8c21256cba24efcee`. This checks that published machine-specific catalog, not every possible source or future revision.

`sonic_mega_8k_v2(settings)` returns a copy with those three build-volume dimensions. It leaves all material, timing and support settings unchanged; the caller must choose and validate those separately. This is a machine-volume configuration, not a verified resin profile.

[Phrozen's timing documentation](https://helpcenter.phrozen3d.com/hc/en-us/articles/6371494663833-How-can-Light-off-Delay-improve-3D-prints) describes different light-off-delay semantics in Phrozen OS and CHITUBOX: its CHITUBOX value includes movement time. Do not copy a light-off value into a Dragonfruit wait field without checking the source format and timing semantics.

Phrozen's [CHITUBOX profile download page](https://info.phrozen3d.com/pages/chitubox-printing-profiles) links a profile under the V2 label. The downloaded file (SHA-256 `ae7305380a469dae2c8de236903c34822369a372320be4c46aa61a65fb60a174`, checked 2026-11-14) identifies its machine as `Phrozen Sonic Mega 8K` and lists no Anycubic resin. It does not establish the requested resin settings for the V2.

These helpers configure estimation and build-volume settings. They do not set `SliceJob` pixel dimensions or the printer file format; its default 640 × 480 raster is not the native resolution of either printer. Set an appropriate job and verify printer format support before using an exported archive.
