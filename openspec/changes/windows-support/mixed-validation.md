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
