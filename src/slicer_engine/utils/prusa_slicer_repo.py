import json
import os
import stat
from hashlib import sha256
from pathlib import Path
from sys import platform
from urllib.request import urlopen

from slicer_engine.core import (
    DEFAULT_PRUSA_SLICER_PATH,
    DEFAULT_PRUSA_SLICER_REPO_LINK_FOR_LINUX,
    EXECUTABLE_PRUSA_SLICER_FILE_NAME,
    LATEST_PRUSA_SLICER_VERSION_FOR_LINUX,
    LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX,
    cache_func,
)
from slicer_engine.schemas import (
    GithubReleaseAsset,
    GithubReleaseInfo,
    GithubReleases,
)
from slicer_engine.utils.wget import download_url

__all__ = [
    "download_prusa_slicer_for_linux",
    "get_prusa_slicer",
]


def get_release_information_for_linux(
    *, version: str = LATEST_PRUSA_SLICER_VERSION_FOR_LINUX
) -> tuple[GithubReleaseInfo, GithubReleaseAsset]:
    with urlopen(
        DEFAULT_PRUSA_SLICER_REPO_LINK_FOR_LINUX, timeout=5
    ) as response:
        json_response = response.read()

    releases = GithubReleases(releases=json.loads(json_response))

    if version == LATEST_PRUSA_SLICER_VERSION_FOR_LINUX:
        release = releases.releases[0]
    else:
        try:
            release = next(x for x in releases.releases if x.name == version)
        except Exception as e:
            raise FileNotFoundError(
                f"Not found release version: {version}"
            ) from e
    try:
        return release, next(
            x for x in release.assets if x.name.endswith(".AppImage")
        )
    except Exception as e:
        raise FileNotFoundError(
            f"Not found release version: {version}. Available files: {release.assets}"
        ) from e


def check_if_executable_exists(
    *,
    dest: str = DEFAULT_PRUSA_SLICER_PATH,
    version: str = LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX,
    digest_sha256: str,
) -> str | None:
    file_path = os.path.join(
        dest,
        EXECUTABLE_PRUSA_SLICER_FILE_NAME.format_map({"version": version}),
    )
    if (
        os.path.exists(file_path)
        and digest_sha256 == sha256(open(file_path, "rb").read()).hexdigest()
    ):
        return file_path
    return None


def download_prusa_slicer_for_linux(
    *,
    version: str = LATEST_PRUSA_SLICER_VERSION_FOR_LINUX,
    dest: str = DEFAULT_PRUSA_SLICER_PATH,
) -> str:
    if platform != "linux" and platform != "linux2":
        raise Exception(
            f"The Prusa Slicer library does not support this system: {platform}"
        )
    release_information, release_asset_information = (
        get_release_information_for_linux(version=version)
    )
    version = release_information.name
    exists_file = check_if_executable_exists(
        dest=dest,
        version=version,
        digest_sha256=release_asset_information.digest or "",
    )
    if exists_file is None:
        os.makedirs(dest, exist_ok=True)
        tmp_suffix = ".tmp"
        path_to_file = os.path.join(
            dest,
            EXECUTABLE_PRUSA_SLICER_FILE_NAME.format_map({"version": version})
            + tmp_suffix,
        )
        download_url(
            str(release_asset_information.browser_download_url),
            path_to_file,
        )
        os.rename(path_to_file, path_to_file.removesuffix(tmp_suffix))
        path_to_file = path_to_file.removesuffix(tmp_suffix)
        os.chmod(
            path_to_file,
            os.stat(path_to_file).st_mode | stat.S_IXUSR,
        )
        return path_to_file
    return exists_file


@cache_func
def get_prusa_slicer(
    *,
    version: str = LATEST_TESTED_PRUSA_SLICER_VERSION_FOR_LINUX,
    dest: str = DEFAULT_PRUSA_SLICER_PATH,
):
    bundled = Path(
        dest, EXECUTABLE_PRUSA_SLICER_FILE_NAME.format(version=version)
    )
    if dest == DEFAULT_PRUSA_SLICER_PATH and bundled.is_file():
        return bundled
    path_to_ps = Path(
        download_prusa_slicer_for_linux(version=version, dest=dest)
    )
    if not path_to_ps.exists():
        raise FileNotFoundError(f"Not found PrusaSlicer: {path_to_ps}")
    return path_to_ps
