from typing import Annotated

from pydantic import BaseModel, BeforeValidator

__all__ = ["GithubReleaseAsset", "GithubReleaseInfo", "GithubReleases"]


class GithubReleaseAsset(BaseModel):
    name: str
    browser_download_url: str
    digest: Annotated[
        str | None,
        BeforeValidator(
            lambda x: x.split(":")[-1] if isinstance(x, str) else None
        ),
    ]


class GithubReleaseInfo(BaseModel):
    tag_name: str
    name: str
    draft: bool
    prerelease: bool
    assets: list[GithubReleaseAsset]


class GithubReleases(BaseModel):
    releases: list[GithubReleaseInfo]
