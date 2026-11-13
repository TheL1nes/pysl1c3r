import argparse
import sys
from pathlib import Path

import uvtools_aot_probe

__all__: list[str] = []

parser = argparse.ArgumentParser()
parser.add_argument("library", type=Path)
parser.add_argument("archive", type=Path)
args = parser.parse_args()
try:
    layers, seconds, milliliters = uvtools_aot_probe.metadata(
        str(args.library.resolve(strict=True)),
        str(args.archive.resolve(strict=True)),
    )
except RuntimeError as error:
    sys.stderr.write(f"Native AOT archive read failed: {error}\n")
    raise SystemExit(1) from error
sys.stdout.write(
    f"layers={layers} seconds={seconds} milliliters={milliliters}\n"
)
