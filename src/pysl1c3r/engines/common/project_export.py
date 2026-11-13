from pathlib import Path

__all__ = ["validate_project_output"]


def validate_project_output(files: tuple[Path, ...], output: Path) -> None:
    if output.exists() and any(
        file.exists() and output.samefile(file) for file in files
    ):
        raise ValueError("Project output must differ from every input file")
