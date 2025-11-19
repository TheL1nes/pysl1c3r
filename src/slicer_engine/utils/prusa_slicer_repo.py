import json
import os
import stat
from hashlib import sha256
from sys import platform
from urllib.request import urlopen

from slicer_engine.core import (
    DEFAULT_PRUSA_SLICER_PATH,
    DEFAULT_PRUSA_SLICER_REPO_LINK_FOR_LINUX,
    EXECUTABLE_PRUSA_SLICER_FILE_NAME,
    LATEST_PRUSA_SLICER_VERSION_FOR_LINUX,
)
from slicer_engine.schemas import (
    GithubReleaseAsset,
    GithubReleaseInfo,
    GithubReleases,
)
from slicer_engine.utils.wget import download_url

__all__ = ["check_if_executable_exists", "download_prusa_slicer_for_linux"]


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
    version: str = LATEST_PRUSA_SLICER_VERSION_FOR_LINUX,
    digest_sha256: str,
) -> bool:
    file_path = os.path.join(
        dest,
        EXECUTABLE_PRUSA_SLICER_FILE_NAME.format_map({"version": version}),
    )
    if (
        os.path.exists(file_path)
        and digest_sha256 == sha256(open(file_path, "rb").read()).hexdigest()
    ):
        return True
    return False


def download_prusa_slicer_for_linux(
    *,
    version: str = LATEST_PRUSA_SLICER_VERSION_FOR_LINUX,
    dest: str = DEFAULT_PRUSA_SLICER_PATH,
) -> None:
    if platform != "linux" and platform != "linux2":
        raise Exception(
            f"The Prusa Slicer library does not support this system: {platform}"
        )
    release_information, release_asset_information = (
        get_release_information_for_linux(version=version)
    )
    version = release_information.name
    if not check_if_executable_exists(
        dest=dest,
        version=version,
        digest_sha256=release_asset_information.digest,
    ):
        os.makedirs(dest, exist_ok=True)
        path_to_file = os.path.join(
            dest,
            EXECUTABLE_PRUSA_SLICER_FILE_NAME.format_map({"version": version}),
        )
        download_url(
            str(release_asset_information.browser_download_url),
            path_to_file,
        )
        os.chmod(path_to_file, os.stat(path_to_file).st_mode | stat.S_IXUSR)
    return
