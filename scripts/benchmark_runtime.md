# Runtime measurements

Measurements were taken on 2026-12-06 using the wheels built for 0.7.0 from GitLab pipelines [4797](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/4797) (Linux) and [4798](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/pipelines/4798) (macOS). Their package metadata reports version 0.6.5. Linux used an AMD Ryzen 7 5800H and Ubuntu 26.04 x86_64; macOS used an Apple M5 Max with macOS 27.2.1 arm64. These were shared machines, not isolated benchmark runners; the values are observations, not performance guarantees or a controlled hardware comparison.

For each engine, `scripts/benchmark_runtime.py` alternated the repository fixtures `CaliCat_Platform.stl` (SHA-256 `48421dffc0db3d843b4810c211bfca7baa44abcc074857a3718e9c589bb3fc0b`) and `bushing_with_flange.stl` (SHA-256 `5a00a08a92c5310d9a10953dfc993169d8f0576716375649f602d84c490ae801`) 30 times each in one process. All 480 estimates succeeded. Default profiles, two threads and `release_memory=True` were used.

The table gives the elapsed time for a fresh Python process estimating the bushing, including imports and engine initialization, with filesystem caches already warm. Each model column gives the median wall and process CPU time of the subsequent 29 calls, in seconds; CPU time can exceed wall time when threads run concurrently. Peak RSS is the largest process high-water mark or before/after RSS sample over all 60 calls. RSS after calls 2 and 60 is the resident memory observed after both models had completed once and after the last operation, in MiB.

| System | Engine | Fresh process, s | CaliCat wall / CPU, s | Bushing wall / CPU, s | Peak RSS, MiB | RSS after 2 → 60, MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Linux | Prusa FDM | 1.89 | 0.026 / 0.046 | 1.336 / 2.614 | 217.7 | 119.7 → 143.6 |
| Linux | Prusa SLA | 5.30 | 0.968 / 1.834 | 4.789 / 9.423 | 363.1 | 137.3 → 151.7 |
| Linux | Orca | 3.29 | 0.188 / 0.359 | 2.717 / 5.310 | 217.1 | 126.0 → 160.5 |
| Linux | Dragonfruit | 1.01 | 0.004 / 0.004 | 0.449 / 0.449 | 96.4 | 96.3 → 96.4 |
| macOS | Prusa FDM | 0.94 | 0.013 / 0.023 | 0.656 / 1.261 | 196.0 | 180.1 → 185.7 |
| macOS | Prusa SLA | 2.34 | 0.395 / 0.737 | 1.982 / 3.872 | 555.1 | 391.1 → 509.9 |
| macOS | Orca | 1.21 | 0.050 / 0.089 | 0.862 / 1.672 | 199.9 | 189.5 → 199.5 |
| macOS | Dragonfruit | 0.57 | 0.002 / 0.002 | 0.261 / 0.260 | 90.7 | 90.1 → 90.6 |

For additional geometric complexity, each engine also estimated the 498,018-triangle Sappho model once per platform. Its STL was reconstructed from the repository's `Sapphos_Head_Refined.positions.bin.xz` triangle positions; the resulting STL SHA-256 was `89d7aabd141978e78ad81cfdda109fec1f8a036cc9ba0f37f584021e6f2c233b`. Every estimate succeeded. The following values are wall seconds / CPU seconds / process peak RSS MiB:

| Engine | Linux | macOS |
| --- | --- | --- |
| Prusa FDM | 1.77 / 2.89 / 205.2 | 0.99 / 1.66 / 260.4 |
| Prusa SLA | 2.69 / 4.48 / 259.1 | 1.48 / 2.53 / 328.8 |
| Orca | 1.92 / 2.82 / 197.1 | 0.76 / 1.08 / 268.4 |
| Dragonfruit | 6.70 / 6.69 / 223.9 | 4.21 / 4.19 / 265.1 |

For error recovery, each engine and platform ran 15 valid estimates, one malformed STL, then 15 valid estimates in the same process. Each malformed STL produced `ModelReadError`, and all following estimates succeeded. The benchmark exits with status 1 when it records the expected error.

Prusa SLA on macOS retained substantially more memory in the 60-call run, so a separate 200-call run alternated the same models. It completed without errors. RSS after calls 2, 60, 120, 160 and 200 was 378.1, 486.4, 565.0, 569.8 and 479.3 MiB respectively; process peak RSS was 622.6 MiB. The observed drop shows that the growth was not monotonic in this run, but does not establish a bound for longer operation or other workloads. Applications should monitor memory and use a separate worker when they require a hard memory limit.
