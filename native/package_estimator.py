"""Install a native estimator and its shared libraries into an extracted AppImage."""

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

name, appdir_arg, binary_arg, source_arg = sys.argv[1:]
appdir, binary, source = map(Path, (appdir_arg, binary_arg, source_arg))
project = Path(__file__).resolve().parent.parent
extension = appdir / "estimate"
(extension / "bin").mkdir(parents=True)
(extension / "lib").mkdir()
docs = extension / "source"
docs.mkdir()
shutil.copy2(binary, extension / "bin/slicer-estimate")
subprocess.run(
    ["strip", "--strip-unneeded", extension / "bin/slicer-estimate"], check=True
)
(extension / "resources").symlink_to("../resources")

# Keep glibc and its loader together on the host; bundle the C++ dependency ABI.
system_libraries = re.compile(r"lib(c|m|mvec|dl|pthread|rt|resolv|util)\.so\.")
dependencies = subprocess.check_output(["ldd", binary], text=True)
if "not found" in dependencies:
    raise SystemExit(dependencies)
libraries = {}
for soname, path in re.findall(
    r"^\s*(\S+) => (/\S+)", dependencies, re.MULTILINE
):
    if system_libraries.match(soname):
        continue
    shutil.copy2(path, extension / "lib" / soname)
    libraries[soname] = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    package = subprocess.run(
        ["dpkg-query", "-S", str(Path(path).resolve())],
        capture_output=True,
        text=True,
    )
    if package.returncode == 0:
        package_name = package.stdout.split(":", 1)[0]
        copyright_file = Path("/usr/share/doc") / package_name / "copyright"
        if copyright_file.exists():
            shutil.copy2(copyright_file, docs / f"{package_name}.copyright")

patch = project / "native" / f"{name}-estimate.patch"
for path in (
    patch,
    project / "scripts/build_native_estimators.sh",
    project / "scripts/build_estimate_appimage.sh",
):
    shutil.copy2(path, docs / path.name)
license_file = source / ("LICENSE" if name == "prusa" else "LICENSE.txt")
for path in (
    project / "native/Dockerfile.estimators",
    Path(__file__),
    license_file,
):
    shutil.copy2(path, docs / path.name)
shutil.copytree(project / "native/cmake", docs / "cmake")
revision = subprocess.check_output(
    [
        "git",
        "-c",
        f"safe.directory={source}",
        "-C",
        source,
        "rev-parse",
        "HEAD",
    ],
    text=True,
).strip()
(docs / "build.json").write_text(
    json.dumps(
        {
            "source_revision": revision,
            "source_url": f"https://github.com/{'prusa3d/PrusaSlicer' if name == 'prusa' else 'SoftFever/OrcaSlicer'}/tree/{revision}",
            "patch_sha256": hashlib.sha256(patch.read_bytes()).hexdigest(),
            "minimum_glibc": "2.39",
            "shared_libraries_sha256": libraries,
        },
        indent=2,
    )
    + "\n"
)

(appdir / "AppRun").rename(appdir / "AppRun.original")
normal_entry = "bin/prusa-slicer" if name == "prusa" else "AppRun.original"
(appdir / "AppRun").write_text(f"""#!/bin/sh
set -eu
APPDIR="${{APPDIR:-$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)}}"
for arg do
    if [ "$arg" = --estimate ]; then
        export LD_LIBRARY_PATH="$APPDIR/estimate/lib${{LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}}"
        export LC_ALL=C
        exec "$APPDIR/estimate/bin/slicer-estimate" "$@"
    fi
done
exec "$APPDIR/{normal_entry}" "$@"
""")
(appdir / "AppRun").chmod(0o755)
