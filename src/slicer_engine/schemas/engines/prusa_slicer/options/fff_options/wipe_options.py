from slicer_engine.core import BasePrusaSlicerOptions

__all__ = ["WipeOptions"]


class WipeOptions(BasePrusaSlicerOptions):
    # --wipe
    # Move nozzle while retracting to minimize blobs. (default: 0)
    wipe: bool = False

    # --wiping-volumes-matrix N
    # Matrix of volumes in mm³ to purge new filament for any tool pair.
    wiping_volumes_matrix: list[float] | None = None

    # --wiping-volumes-use-custom-matrix
    # Use a custom wiping volume matrix.
    wiping_volumes_use_custom_matrix: bool = False

    # --wipe-into-infill
    # Purging after toolchange will be done inside this object's infills.
    # This lowers the amount of waste but may result in longer print time due to additional travel moves.
    wipe_into_infill: bool = False

    # --wipe-into-objects
    # Object will be used to purge the nozzle after a toolchange to save material that
    # would otherwise end up in the wipe tower and decrease print time.
    # Colours of the objects will be mixed as a result.
    wipe_into_objects: bool = False
