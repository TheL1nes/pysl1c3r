from pathlib import Path
from typing import get_args
from zipfile import ZipFile

from pydantic import TypeAdapter, ValidationError

from pysl1c3r.core.catalog import ORCA as MACHINES
from pysl1c3r.core.catalog import PRUSA
from pysl1c3r.core.consts.common import THREE_MF_EXTENSION

from ..core import PrusaSlicerFDMPrinterProfileType as FdmPrinter
from ..core import PrusaSlicerSLAPrinterProfileType as SlaPrinter
from ..core.utils.orca_slicer import orca_profile
from ..schemas.engines import auto
from ..schemas.engines import dragonfruit as df
from ..schemas.engines import orca_slicer as orca
from ..schemas.engines import prusa_slicer as ps
from ..schemas.engines.auto import AutoSlicerSettings as Config
from ..schemas.engines.auto import AutoSliceSettings as Job
from ..schemas.engines.configuration_validation import ConfigurationValidation
from ..schemas.engines.orca_slicer import estimate as orca_result
from ..schemas.engines.project_3mf import Project3MFCreate
from ..schemas.engines.project_3mf import Project3MFPrinter as Printer
from ..schemas.engines.project_3mf import Project3MFSource as Source
from ..schemas.engines.prusa_slicer import plate_result as ps_result
from ..utils.project_3mf import settings as project
from ..utils.project_3mf.archive import validate_3mf_archive
from . import DragonfruitSlicer, OrcaSlicer, PrusaSlicer, PrusaSlicerSLA
from .base import BaseSlicerEngine

__all__ = ["Slicer"]

type Engine = OrcaSlicer | PrusaSlicer | PrusaSlicerSLA | DragonfruitSlicer
type Estimate = (
    orca_result.OrcaPrintEstimate | ps_result.PrusaPrintEstimate | df.Estimate
)
type Result = (
    orca_result.OrcaSliceResult | ps_result.PrusaSliceResult | df.SliceResult
)
type Info = orca.OrcaSlicerModelInfomation | ps.PSModelInfomation | df.ModelInfo

PRUSA_FDM = get_args(FdmPrinter.__value__) + tuple(PRUSA["printer"])
PRUSA_SLA = get_args(SlaPrinter.__value__) + tuple(PRUSA["sla_printer"])
DRAGONFRUIT = get_args(auto.DragonfruitPrinter.__value__)
SLA_PRINTERS = PRUSA_SLA + DRAGONFRUIT
PRUSA_ONLY = set(PRUSA_FDM + PRUSA_SLA) - set(MACHINES["machine"])
ORCA = TypeAdapter(orca.OrcaSlicerSlicerSettingsType)


