import difflib
from collections.abc import Iterable

__all__ = ["found_the_bast_match", "match_ratio"]


def match_ratio(seq1: str, seq2: str) -> float:
    return difflib.SequenceMatcher(a=seq1, b=seq2).ratio()


def found_the_bast_match(
    s: str, list_of_strings: Iterable[str], *, min_ratio: float = 0.80
) -> str | None:
    best_match = None
    highest_ratio = 0.0
    for candidate in list_of_strings:
        ratio = match_ratio(s, candidate)
        if ratio > highest_ratio:
            highest_ratio = ratio
            best_match = candidate
    if highest_ratio >= min_ratio:
        return best_match
    return None
