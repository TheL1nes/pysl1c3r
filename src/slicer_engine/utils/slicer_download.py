import hashlib
import json
import os
import stat
from pathlib import Path
from urllib.request import urlopen
from uuid import uuid4

from slicer_engine.core import (
    KNOWN_SLICER_SHA256,
    SLICER_SPECS,
    GithubReleaseAsset,
    GithubReleaseInfo,
    GithubReleases,
    OSFamilyEnum,
    SlicerKindEnum,
    cache_func,
)

from .wget import download_url

__all__ = ["download_slicer"]

_LATEST = "latest"


def _file_sha256(path: Path | str) -> str:
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _select_release(
    releases: list[GithubReleaseInfo], version: str
) -> GithubReleaseInfo:
    if not releases:
        raise FileNotFoundError("No releases published for this slicer.")
    if version in (_LATEST, ""):
        # OrcaSlicer's newest release is the rolling "nightly-builds"
        # prerelease, which carries no pinned checksum.
        stable = [r for r in releases if not r.draft and not r.prerelease]
        if not stable:
            raise FileNotFoundError("No stable release published.")
        return stable[0]
    for release in releases:
        if version in (release.tag_name, release.name):
            return release
    available = ", ".join(sorted({r.tag_name for r in releases}))
    raise FileNotFoundError(
        f"Not found release version: {version}. Available: {available}"
    )


@cache_func
def _get_slicer_release_asset(
    kind: SlicerKindEnum, *, version: str
) -> tuple[GithubReleaseInfo, GithubReleaseAsset]:
    spec = SLICER_SPECS.get((kind, OSFamilyEnum.LINUX))
    if spec is None or spec.releases_api_url is None:
        raise FileNotFoundError(
            f"No download source is configured for {kind.value}."
        )

    with urlopen(spec.releases_api_url, timeout=15) as response:
        payload = json.loads(response.read())

    release = _select_release(
        GithubReleases(releases=payload).releases, version
    )
    try:
        asset = next(x for x in release.assets if x.name.endswith(".AppImage"))
    except StopIteration as exc:
        raise FileNotFoundError(
            f"Release {release.tag_name} of {kind.value} has no .AppImage "
            f"asset. Available: {[a.name for a in release.assets]}"
        ) from exc
    return release, asset


def _expected_digest(
    kind: SlicerKindEnum, version: str, asset: GithubReleaseAsset
) -> tuple[str | None, str]:
    if pinned := KNOWN_SLICER_SHA256.get((kind, version)):
        return pinned, "pinned in slicer_engine.core.consts.slicers"
    return asset.digest, "reported by the GitHub API"


def download_slicer(
    kind: SlicerKindEnum, *, version: str, dest: Path | str
) -> Path:
    spec = SLICER_SPECS.get((kind, OSFamilyEnum.LINUX))
    if spec is None or spec.download_asset_template is None:
        raise FileNotFoundError(
            f"No download source is configured for {kind.value}."
        )

    release, asset = _get_slicer_release_asset(kind, version=version)
    resolved_version = version if version != _LATEST else release.tag_name
    filename = spec.download_asset_template.format(version=resolved_version)

    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    final_path = dest / filename

    expected, digest_source = _expected_digest(kind, resolved_version, asset)
    if (
        final_path.is_file()
        and expected
        and _file_sha256(final_path) == expected
    ):
        return final_path

    tmp_path = dest / f"{filename}.{os.getpid()}.{uuid4().hex}.tmp"
    try:
        download_url(str(asset.browser_download_url), str(tmp_path))
        if expected:
            actual = _file_sha256(tmp_path)
            if actual != expected:
                raise OSError(
                    f"Checksum mismatch for {filename}: expected {expected} "
                    f"({digest_source}), got {actual}. Refusing to use it."
                )
        if os.name != "nt":
            mode = os.stat(tmp_path).st_mode
            os.chmod(
                tmp_path,
                mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH,
            )
        os.replace(tmp_path, final_path)
    finally:
        tmp_path.unlink(missing_ok=True)

    if expected:
        final_path.with_suffix(final_path.suffix + ".sha256").write_text(
            f"{expected}  {filename}\n", encoding="utf-8"
        )
    return final_path
