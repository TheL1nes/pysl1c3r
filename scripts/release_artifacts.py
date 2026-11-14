import argparse
import hashlib
import os
import urllib.parse
import urllib.request
from pathlib import Path

__all__: list[str] = []


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("upload", "download"))
    parser.add_argument("manifest", type=Path)
    parser.add_argument("paths", type=Path, nargs="+")
    args = parser.parse_args()
    base = (
        f"{os.environ['CI_API_V4_URL']}/projects/{os.environ['CI_PROJECT_ID']}"
        f"/packages/generic/pysl1c3r-release/{os.environ['CI_PIPELINE_ID']}"
    )
    headers = {"JOB-TOKEN": os.environ["CI_JOB_TOKEN"]}
    if args.action == "upload":
        names = []
        for path in args.paths:
            name = path.name
            data = path.read_bytes()
            request = urllib.request.Request(
                f"{base}/{urllib.parse.quote(name)}",
                data=data,
                headers=headers,
                method="PUT",
            )
            with urllib.request.urlopen(request, timeout=180):
                pass
            names.append(f"{hashlib.sha256(data).hexdigest()} {name}")
        args.manifest.write_text("\n".join(names) + "\n")
    else:
        if len(args.paths) != 1:
            parser.error("download requires one output directory")
        output = args.paths[0]
        output.mkdir(parents=True, exist_ok=True)
        for entry in args.manifest.read_text().splitlines():
            checksum, name = entry.split(" ", 1)
            if Path(name).name != name:
                raise ValueError("Invalid distribution filename")
            request = urllib.request.Request(
                f"{base}/{urllib.parse.quote(name)}", headers=headers
            )
            with urllib.request.urlopen(request, timeout=180) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != checksum:
                raise ValueError(f"Distribution checksum mismatch: {name}")
            (output / name).write_bytes(data)


if __name__ == "__main__":
    main()
