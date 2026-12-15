# Mixed backend validation

GitLab job [30199](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/30199)
ran Windows Python 3.12.10 under Wine 9.0 on Linux x86-64 with
`LC_ALL=C.UTF-8`. It used the Prusa binding from job 29399, the Orca wheel
from job 30173, and the Dragonfruit wheel from job 30196.

The test used all three bindings in one process, checked Unicode STL paths,
Unicode STEP paths for Prusa and Orca, and successful reads after missing-file
errors. It also ran the existing Prusa and Orca estimate, slice, export and STEP tests
and the Dragonfruit estimate test in the same process, twice with different
import orders. Both runs passed.
These are Wine results; they do not establish native Windows support.

In [job 30412](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/30412),
Wine did not expose a dangling symbolic link through Python's `is_symlink()`
or `lstat()`. The wrapper could therefore not detect it and replaced the
link itself without creating its missing target. The dangling-link rejection
test is skipped only when the runtime cannot observe the link; this result
does not establish native Windows behavior.

The broader integration suite in
[job 30413](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/30413) ran
against the wheel from before the Unicode export fix: 237 tests passed, 14
were skipped, and Orca's Unicode STEP-to-3MF export failed. The corrected
native build was subsequently tested in
[job 30475](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/30475).
Its dependency inspection completed and the installed wheel passed 471 tests,
with 14 skipped, using Windows Python under Wine. The Unicode export regression
also passed in [job 30480](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/30480).

The 1.0.0rc3 tag's [Windows job 30827](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/30827)
passed 471 tests with 14 skipped on Linux x86-64 using Wine 9.0 and Windows
Python 3.12.10. Its `pysl1c3r-1.0.0rc3-cp312-cp312-win_amd64.whl` has
SHA-256 `9d6f6dc43ed41d108544a978628da74b9bb44c503b267a4cad90f2ed8289eaae`.
After publication, [job 30832](https://gitlab.3dcra.eu/l1nes/slicer-engine/-/jobs/30832)
downloaded the wheel from Nexus, confirmed the same SHA-256, installed it
directly from Nexus under Wine, and passed 471 tests with 14 skipped on Linux
x86-64 using Wine 9.0 and Windows Python 3.12.10.
