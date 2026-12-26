from functools import lru_cache
from typing import Annotated, Literal
from zipfile import ZipFile

from pydantic import AfterValidator, TypeAdapter

from .consts.core import PATH_TO_RESOURCES

__all__ = ["ORCA", "PRUSA", "CatalogPrinter", "preset", "registered"]

type Data = dict[str, str | list[str]]
type Engine = Literal["orca", "prusa"]


@lru_cache(maxsize=5)
def bundle(engine: Engine, vendor: str) -> dict[str, Data]:
    with ZipFile(PATH_TO_RESOURCES / f"{engine}.zip") as archive:
        return TypeAdapter(dict[str, Data]).validate_json(archive.read(vendor))


def index(engine: Engine) -> dict[str, dict[str, str]]:
    with ZipFile(PATH_TO_RESOURCES / f"{engine}.zip") as archive:
        return TypeAdapter(dict[str, dict[str, str]]).validate_json(
            archive.read("index")
        )


ORCA = index("orca")
PRUSA = index("prusa")


def registered(*kinds: dict[str, str]) -> AfterValidator:
    def validate(name: str) -> str:
        if not any(name in entries for entries in kinds):
            raise ValueError(f"Unknown profile {name!r}")
        return name

    return AfterValidator(validate)


type CatalogPrinter = Annotated[str, registered(ORCA["machine"])]


def preset(engine: Engine, vendor: str, kind: str, name: str) -> Data:
    key = f"{kind}:{name}"
    profiles = bundle(engine, vendor)
    if key not in profiles and engine == "orca" and kind == "filament":
        vendor = "OrcaFilamentLibrary"
        profiles = bundle(engine, vendor)
    if key not in profiles:
        raise ValueError(f"Unknown {vendor} {kind} profile: {name}")
    values = profiles[key].copy()
    parent = values.pop("inherits", "")
    includes = values.pop("include", [])
    if not isinstance(parent, str) or not isinstance(includes, list):
        raise ValueError(f"Invalid inheritance for {key}")
    result: Data = {}
    for part in parent.split(";"):
        if part.strip():
            result.update(preset(engine, vendor, kind, part.strip()))
    for part in includes:
        result.update(preset(engine, vendor, kind, part))
    result.update(values)
    return result
