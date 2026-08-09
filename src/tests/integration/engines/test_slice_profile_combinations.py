from abc import ABC, abstractmethod
from itertools import product
from pathlib import Path
from typing import Protocol

import pytest

from slicer_engine.core import (
    OrcaSlcierBBLFilamentProfileType,
    OrcaSlicerBBLPrinterProfileType,
    OrcaSlicerBBLProcessProfileType,
    OrcaSlicerFDMRunStatusEnum,
    PrusaSlicerFDMMaterialProfileType,
    PrusaSlicerFDMPrinterProfileType,
    PrusaSlicerFDMPrintProfileType,
    PrusaSlicerSLAMaterialProfileType,
    PrusaSlicerSLAPrinterProfileType,
    PrusaSlicerSLAPrintProfileType,
)
from slicer_engine.engines.orca_slicer.slicer import OrcaSlicerSlicer
from slicer_engine.engines.prusa_slicer.fdm import PSFDMSlicer
from slicer_engine.engines.prusa_slicer.sla import PSSLASlicer
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSliceSettings,
    OrcaSlicerSlicerResult,
)
from slicer_engine.schemas.engines.orca_slicer.options.process_options import (
    OrcaSlicerProcessOptions,
    SupportOptions,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSliceSettings,
    PSSLASliceSettings,
)
from slicer_engine.schemas.engines.prusa_slicer.options.fff_options import (
    SupportMaterialOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.options.sla_options import (
    SupportsOptions,
)
from slicer_engine.schemas.engines.prusa_slicer.slicer_result_fdm import (
    PSFDMSliceResult,
)
from slicer_engine.schemas.engines.prusa_slicer.slicer_result_sla import (
    PSSLASliceResult,
)
from tests.test_data.raw_data import STL_FILE_1

type OrcaSlicerCombination = tuple[
    OrcaSlicerBBLPrinterProfileType,
    OrcaSlicerBBLProcessProfileType,
    OrcaSlcierBBLFilamentProfileType,
]

type PSFDMCombination = tuple[
    PrusaSlicerFDMPrinterProfileType,
    PrusaSlicerFDMPrintProfileType,
    PrusaSlicerFDMMaterialProfileType,
]

type PSSLACombination = tuple[
    PrusaSlicerSLAPrinterProfileType,
    PrusaSlicerSLAPrintProfileType,
    PrusaSlicerSLAMaterialProfileType,
]


class SlicerProtocol[SliceSettingsType, SliceResultType](Protocol):
    async def slice(
        self, *files: Path, settings: SliceSettingsType | None = None
    ) -> SliceResultType: ...


class BaseTestSliceProfileCombinations[
    CombinationType: tuple[str, str, str],
    SliceSettingsType,
    SliceResultType,
](ABC):
    """Slice one model through every printer/print/material profile triple.

    The OrcaSlicer triples are the ones lfapi seeds in its `seed-slicing-data`
    migration; the PrusaSlicer ones are the full product of the profile
    Literals this library exposes. Every test really runs the slicer, so each
    subclass supplies its engine through a `slicer` fixture.
    """

    @abstractmethod
    def _return_combinations(self) -> list[CombinationType]:
        pass

    @abstractmethod
    def _return_slice_settings(
        self, combination: CombinationType, output: Path
    ) -> SliceSettingsType:
        pass

    @abstractmethod
    def _assert_slice_result(self, slice_result: SliceResultType) -> None:
        pass

    def pytest_generate_tests(self, metafunc: pytest.Metafunc) -> None:
        if "combination" not in metafunc.fixturenames:
            return

        combinations = self._return_combinations()

        metafunc.parametrize(
            "combination",
            combinations,
            ids=[
                (f"printer={printer}-print={print_profile}-material={material}")
                for printer, print_profile, material in combinations
            ],
        )

    async def test_slice_combination(
        self,
        combination: CombinationType,
        slicer: SlicerProtocol[SliceSettingsType, SliceResultType],
        tmp_path: Path,
    ) -> None:
        # given
        settings = self._return_slice_settings(combination, tmp_path)

        # when
        slice_result = await slicer.slice(STL_FILE_1, settings=settings)

        # then
        self._assert_slice_result(slice_result)


class TestSliceProfileCombinationsOrcaSlicer(
    BaseTestSliceProfileCombinations[
        OrcaSlicerCombination,
        OrcaSlicerBBLSliceSettings,
        OrcaSlicerSlicerResult,
    ]
):
    @pytest.fixture()
    def slicer(self, orca_slicer_slicer: OrcaSlicerSlicer) -> OrcaSlicerSlicer:
        return orca_slicer_slicer

    def _return_combinations(self) -> list[OrcaSlicerCombination]:
        machine_processes: dict[
            OrcaSlicerBBLPrinterProfileType,
            list[OrcaSlicerBBLProcessProfileType],
        ] = {
            "Bambu Lab X1 Carbon 0.4 nozzle": [
                "0.12mm High Quality @BBL X1C",
                "0.16mm High Quality @BBL X1C",
                "0.20mm Strength @BBL X1C",
                "0.12mm Fine @BBL X1C",
                "0.16mm Optimal @BBL X1C",
                "0.24mm Draft @BBL X1C",
                "0.28mm Extra Draft @BBL X1C",
                "0.20mm Standard @BBL X1C",
            ],
            "Bambu Lab P1P 0.4 nozzle": [
                "0.12mm High Quality @BBL P1P",
                "0.16mm High Quality @BBL P1P",
                "0.12mm Fine @BBL P1P",
                "0.16mm Optimal @BBL P1P",
                "0.24mm Draft @BBL P1P",
                "0.28mm Extra Draft @BBL P1P",
                "0.20mm Strength @BBL P1P",
                "0.20mm Standard @BBL P1P",
            ],
            "Bambu Lab X1 Carbon 0.6 nozzle": [
                "0.18mm Standard @BBL X1C 0.6 nozzle",
                "0.30mm Strength @BBL X1C 0.6 nozzle",
                "0.24mm Standard @BBL X1C 0.6 nozzle",
                "0.30mm Standard @BBL X1C 0.6 nozzle",
                "0.36mm Standard @BBL X1C 0.6 nozzle",
                "0.42mm Standard @BBL X1C 0.6 nozzle",
            ],
            "Bambu Lab P1P 0.6 nozzle": [
                "0.18mm Fine @BBL P1P 0.6 nozzle",
                "0.36mm Draft @BBL P1P 0.6 nozzle",
                "0.42mm Extra Draft @BBL P1P 0.6 nozzle",
                "0.30mm Strength @BBL P1P 0.6 nozzle",
                "0.24mm Optimal @BBL P1P 0.6 nozzle",
                "0.30mm Standard @BBL P1P 0.6 nozzle",
            ],
        }
        # lfapi seeds six filament rows carrying only two distinct profiles.
        filament_profiles: list[OrcaSlcierBBLFilamentProfileType] = [
            "Generic PLA",
            "Generic PETG",
            "Generic ABS",
        ]

        return [
            (printer, process, filament)
            for printer, process_profiles in machine_processes.items()
            for process, filament in product(
                process_profiles, filament_profiles
            )
        ]

    def _return_slice_settings(
        self, combination: OrcaSlicerCombination, output: Path
    ) -> OrcaSlicerBBLSliceSettings:
        printer, process, filament = combination
        return OrcaSlicerBBLSliceSettings(
            printer=printer,
            process=process,
            filaments=[filament],
            outputdir=output,
            process_options=OrcaSlicerProcessOptions(
                support=SupportOptions(enable_support=True)
            ),
        )

    def _assert_slice_result(
        self, slice_result: OrcaSlicerSlicerResult
    ) -> None:
        assert (
            OrcaSlicerFDMRunStatusEnum.SLICING_RESULT_EXPORTED
            in slice_result.slicer_run_steps
        ), slice_result.slicer_run_warnings
        assert slice_result.plates


class TestSliceProfileCombinationsPrusaSlicerFDM(
    BaseTestSliceProfileCombinations[
        PSFDMCombination,
        PSFDMSliceSettings,
        PSFDMSliceResult,
    ]
):
    @pytest.fixture()
    def slicer(self, ps_fdm_slicer: PSFDMSlicer) -> PSFDMSlicer:
        return ps_fdm_slicer

    def _return_combinations(self) -> list[PSFDMCombination]:
        printer_profiles: list[PrusaSlicerFDMPrinterProfileType] = [
            "Bambu Lab P1P",
            "Bambu Lab P1P w Bed Leveling",
        ]
        print_profiles: list[PrusaSlicerFDMPrintProfileType] = [
            "P1P Decor - 0.10mm",
            "P1P Decor - 0.15mm",
            "P1P Standard - 0.10mm",
            "P1P Standard - 0.15mm",
            "P1P Standard - 0.20mm",
            "P1P Standard - 0.28mm",
            "P1P Strong - 0.20mm",
            "P1P Strong - 0.28mm",
        ]
        material_profiles: list[PrusaSlicerFDMMaterialProfileType] = [
            "Bambu ABS",
            "Bambu PC",
            "Bambu PLA",
            "Bambu TPU",
        ]

        return list(
            product(printer_profiles, print_profiles, material_profiles)
        )

    def _return_slice_settings(
        self, combination: PSFDMCombination, output: Path
    ) -> PSFDMSliceSettings:
        printer, print_profile, material = combination
        return PSFDMSliceSettings(
            printer_profile=printer,
            print_profile=print_profile,
            material_profile=material,
            output=output,
            support_material=SupportMaterialOptions(support_material=True),
        )

    def _assert_slice_result(self, slice_result: PSFDMSliceResult) -> None:
        assert slice_result.filament_used_cm3 > 0
        assert slice_result.filament_used_g > 0


class TestSliceProfileCombinationsPrusaSlicerSLA(
    BaseTestSliceProfileCombinations[
        PSSLACombination,
        PSSLASliceSettings,
        PSSLASliceResult,
    ]
):
    @pytest.fixture()
    def slicer(self, ps_sla_slicer: PSSLASlicer) -> PSSLASlicer:
        return ps_sla_slicer

    def _return_combinations(self) -> list[PSSLACombination]:
        printer_profiles: list[PrusaSlicerSLAPrinterProfileType] = [
            "Anycubic M7 Max",
        ]
        print_profiles: list[PrusaSlicerSLAPrintProfileType] = [
            "0.05 Normal @ANYCUBIC M7 MAX",
        ]
        material_profiles: list[PrusaSlicerSLAMaterialProfileType] = [
            "Generic Resin @M7 MAX 0.05",
        ]

        return list(
            product(printer_profiles, print_profiles, material_profiles)
        )

    def _return_slice_settings(
        self, combination: PSSLACombination, output: Path
    ) -> PSSLASliceSettings:
        printer, print_profile, material = combination
        return PSSLASliceSettings(
            printer_profile=printer,
            print_profile=print_profile,
            material_profile=material,
            output=output,
            supports_options=SupportsOptions(supports_enable=True),
        )

    def _assert_slice_result(self, slice_result: PSSLASliceResult) -> None:
        assert slice_result.slice_settings.material_milliliters > 0
        assert slice_result.slice_settings.print_time_hours > 0
