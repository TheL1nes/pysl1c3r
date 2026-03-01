from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from slicer_engine.engines.orca_slicer.project_exporter import (
    OrcaSlicerProjectExporter,
)
from slicer_engine.engines.prusa_slicer.fdm import PSFDMProjectExporter
from slicer_engine.engines.prusa_slicer.sla import PSSLAProjectExporter
from tests.test_data.raw_data import (
    FDM_STLS_FILES_TO_SLICE,
    STL_FILE_1,
    STL_FILE_2,
    STL_FILE_3,
    STL_FILE_6,
)

SINGLE_FILE_TEST_CASES = [
    pytest.param(STL_FILE_1, id="3D_Print_Display"),
    pytest.param(STL_FILE_2, id="0105252"),
    pytest.param(STL_FILE_3, id="PIERRE_ET_CROIX"),
    pytest.param(STL_FILE_6, id="ANGLE_CIMETIERE"),
]

MULTI_FILE_TEST_CASES = [
    pytest.param([STL_FILE_1, STL_FILE_3], id="2_files"),
    pytest.param([STL_FILE_1, STL_FILE_3, STL_FILE_6], id="3_files"),
    pytest.param(FDM_STLS_FILES_TO_SLICE[:5], id="5_files"),
]


class TestPSFDMProjectExporter:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("stl_file", SINGLE_FILE_TEST_CASES)
    async def test_export_single_file(
        self, ps_fdm_project_exporter: PSFDMProjectExporter, stl_file: Path
    ) -> None:
        # given
        with TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / "output.3mf"

            # when
            result = await ps_fdm_project_exporter.export(
                stl_file, output_file_path=output_path
            )

            # then
            assert result.exists()
            assert result.suffix == ".3mf"
            assert result.stat().st_size > 0

    @pytest.mark.asyncio
    @pytest.mark.parametrize("files", MULTI_FILE_TEST_CASES)
    async def test_export_multiple_files(
        self,
        ps_fdm_project_exporter: PSFDMProjectExporter,
        files: list[Path],
    ) -> None:
        # given
        with TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / "multi_output.3mf"

            # when
            result = await ps_fdm_project_exporter.export(
                *files, output_file_path=output_path
            )

            # then
            assert result.exists()
            assert result.suffix == ".3mf"
            assert result.stat().st_size > 0

    @pytest.mark.asyncio
    async def test_export_raises_on_missing_output_dir(
        self, ps_fdm_project_exporter: PSFDMProjectExporter
    ) -> None:
        # given
        output_path = Path("/nonexistent/directory/output.3mf")

        # when / then
        with pytest.raises(FileNotFoundError):
            await ps_fdm_project_exporter.export(
                STL_FILE_1, output_file_path=output_path
            )

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "output_filename",
        [
            pytest.param("test.3mf", id="simple_name"),
            pytest.param("model_export.3mf", id="underscore_name"),
            pytest.param("export-2024.3mf", id="dash_name"),
        ],
    )
    async def test_export_with_different_output_names(
        self,
        ps_fdm_project_exporter: PSFDMProjectExporter,
        output_filename: str,
    ) -> None:
        # given
        with TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / output_filename

            # when
            result = await ps_fdm_project_exporter.export(
                STL_FILE_1, output_file_path=output_path
            )

            # then
            assert result.exists()
            assert result.name == output_filename


class TestPSSLAProjectExporter:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("stl_file", SINGLE_FILE_TEST_CASES)
    async def test_export_single_file(
        self, ps_sla_project_exporter: PSSLAProjectExporter, stl_file: Path
    ) -> None:
        # given
        with TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / "output.3mf"

            # when
            result = await ps_sla_project_exporter.export(
                stl_file, output_file_path=output_path
            )

            # then
            assert result.exists()
            assert result.suffix == ".3mf"
            assert result.stat().st_size > 0

    @pytest.mark.asyncio
    @pytest.mark.parametrize("files", MULTI_FILE_TEST_CASES)
    async def test_export_multiple_files(
        self,
        ps_sla_project_exporter: PSSLAProjectExporter,
        files: list[Path],
    ) -> None:
        # given
        with TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / "multi_output.3mf"

            # when
            result = await ps_sla_project_exporter.export(
                *files, output_file_path=output_path
            )

            # then
            assert result.exists()
            assert result.suffix == ".3mf"
            assert result.stat().st_size > 0

    @pytest.mark.asyncio
    async def test_export_raises_on_missing_output_dir(
        self, ps_sla_project_exporter: PSSLAProjectExporter
    ) -> None:
        # given
        output_path = Path("/nonexistent/directory/output.3mf")

        # when / then
        with pytest.raises(FileNotFoundError):
            await ps_sla_project_exporter.export(
                STL_FILE_1, output_file_path=output_path
            )


class TestOrcaSlicerProjectExporter:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("stl_file", SINGLE_FILE_TEST_CASES)
    async def test_export_single_file(
        self,
        orca_slicer_project_exporter: OrcaSlicerProjectExporter,
        stl_file: Path,
    ) -> None:
        # given
        with TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / "output.3mf"

            # when
            result = await orca_slicer_project_exporter.export(
                stl_file, output_file_path=output_path
            )

            # then
            assert result.exists()
            assert result.suffix == ".3mf"
            assert result.stat().st_size > 0

    @pytest.mark.asyncio
    @pytest.mark.parametrize("files", MULTI_FILE_TEST_CASES)
    async def test_export_multiple_files(
        self,
        orca_slicer_project_exporter: OrcaSlicerProjectExporter,
        files: list[Path],
    ) -> None:
        # given
        with TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / "multi_output.3mf"

            # when
            result = await orca_slicer_project_exporter.export(
                *files, output_file_path=output_path
            )

            # then
            assert result.exists()
            assert result.suffix == ".3mf"
            assert result.stat().st_size > 0

    @pytest.mark.asyncio
    async def test_export_raises_on_missing_output_dir(
        self, orca_slicer_project_exporter: OrcaSlicerProjectExporter
    ) -> None:
        # given
        output_path = Path("/nonexistent/directory/output.3mf")

        # when / then
        with pytest.raises(FileNotFoundError):
            await orca_slicer_project_exporter.export(
                STL_FILE_1, output_file_path=output_path
            )

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "output_filename",
        [
            pytest.param("test.3mf", id="simple_name"),
            pytest.param("model_export.3mf", id="underscore_name"),
            pytest.param("export-2024.3mf", id="dash_name"),
        ],
    )
    async def test_export_with_different_output_names(
        self,
        orca_slicer_project_exporter: OrcaSlicerProjectExporter,
        output_filename: str,
    ) -> None:
        # given
        with TemporaryDirectory() as tmp_dir:
            output_path = Path(tmp_dir) / output_filename

            # when
            result = await orca_slicer_project_exporter.export(
                STL_FILE_1, output_file_path=output_path
            )

            # then
            assert result.exists()
            assert result.name == output_filename
