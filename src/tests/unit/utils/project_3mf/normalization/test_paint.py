from fractions import Fraction
from random import Random

import pytest

from slicer_engine.utils.project_3mf.normalization.paint import (
    paint_plan,
    reflect_paint,
    validate_paint,
)

__all__: list[str] = []

Point = tuple[Fraction, Fraction]
Triangle = tuple[Point, Point, Point]


def paint_regions(
    value: str, triangle: Triangle
) -> list[tuple[tuple[Point, ...], int]]:
    digits = iter(reversed(value))
    pending = [triangle]
    regions = []
    while pending:
        current = pending.pop()
        code = int(next(digits), 16)
        count = code & 3
        if not count:
            state = code >> 2
            if state == 3:
                state += int(next(digits), 16)
            regions.append((tuple(sorted(current)), state))
            continue
        side = code >> 2
        a, b, c = (current[(side + i) % 3] for i in range(3))
        ab = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        bc = ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)
        ca = ((c[0] + a[0]) / 2, (c[1] + a[1]) / 2)
        if count == 1:
            pending.extend([(a, b, bc), (bc, c, a)])
        elif count == 2:
            pending.extend([(a, ab, ca), (ab, b, ca), (b, c, ca)])
        else:
            pending.extend(
                [(a, ab, ca), (ab, b, bc), (bc, c, ca), (ab, bc, ca)]
            )
    assert next(digits, None) is None
    return sorted(regions)


def generate_paint(random: Random, depth: int) -> str:
    if depth == 0 or random.random() < 0.32:
        state = random.randrange(16)
        return (
            format(state << 2, "X")
            if state < 3
            else format(state - 3, "X") + "C"
        )
    count = random.randrange(1, 4)
    side = 0 if count == 3 else random.randrange(3)
    return "".join(
        generate_paint(random, depth - 1) for _ in range(count + 1)
    ) + format((side << 2) | count, "X")


def test_reflected_paint_preserves_each_colored_region():
    random = Random(478)
    source: Triangle = (
        (Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(1)),
        (Fraction(0), Fraction(0)),
    )
    target: Triangle = (source[2], source[1], source[0])
    assert reflect_paint("") == ""
    for _ in range(300):
        paint = generate_paint(random, 5)
        reflected = reflect_paint(paint)
        validate_paint(reflected, 15)
        assert paint_regions(paint, source) == paint_regions(reflected, target)


@pytest.mark.parametrize(
    ("paint", "expected"),
    [
        (
            "481",
            [(1, ((1, 0), (0, 1), (0, 0.5))), (2, ((0, 0.5), (0, 0), (1, 0)))],
        ),
        (
            "0482",
            [
                (0, ((1, 0), (0.5, 0.5), (0.5, 0))),
                (1, ((0.5, 0.5), (0, 1), (0.5, 0))),
                (2, ((0, 1), (0, 0), (0.5, 0))),
            ],
        ),
        (
            "0480C3",
            [
                (0, ((1, 0), (0.5, 0.5), (0.5, 0))),
                (1, ((0.5, 0.5), (0, 1), (0, 0.5))),
                (2, ((0, 0.5), (0, 0), (0.5, 0))),
                (3, ((0.5, 0.5), (0, 0.5), (0.5, 0))),
            ],
        ),
    ],
)
def test_reflected_paint_matches_prusa_regions(
    paint: str, expected: list[tuple[int, tuple[tuple[float, float], ...]]]
):
    # given: regions decoded by PrusaSlicer for the original triangle
    target: Triangle = (
        (Fraction(0), Fraction(0)),
        (Fraction(0), Fraction(1)),
        (Fraction(1), Fraction(0)),
    )
    # when
    reflected = reflect_paint(paint)
    # then
    assert paint_regions(reflected, target) == sorted(
        (tuple(sorted(points)), state) for state, points in expected
    )


def test_paint_plan_rejects_degenerate_vertex_mapping():
    with pytest.raises(ValueError, match="Cannot preserve reflected"):
        paint_plan(1, 0, (0, 0, 0))


@pytest.mark.parametrize("value", ["G", "1", "C", "00", "F", "DC"])
def test_invalid_paint_is_rejected(value: str):
    with pytest.raises(ValueError):
        validate_paint(value, 2)
