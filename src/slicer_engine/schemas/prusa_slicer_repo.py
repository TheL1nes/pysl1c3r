"""Re-export shim.

The GitHub release models moved down to ``core.schema.github`` so that
``utils`` (where the slicer resolver lives) can use them without importing
upward into ``schemas``. Imports from here keep working.
"""

from slicer_engine.core.schema.github import (
    GithubReleaseAsset,
    GithubReleaseInfo,
    GithubReleases,
)

__all__ = ["GithubReleaseAsset", "GithubReleaseInfo", "GithubReleases"]
