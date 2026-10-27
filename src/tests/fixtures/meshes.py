import struct


def box_triangles(
    lower: tuple[float, float, float],
    upper: tuple[float, float, float],
    *,
    inward: bool = False,
) -> bytes:
    x0, y0, z0 = lower
    x1, y1, z1 = upper
    vertices = [
        (x0, y0, z0),
        (x1, y0, z0),
        (x1, y1, z0),
        (x0, y1, z0),
        (x0, y0, z1),
        (x1, y0, z1),
        (x1, y1, z1),
        (x0, y1, z1),
    ]
    faces = [
        (0, 2, 1),
        (0, 3, 2),
        (4, 5, 6),
        (4, 6, 7),
        (0, 1, 5),
        (0, 5, 4),
        (1, 2, 6),
        (1, 6, 5),
        (2, 3, 7),
        (2, 7, 6),
        (3, 0, 4),
        (3, 4, 7),
    ]
    return b"".join(
        struct.pack(
            "<12fH",
            0,
            0,
            0,
            *[c for i in (face[::-1] if inward else face) for c in vertices[i]],
            0,
        )
        for face in faces
    )
