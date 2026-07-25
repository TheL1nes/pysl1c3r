from collections.abc import Generator
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from slicer_engine.core import SlicerKindEnum
from slicer_engine.engines.orca_slicer.model_info import OrcaSlicerModelInfo
from slicer_engine.engines.orca_slicer.model_validator import (
    OrcaSlicerModelValidator,
)
from slicer_engine.engines.orca_slicer.project_exporter import (
    OrcaSlicerProjectExporter,
)
from slicer_engine.engines.orca_slicer.slicer import OrcaSlicerSlicer
from slicer_engine.engines.prusa_slicer.common import PSModelInfo
from slicer_engine.engines.prusa_slicer.fdm import (
    PSFDMModelValidator,
    PSFDMProjectExporter,
    PSFDMSlicer,
)
from slicer_engine.engines.prusa_slicer.sla import (
    PSSLAModelValidator,
    PSSLAProjectExporter,
    PSSLASlicer,
)
from slicer_engine.schemas.engines.orca_slicer import (
    OrcaSlicerBBLSlicerSettings,
)
from slicer_engine.schemas.engines.prusa_slicer import (
    PSFDMSlicerSettings,
    PSSLASlicerSettings,
    PSSlicerSettings,
)
from slicer_engine.utils import resolve_slicer
from tests.test_data.raw_data import ORCA_SLICER_PATH, PRUSA_SLICER_PATH


def _slicer_path(bundled: Path, kind: SlicerKindEnum) -> Path:
    """Prefer the pinned binary in-tree, else whatever this machine has.

    CI runs against the exact bundled AppImage — deterministic and offline. A
    developer on macOS or Windows has no AppImage, so fall back to the normal
    resolution chain rather than failing collection outright.
    """
    if bundled.is_file():
        return bundled
    return resolve_slicer(kind)


PRUSA_SLICER_BINARY = _slicer_path(
    PRUSA_SLICER_PATH, SlicerKindEnum.PRUSA_SLICER
)
ORCA_SLICER_BINARY = _slicer_path(ORCA_SLICER_PATH, SlicerKindEnum.ORCA_SLICER)


@pytest.fixture
def tmp_path() -> Generator[Path, None, None]:
    with TemporaryDirectory() as d:
        yield Path(d)


# Prusa Slicer Fixtures
@pytest.fixture
def ps_slicer_settings() -> PSSlicerSettings:
    return PSSlicerSettings(slicer_path=PRUSA_SLICER_BINARY)


@pytest.fixture
def ps_fdm_slicer_settings() -> PSFDMSlicerSettings:
    return PSFDMSlicerSettings(slicer_path=PRUSA_SLICER_BINARY)


@pytest.fixture
def ps_sla_slicer_settings() -> PSSLASlicerSettings:
    return PSSLASlicerSettings(slicer_path=PRUSA_SLICER_BINARY)


@pytest.fixture
def ps_model_info(ps_fdm_slicer_settings: PSFDMSlicerSettings) -> PSModelInfo:
    return PSModelInfo(slicer_settings=ps_fdm_slicer_settings)


@pytest.fixture
def ps_fdm_model_validator(
    ps_fdm_slicer_settings: PSFDMSlicerSettings, ps_model_info: PSModelInfo
) -> PSFDMModelValidator:
    return PSFDMModelValidator(
        slicer_settings=ps_fdm_slicer_settings,
        model_info=ps_model_info,  # pyright: ignore[reportArgumentType]
    )


@pytest.fixture
def ps_fdm_slicer(
    ps_fdm_slicer_settings: PSFDMSlicerSettings,
    ps_fdm_model_validator: PSFDMModelValidator,
) -> PSFDMSlicer:
    return PSFDMSlicer(
        slicer_settings=ps_fdm_slicer_settings,
        model_validator=ps_fdm_model_validator,
    )


@pytest.fixture
def ps_fdm_project_exporter(
    ps_fdm_slicer_settings: PSFDMSlicerSettings,
) -> PSFDMProjectExporter:
    return PSFDMProjectExporter(slicer_settings=ps_fdm_slicer_settings)


@pytest.fixture
def ps_sla_project_exporter(
    ps_sla_slicer_settings: PSSLASlicerSettings,
) -> PSSLAProjectExporter:
    return PSSLAProjectExporter(slicer_settings=ps_sla_slicer_settings)


@pytest.fixture
def ps_sla_model_info(
    ps_sla_slicer_settings: PSSLASlicerSettings,
) -> PSModelInfo:
    return PSModelInfo(slicer_settings=ps_sla_slicer_settings)


@pytest.fixture
def ps_sla_model_validator(
    ps_sla_slicer_settings: PSSLASlicerSettings,
    ps_sla_model_info: PSModelInfo,
) -> PSSLAModelValidator:
    return PSSLAModelValidator(
        slicer_settings=ps_sla_slicer_settings,
        model_info=ps_sla_model_info,  # pyright: ignore[reportArgumentType]
    )


@pytest.fixture
def ps_sla_slicer(
    ps_sla_slicer_settings: PSSLASlicerSettings,
    ps_sla_model_validator: PSSLAModelValidator,
) -> PSSLASlicer:
    return PSSLASlicer(
        slicer_settings=ps_sla_slicer_settings,
        model_validator=ps_sla_model_validator,
    )


# Orca Slicer Fixtures


@pytest.fixture
def orca_slicer_slicer(
    orca_slicer_settings: OrcaSlicerBBLSlicerSettings,
    orca_slicer_model_validator: OrcaSlicerModelValidator,
) -> OrcaSlicerSlicer:
    return OrcaSlicerSlicer(
        slicer_settings=orca_slicer_settings,
        model_validator=orca_slicer_model_validator,
    )


@pytest.fixture
def orca_slicer_model_validator(
    orca_slicer_settings: OrcaSlicerBBLSlicerSettings,
    orca_slicer_model_info: OrcaSlicerModelInfo,
) -> OrcaSlicerModelValidator:
    return OrcaSlicerModelValidator(
        slicer_settings=orca_slicer_settings, model_info=orca_slicer_model_info
    )


@pytest.fixture
def orca_slicer_model_info(
    orca_slicer_settings: OrcaSlicerBBLSlicerSettings,
) -> OrcaSlicerModelInfo:
    return OrcaSlicerModelInfo(slicer_settings=orca_slicer_settings)


@pytest.fixture
def orca_slicer_settings() -> OrcaSlicerBBLSlicerSettings:
    return OrcaSlicerBBLSlicerSettings(slicer_path=ORCA_SLICER_BINARY)


@pytest.fixture
def orca_slicer_project_exporter(
    orca_slicer_settings: OrcaSlicerBBLSlicerSettings,
) -> OrcaSlicerProjectExporter:
    return OrcaSlicerProjectExporter(slicer_settings=orca_slicer_settings)
