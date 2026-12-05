from functools import lru_cache
from typing import NamedTuple

__all__ = ["reflect_paint", "validate_paint"]

Point = tuple[int, int]
Triangle = tuple[Point, Point, Point]
Permutation = tuple[int, int, int]


class PaintNode:
    def __init__(self) -> None:
        self.code = ""
        self.children: list[PaintNode] = []


class PaintMapping(NamedTuple):
    path: tuple[int, ...]
    source_child: int
    permutation: Permutation


class PaintPlan(NamedTuple):
    root_code: int
    nested_child: int | None
    nested_code: int | None
    mappings: tuple[PaintMapping, ...]


def validate_paint(value: str, max_state: int) -> None:
    if any(char not in "0123456789ABCDEF" for char in value):
        raise ValueError("Invalid 3MF paint encoding")
    codes = iter(reversed(value))
    pending = int(bool(value))
    while pending:
        digit = next(codes, None)
        if digit is None:
            raise ValueError("Incomplete 3MF paint encoding")
        code = int(digit, 16)
        split = code & 3
        pending -= 1
        if split:
            special_side = code >> 2
            if special_side == 3 or (split == 3 and special_side != 0):
                raise ValueError("Invalid 3MF paint subdivision")
            pending += split + 1
        else:
            state = code >> 2
            if state == 3:
                extra = next(codes, None)
                if extra is None:
                    raise ValueError("Incomplete 3MF paint encoding")
                state += int(extra, 16)
            if state > max_state:
                raise ValueError("Unsupported 3MF paint state")
    if next(codes, None) is not None:
        raise ValueError("Trailing 3MF paint encoding")


def split_triangle(triangle: Triangle, count: int, side: int) -> list[Triangle]:
    a, b, c = (triangle[(side + index) % 3] for index in range(3))
    ab = ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)
    bc = ((b[0] + c[0]) // 2, (b[1] + c[1]) // 2)
    ca = ((c[0] + a[0]) // 2, (c[1] + a[1]) // 2)
    if count == 1:
        return [(a, b, bc), (bc, c, a)]
    if count == 2:
        return [(a, ab, ca), (ab, b, ca), (b, c, ca)]
    return [(a, ab, ca), (ab, b, bc), (bc, c, ca), (ab, bc, ca)]


@lru_cache(maxsize=42)
def paint_plan(count: int, side: int, permutation: Permutation) -> PaintPlan:
    source: Triangle = ((4, 0), (0, 4), (0, 0))
    source_children = split_triangle(source, count, side)
    target: Triangle = (
        source[permutation[0]],
        source[permutation[1]],
        source[permutation[2]],
    )
    for target_side in range(1 if count == 3 else 3):
        root_count = 1 if count == 2 else count
        children = split_triangle(target, root_count, target_side)
        nested_options = (
            [
                (child, nested_side)
                for child in range(2)
                for nested_side in range(3)
            ]
            if count == 2
            else [(None, None)]
        )
        for nested_child, nested_side in nested_options:
            leaves: list[tuple[tuple[int, ...], Triangle]] = []
            for index, triangle in enumerate(children):
                if index == nested_child and nested_side is not None:
                    leaves.extend(
                        ((index, subindex), subtriangle)
                        for subindex, subtriangle in enumerate(
                            split_triangle(triangle, 1, nested_side)
                        )
                    )
                else:
                    leaves.append(((index,), triangle))
            if {frozenset(triangle) for _, triangle in leaves} != {
                frozenset(triangle) for triangle in source_children
            }:
                continue
            mappings = []
            for path, triangle in leaves:
                source_index = next(
                    index
                    for index, candidate in enumerate(source_children)
                    if set(candidate) == set(triangle)
                )
                source_triangle = source_children[source_index]
                mappings.append(
                    PaintMapping(
                        path,
                        source_index,
                        (
                            source_triangle.index(triangle[0]),
                            source_triangle.index(triangle[1]),
                            source_triangle.index(triangle[2]),
                        ),
                    )
                )
            return PaintPlan(
                root_count | (target_side << 2),
                nested_child,
                None if nested_side is None else 1 | (nested_side << 2),
                tuple(mappings),
            )
    raise ValueError("Cannot preserve reflected 3MF paint subdivision")


def decode_paint(value: str) -> PaintNode:
    digits = iter(reversed(value))
    source = PaintNode()
    pending = [source]
    while pending:
        node = pending.pop()
        node.code = next(digits)
        code = int(node.code, 16)
        count = code & 3
        if count:
            node.children = [PaintNode() for _ in range(count + 1)]
            pending.extend(node.children)
        elif code == 12:
            node.code += next(digits)
    return source


def reflect_paint(value: str) -> str:
    if not value:
        return value
    source = decode_paint(value)

    target = PaintNode()
    remaining: list[tuple[PaintNode, PaintNode, Permutation]] = [
        (source, target, (2, 1, 0))
    ]
    while remaining:
        original, output, permutation = remaining.pop()
        if not original.children:
            output.code = original.code
            continue
        code = int(original.code, 16)
        plan = paint_plan(code & 3, code >> 2, permutation)
        output.code = format(plan.root_code, "X")
        output.children = [PaintNode() for _ in range((plan.root_code & 3) + 1)]
        if plan.nested_child is not None and plan.nested_code is not None:
            nested = output.children[plan.nested_child]
            nested.code = format(plan.nested_code, "X")
            nested.children = [PaintNode(), PaintNode()]
        for mapping in plan.mappings:
            child = output.children[mapping.path[0]]
            if len(mapping.path) == 2:
                child = child.children[mapping.path[1]]
            remaining.append(
                (
                    original.children[mapping.source_child],
                    child,
                    mapping.permutation,
                )
            )

    serialized: list[str] = []
    pending = [target]
    while pending:
        node = pending.pop()
        serialized.extend(node.code)
        pending.extend(node.children)
    return "".join(reversed(serialized))
