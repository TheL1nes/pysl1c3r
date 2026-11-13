import argparse
import sys
from importlib.metadata import version
from pathlib import Path

from pysl1c3r import DragonfruitSlicer, OrcaSlicer, PrusaSlicer, PrusaSlicerSLA
from pysl1c3r.engines.uvtools import diagnostics, metadata
from pysl1c3r.schemas.engines.dragonfruit import (
    DragonfruitSlicerSettings,
    DragonfruitSliceSettings,
    SliceJob,
)
from pysl1c3r.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSliceSettings,
    OrcaSlicerPrusaSlicerSettings,
    OrcaSlicerPrusaSliceSettings,
)
from pysl1c3r.schemas.engines.orca_slicer.input import (
    PrintOptions as OrcaOptions,
)
from pysl1c3r.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from pysl1c3r.schemas.engines.prusa_slicer.input import (
    PrintOptions as PrusaOptions,
)
from pysl1c3r.utils.geometry_validation import validate_model_geometry

__all__ = ["main"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("model", type=Path)
    parser.add_argument("step", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    sys.stdout.write(
        f"package {version('pysl1c3r')} pydantic {version('pydantic')}\n"
    )

    prusa = PrusaSlicer()
    orca = OrcaSlicer()
    prusa_sla = PrusaSlicerSLA()
    dragonfruit = DragonfruitSlicer()
    for engine in (prusa, orca, prusa_sla, dragonfruit):
        result = engine.estimate(args.model)
        assert result.material_g > 0 and result.estimated_print_time > 0
        sys.stdout.write(
            f"{type(engine).__name__} {result.material_g} {result.estimated_print_time}\n"
        )
    for engine in (prusa, orca):
        info = engine.info(args.step)
        assert info and info[0].volume > 0
        sys.stdout.write(f"{type(engine).__name__} STEP {info[0].volume}\n")

    core_one = OrcaSlicer(slicer_settings=OrcaSlicerPrusaSlicerSettings())
    core_settings = OrcaSlicerPrusaSliceSettings(
        printer="Prusa CORE One 0.4 nozzle",
        process="0.20mm SPEED @CORE One 0.4",
        filaments=["Prusament PLA @CORE One"],
    )
    core_estimate = core_one.estimate(args.model, settings=core_settings)
    assert core_estimate.material_g > 0
    sys.stdout.write(f"CORE One {core_estimate.material_g}\n")
    geometry = validate_model_geometry(
        args.model, check_self_intersections=False
    )
    assert geometry.parts
    sys.stdout.write(f"geometry parts {len(geometry.parts)}\n")
    sys.stdout.write(
        f"archive metadata {metadata(args.archive).model_dump_json()}\n"
    )
    sys.stdout.write(
        f"archive diagnostics {diagnostics(args.archive).model_dump_json()}\n"
    )

    slices = (
        prusa.slice(
            args.model,
            settings=PSFDMSliceSettings(
                output=args.output,
                options=PrusaOptions(layer_height=0.25, binary_gcode=False),
            ),
        ),
        orca.slice(
            args.model,
            settings=OrcaSlicerBBLSliceSettings(
                outputdir=args.output, options=OrcaOptions(layer_height=0.25)
            ),
        ),
        prusa_sla.slice(
            args.model,
            settings=PSSLASliceSettings(
                output=args.output,
                options=PrusaOptions(
                    layer_height=0.25,
                    initial_layer_height=0.25,
                    display_pixels_x=128,
                    display_pixels_y=128,
                    hollowing_enable=False,
                    pad_enable=False,
                    supports_enable=False,
                    sla_archive_format="SL1",
                ),
            ),
        ),
        DragonfruitSlicer(
            slicer_settings=DragonfruitSlicerSettings(
                auto_supports=False, layer_height_mm=0.25
            )
        ).slice(
            args.model,
            settings=DragonfruitSliceSettings(
                output=args.output,
                job=SliceJob(
                    source_width_px=128,
                    source_height_px=128,
                    width_px=128,
                    height_px=128,
                ),
            ),
        ),
    )
    for result in slices:
        assert (
            result.output_path.is_file()
            and result.output_path.stat().st_size > 100
        )
        sys.stdout.write(
            f"slice {result.output_path.suffix} {result.output_path.stat().st_size}\n"
        )


if __name__ == "__main__":
    main()
