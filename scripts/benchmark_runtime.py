import argparse
import platform
import resource
import sys
from contextlib import nullcontext
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from time import perf_counter, process_time, time
from typing import Literal

from psutil import Process
from pydantic import BaseModel

from slicer_engine import (
    DragonfruitSlicer,
    OrcaSlicer,
    PrusaSlicer,
    PrusaSlicerSLA,
)
from slicer_engine.core import BaseSlicerError
from slicer_engine.schemas.engines.dragonfruit import DragonfruitSlicerSettings
from slicer_engine.schemas.engines.estimate import PrintEstimate
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSSLASlicerSettings,
)

__all__ = ["Measurement", "main"]


class Measurement(BaseModel):
    package_version: str | None
    build_label: str | None
    platform: str
    architecture: str
    python_version: str
    engine: Literal["prusa-fdm", "prusa-sla", "orca", "dragonfruit"]
    model: Path
    iteration: int
    cold: bool
    process_age_s: float
    threads: int
    release_memory: bool
    wall_s: float
    cpu_s: float
    rss_before_mib: float
    rss_after_mib: float
    peak_rss_mib: float
    estimate: PrintEstimate | None
    error: str | None


def installed_version() -> str | None:
    try:
        return version("slicer-engine")
    except PackageNotFoundError:
        return None


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("models", nargs="+", type=Path)
    parser.add_argument(
        "--engine",
        required=True,
        choices=("prusa-fdm", "prusa-sla", "orca", "dragonfruit"),
    )
    parser.add_argument("--repeat", type=int, default=10)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--build-label")
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--release-memory", action=argparse.BooleanOptionalAction, default=True
    )
    args = parser.parse_args()
    if args.repeat < 1:
        parser.error("--repeat must be positive")
    if args.engine == "prusa-fdm":
        engine = PrusaSlicer(
            slicer_settings=PSFDMSlicerSettings(
                threads=args.threads, release_memory=args.release_memory
            )
        )
    elif args.engine == "prusa-sla":
        engine = PrusaSlicerSLA(
            slicer_settings=PSSLASlicerSettings(
                threads=args.threads, release_memory=args.release_memory
            )
        )
    elif args.engine == "orca":
        engine = OrcaSlicer(
            slicer_settings=OrcaSlicerBBLSlicerSettings(
                threads=args.threads, release_memory=args.release_memory
            )
        )
    else:
        engine = DragonfruitSlicer(
            slicer_settings=DragonfruitSlicerSettings(
                threads=args.threads, release_memory=args.release_memory
            )
        )
    process = Process()
    created = process.create_time()
    package_version = installed_version()
    failures = 0
    context = (
        args.output.open("x", encoding="utf-8")
        if args.output
        else nullcontext(sys.stdout)
    )
    with context as output:
        for iteration in range(args.repeat):
            for index, model in enumerate(args.models):
                rss_before = process.memory_info().rss
                process_age = max(0.0, time() - created)
                started, cpu_started = perf_counter(), process_time()
                estimate, error = None, None
                try:
                    estimate = engine.estimate(model.resolve(strict=True))
                except (BaseSlicerError, OSError, ValueError) as exception:
                    failures += 1
                    error = f"{type(exception).__name__}: {exception}"
                wall, cpu = (
                    perf_counter() - started,
                    process_time() - cpu_started,
                )
                peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                if sys.platform != "darwin":
                    peak *= 1024
                measurement = Measurement(
                    package_version=package_version,
                    build_label=args.build_label,
                    platform=platform.platform(),
                    architecture=platform.machine(),
                    python_version=platform.python_version(),
                    engine=args.engine,
                    model=model.resolve(),
                    iteration=iteration,
                    cold=iteration == 0 and index == 0,
                    process_age_s=process_age,
                    threads=args.threads,
                    release_memory=args.release_memory,
                    wall_s=wall,
                    cpu_s=cpu,
                    rss_before_mib=rss_before / 1024**2,
                    rss_after_mib=process.memory_info().rss / 1024**2,
                    peak_rss_mib=peak / 1024**2,
                    estimate=estimate,
                    error=error,
                )
                output.write(measurement.model_dump_json() + "\n")
                output.flush()
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
