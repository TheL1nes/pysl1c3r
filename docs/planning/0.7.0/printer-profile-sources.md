# Printer and material profile sources

Source check: 2026-11-13. These observations are inputs to task 4.1, not complete slicer profiles. Select an exact printer revision, nozzle, material and process profile before claiming manufacturer equivalence.

## Prusa CORE One+ and Prusament PLA

- [Prusa's CORE One+ product page](https://www.prusa3d.com/core-one/) gives a 250 × 220 × 270 mm build volume.
- [Prusa's MMU3 compatibility page](https://help.prusa3d.com/article/mmu3-compatibility_470808?product=mmu3) lists CORE One/+ as compatible with MMU3. This does not provide the Orca multi-material profile, purge settings or tool assignments.
- [Prusa's PLA guide](https://help.prusa3d.com/article/pla_2062?product=mk3-5) recommends 215 °C for the first layer, 210 °C for subsequent layers and a 60 °C bed. It is a general PLA guide, not a complete CORE One+ Prusament PLA process profile.

A pinned source for the actual CORE One+ and Prusament PLA slicer profiles, their inheritance, process settings and nozzle variant is still needed. Do not substitute another printer's profile and describe it as equivalent.

## Photon Mono M7 Max and Anycubic Standard Resin

- [Anycubic's product listing](https://store.anycubic.com/collections/new-arrivals-for-fans) gives a 298 × 164 × 300 mm print volume.
- [Anycubic's resin settings](https://wiki.anycubic.com/en/filament-and-resin/resin-settings) list a standard-speed M7 Max profile for Standard Resin: 2 s exposure, 30 s bottom exposure, five bottom layers, 8 mm lift, 6 mm/s lift and retract speeds, and 0.5 s light-off time. They also list a different high-speed profile. The selected process and resin version must be identified explicitly.

The source calls the 0.5 s value light-off time; it must not be equated to a particular wait-before-exposure field without verifying the printer and slicer timing semantics. The table alone does not establish the selected grey resin's density or a complete profile. The requested 0.05 mm layer height is a project requirement and must be checked against the selected source profile.

## Sonic Mega 8K V2 and Anycubic resin

[Phrozen's printer setup table](https://helpcenter.phrozen3d.com/hc/en-us/articles/6316129319705-How-to-Manually-Add-Your-3D-Printer-to-Slicer-Software) lists 330.24 × 185.76 × 400 mm and 7680 × 4320 pixels for this model. This establishes machine dimensions, not exposure and motion settings for Anycubic Standard Resin. No manufacturer profile for that specific printer and resin combination has been verified here; those values and material density remain unverified rather than manufacturer recommendations.
