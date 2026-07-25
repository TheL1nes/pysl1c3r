"""The README snippets and the examples must still work.

Nothing was checking them, so renaming an option model left both silently
broken: every OrcaSlicer snippet in the README imported classes that no longer
existed, and reading the file could not tell.
"""

import ast
import re
import runpy
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).parents[3]
README = REPOSITORY / "README.md"
EXAMPLES = REPOSITORY / "examples"

#: Snippets that document a failure and would raise if executed.
_SNIPPETS_THAT_MUST_ONLY_PARSE = (
    "OrcaSlicerProcessOptions(fuzzy_skin_point_dist",
)


def _python_snippets(markdown: str) -> list[str]:
    return re.findall(r"```python\n(.*?)```", markdown, re.DOTALL)


def _imports_of(snippet: str) -> str:
    return "\n".join(
        ast.unparse(node)
        for node in ast.parse(snippet).body
        if isinstance(node, ast.Import | ast.ImportFrom)
    )


@pytest.mark.skipif(not README.is_file(), reason="README.md not packaged")
class TestReadme:
    def test_snippets_were_found(self) -> None:
        # then
        assert len(_python_snippets(README.read_text())) > 5

    def test_every_snippet_parses(self) -> None:
        # when / then
        for snippet in _python_snippets(README.read_text()):
            ast.parse(snippet)

    def test_every_imported_name_exists(self) -> None:
        """The check that would have caught the broken option imports."""
        # given
        snippets = _python_snippets(README.read_text())

        # when / then
        for index, snippet in enumerate(snippets, start=1):
            imports = _imports_of(snippet)
            if not imports:
                continue
            try:
                exec(compile(imports, f"README snippet {index}", "exec"), {})
            except ImportError as error:
                pytest.fail(f"README snippet {index}: {error}")

    def test_option_snippets_run(self) -> None:
        """Snippets that need no slicer binary must actually execute."""
        # given
        runnable = [
            snippet
            for snippet in _python_snippets(README.read_text())
            if "get_orca_slicer_config" in snippet
            and not any(
                marker in snippet for marker in _SNIPPETS_THAT_MUST_ONLY_PARSE
            )
        ]

        # then
        assert runnable, "no runnable option snippet left to check"
        for index, snippet in enumerate(runnable, start=1):
            exec(compile(snippet, f"README runnable {index}", "exec"), {})


@pytest.mark.skipif(not EXAMPLES.is_dir(), reason="examples/ not packaged")
class TestExamples:
    def test_examples_were_found(self) -> None:
        # then
        assert sorted(p.name for p in EXAMPLES.glob("*.py"))

    @pytest.mark.parametrize(
        "example", sorted(EXAMPLES.glob("*.py")) if EXAMPLES.is_dir() else []
    )
    def test_example_imports_resolve(self, example: Path) -> None:
        # when / then
        exec(
            compile(_imports_of(example.read_text()), str(example), "exec"), {}
        )

    @pytest.mark.parametrize(
        "example",
        sorted(EXAMPLES.glob("*.py")) if EXAMPLES.is_dir() else [],
        ids=lambda path: path.stem,
    )
    def test_example_offers_a_synchronous_entry_point(
        self, example: Path
    ) -> None:
        """Callers without an event loop have to be able to use the library."""
        # when
        defined = {
            node.name
            for node in ast.parse(example.read_text()).body
            if isinstance(node, ast.FunctionDef)
        }

        # then
        assert any(name.endswith("_sync") for name in defined), (
            f"{example.name} shows no synchronous way to call this"
        )

    def test_the_offline_example_runs_end_to_end(self) -> None:
        """Run it exactly as a reader would, ``__main__`` block included."""
        # when / then
        runpy.run_path(
            str(EXAMPLES / "orca_slicer_options.py"), run_name="__main__"
        )