class Slicer(BaseSlicerEngine[Config, Job, Result, Info, Job, Estimate]):
    """Select a backend for each job and preserve its embedded print settings."""

    def __init__(
        self,
        *,
        printer: auto.PrinterProfile | None = None,
        technology: auto.Technology | None = None,
    ):
        config = Config(printer=printer, technology=technology)
        super().__init__(slicer_settings=config)
        self.technology = technology
        if printer:
            self.technology = "sla" if printer in SLA_PRINTERS else "fdm"
            if technology and self.technology != technology:
                raise ValueError(f"Printer requires {self.technology.upper()}")

    def project_printer(
        self, files: tuple[Path, ...], target: Printer | None
    ) -> tuple[Printer | None, bool]:
        printers: list[Printer] = []
        has_material = False
        for file in files:
            if file.suffix.lower() != THREE_MF_EXTENSION:
                continue
            with ZipFile(file) as zf:
                validate_3mf_archive(zf)
                paths = zf.namelist()
                if project.PRUSA_PROJECT_SETTINGS_PATH in paths:
                    printer, _, _ = project.read_prusa_project_settings(zf)
                    printers.append(printer or Printer(source=Source.PRUSA))
                if project.BAMBU_PROJECT_SETTINGS_PATH in paths:
                    printer, slots = project.read_bambu_project_settings(zf)
                    has_material |= bool(slots)
                    printers.append(printer or Printer())
        if not printers:
            return None, False
        if len({p.source for p in printers}) > 1:
            raise ValueError("Projects contain conflicting slicer settings")
        printer = printers[0]
        if target:
            fields = target.model_dump(exclude_unset=True)
            printers.append(printer.model_copy(update=fields))
        if any(p != printer for p in printers):
            raise ValueError("Projects have conflicting printer profiles")
        if not (printer.profile or printer.model) and (
            printer.bed_shape_mm or printer.nozzle_diameters_mm
        ):
            raise ValueError("Cannot verify the selected printer")
        return printer, has_material

    def select(
        self,
        files: tuple[Path, ...],
        settings: Job | None = None,
        *,
        target: Printer | None = None,
    ) -> Engine:
        """Return the configured backend without running the slicer."""
        embedded, has_material = self.project_printer(files, target)
        printer = embedded or target or Printer()
        saved = printer.profile or printer.model
        requested = self.slicer_settings.printer
        if saved and requested and saved != requested:
            raise ValueError(
                f"Selected printer conflicts with the project: {requested!r} "
                f"vs {saved!r}. Change the printer in the 3MF first."
            )
        name = saved or requested
        if not name:
            raise ValueError("Provide a supported printer or 3MF profile")
        has_source = embedded or "source" in printer.model_fields_set
        source = printer.source if has_source else None
        prusa = source == Source.PRUSA or (not source and name in PRUSA_ONLY)
        sla = name in SLA_PRINTERS
        technology = printer.technology
        if prusa and name not in PRUSA_FDM + PRUSA_SLA:
            if not technology:
                raise ValueError("Cannot determine print technology")
            sla = technology == "SLA"
        if (technology and sla != (technology == "SLA")) or (
            self.technology and sla != (self.technology == "sla")
        ):
            raise ValueError("Print technology conflicts with the printer")
        job = settings or Job()
        if job.gcode_3mf and (prusa or sla):
            raise ValueError("G-code 3MF export requires OrcaSlicer")
        if sla and (job.infill_density_percent is not None or job.perimeters):
            raise ValueError("Infill and walls are only supported for FDM")
        if prusa:
            return self.prusa(job, sla, embedded, name)
        if not source and name in DRAGONFRUIT:
            return self.dragonfruit(name, job)
        return self.orca(name, settings, embedded, has_material)

    def prusa(
        self, job: Job, sla: bool, printer: Printer | None, name: str
    ) -> PrusaSlicer | PrusaSlicerSLA:
        if name not in PRUSA_FDM + PRUSA_SLA and not (
            printer
            and printer.profile
            and printer.model
            and printer.bed_shape_mm
            and (sla or printer.nozzle_diameters_mm)
        ):
            raise ValueError("Unsupported or incomplete Prusa printer profile")
        saved = printer and (printer.profile or printer.model)
        options = {
            "layer_height": job.layer_height_mm,
            "supports_enable" if sla else "support_material": job.supports,
            "fill_density": job.infill_density_percent,
            "perimeters": job.perimeters,
        }
        values = {
            "printer_profile": None if saved else name,
            "print_profile": job.process_profile,
            "material_profile": job.material_profile,
            "options": {k: v for k, v in options.items() if v is not None},
            "plate_id": job.plate_id,
        }
        if not printer:
            values = {k: v for k, v in values.items() if v is not None}
        if sla:
            config = ps.PSSLASlicerSettings.model_validate(values)
            return PrusaSlicerSLA(slicer_settings=config)
        config = ps.PSFDMSlicerSettings.model_validate(values)
        return PrusaSlicer(slicer_settings=config)

    def orca(
        self, name: str, job: Job | None, printer: Printer | None, slots: bool
    ) -> OrcaSlicer:
        try:
            machine = ORCA.validate_python({"printer": name})
        except ValidationError as error:
            message = f"Unsupported project printer profile: {name}"
            raise ValueError(message) from error
        settings = job or Job()
        defaults = orca_profile(machine.profile, name, "machine", name)
        model = printer and printer.model
        if model and model not in (name, defaults["printer_model"]):
            raise ValueError(f"Project printer model conflicts with {name}")
        material, process = settings.material_profile, settings.process_profile
        filaments = None if slots else defaults.get("default_filament_profile")
        options = {
            "layer_height": settings.layer_height_mm,
            "wall_loops": settings.perimeters,
            "sparse_infill_density": settings.infill_density_percent,
            "enable_support": settings.supports,
        }
        values = {
            "printer": name,
            "filaments": [material] if material is not None else filaments,
            "process": process or defaults.get("default_print_profile"),
            "plate_id": settings.plate_id,
            "outputdir": settings.output_directory,
            "gcode_3mf": settings.gcode_3mf,
            "options": {k: v for k, v in options.items() if v is not None},
        }
        values = {
            k: v for k, v in values.items() if v is not None or not printer
        }
        try:
            config = type(machine).model_validate(values)
        except ValidationError as error:
            if job is None:
                return OrcaSlicer(slicer_settings=machine)
            message = "Provide supported material and process profiles"
            raise ValueError(message) from error
        # Only explicit overrides take priority over the 3MF.
        if printer and (printer.profile or model):
            config.model_fields_set.discard("printer")
        if printer and process is None:
            config.model_fields_set.discard("process")
        for profile, kind in ((process, "process"), (material, "filament")):
            if not (printer and profile):
                continue
            data = orca_profile(machine.profile, name, kind, profile)
            allowed = data.get("compatible_printers")
            if allowed and name not in allowed:
                raise ValueError(f"{profile} is incompatible with {name}")
        return OrcaSlicer(slicer_settings=config)

    def dragonfruit(self, name: str, job: Job) -> DragonfruitSlicer:
        if job.process_profile is not None or job.material_profile is not None:
            raise ValueError("Profiles are not supported for SLA auto settings")
        if job.plate_id:
            raise ValueError("Plate selection is not supported by Dragonfruit")
        printer = TypeAdapter(auto.DragonfruitPrinter).validate_python(name)
        base = df.DragonfruitSlicerSettings()
        config = df.get_printer_settings(printer, base)
        if job.supports is not None:
            config.auto_supports = job.supports
        if job.layer_height_mm is not None:
            config.layer_height_mm = job.layer_height_mm
        return DragonfruitSlicer(slicer_settings=config)

    def info(self, *files: Path) -> list[Info]:
        return [*self.select(files).info(*files)]

    def export_project(self, *files: Path, output_file_path: Path) -> Path:
        engine = self.select(files)
        return engine.export_project(*files, output_file_path=output_file_path)

    def create_project(
        self, project: Project3MFCreate, *, output_file_path: Path
    ) -> Path:
        files = tuple(
            part.file_path
            for plate in project.plates
            for obj in plate.objects
            for part in obj.parts
        )
        printer = project.printer or Printer()
        engine = self.select(files, target=project.printer)
        if not isinstance(engine, PrusaSlicer | OrcaSlicer):
            raise ValueError("Project creation is not supported by this slicer")
        profile = self.slicer_settings.printer
        if profile and not printer.profile:
            printer = printer.model_copy(update={"profile": profile})
            project = project.model_copy(update={"printer": printer})
        return engine.create_project(project, output_file_path=output_file_path)

    def validate_configuration(
        self, *files: Path, settings: Job | None = None
    ) -> ConfigurationValidation:
        engine = self.select(files, settings or Job())
        return engine.validate_configuration(*files)

    def prepare(self, files: tuple[Path, ...], settings: Job | None) -> Engine:
        engine = self.select(files, settings or Job())
        result = engine.validate_configuration(*files)
        if result.errors or not result.fits:
            raise ValueError("; ".join(result.errors) or "Model does not fit")
        return engine

    def estimate(self, *files: Path, settings: Job | None = None) -> Estimate:
        return self.prepare(files, settings).estimate(*files)

    def slice(self, *files: Path, settings: Job | None = None) -> Result:
        engine = self.prepare(files, settings)
        output = settings and settings.output_directory
        if not output or isinstance(engine, OrcaSlicer):
            return engine.slice(*files)
        if isinstance(engine, PrusaSlicer):
            job = ps.PSFDMSliceSettings(output=output)
            return engine.slice(*files, settings=job)
        if isinstance(engine, PrusaSlicerSLA):
            job = ps.PSSLASliceSettings(output=output)
            return engine.slice(*files, settings=job)
        job = df.DragonfruitSliceSettings(output=output)
        return engine.slice(*files, settings=job)
