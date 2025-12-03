import functools
from collections.abc import Callable
from typing import ParamSpec, TypeVar

from tempcache import TempCache

from slicer_engine.core.consts import ONE_DAY_IN_SECONDS

__all__ = ["cache_func"]

P = ParamSpec("P")
T = TypeVar("T")


def cache_func(func: Callable[P, T]) -> Callable[P, T]:  # noqa: UP047
    wrapper = TempCache(func.__name__, max_age=ONE_DAY_IN_SECONDS)

    @functools.wraps(func)
    def cached_func(*args, **kwargs):
        return wrapper.cache_result(func, *args, **kwargs)

    return cached_func
