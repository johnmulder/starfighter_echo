"""Original hunter and beacon models. Run from the repository root with the art group."""

from math import cos, hypot, sin, tau

from models import GOLD, INK, IRON, IVORY, SILVER, STEEL, Color, Model, Point, Vertex, inset

# The hunter uses dark mirrored facets and hot arcs of violet plasma.
NIGHT = (41, 27, 76, 0)
IRIS = (111, 61, 186, 0)
LILAC = (174, 151, 234, 0)
PLASMA = (201, 86, 255, 1)
ROSE = (255, 50, 122, 1)
# Solar enamel over an exposed brass and bronze skeleton.
BRONZE = (119, 65, 29, 0)
BRASS = (237, 156, 48, 0)
PEARL = (239, 233, 200, 0)
SUN = (255, 239, 164, 1)


def joint(m: Model, x: int, y: int, trim: Color, light: Color) -> None:
    """Raised rotating bearing on the inner end of each articulating arm."""
    m.disc(x, y, 23, 25, INK, 2, 16)
    m.band(x, y, 17, 22, 27, SILVER, 16, 0.08, 0.8)
    m.disc(x, y, 17, 28, trim, 1.2, 8)
    m.band(x, y, 11, 14, 29, INK, 12, 0.12)
    m.disc(x, y, 8, 30, INK, 0.9)
    m.disc(x, y, 5, 31, light)


def relay(m: Model, trim: Color, light: Color, lobes: int) -> None:
    x, y = 417, 39
    m.disc(x, y, 52, 18, INK, 1, lobes * 2)
    m.band(x, y, 41, 51, 20, trim, lobes * 2, 0.06, 1.2)
    m.band(x, y, 45, 54, 22, SILVER, lobes, 0.57, 1, 0.5)
    m.band(x, y, 43, 46, 23, light, lobes * 2, 0.27, 0.2)
    m.band(x, y, 36, 41, 24, STEEL, 32, 0.19, 0.7)
    m.disc(x, y, 36, 20, INK, 1)
    m.band(x, y, 16, 33, 21, IRON, 16, 0.06, 0.7)
    m.band(x, y, 14, 22, 22, trim, 8, 0.1, 0.8)
    m.band(x, y, 8, 13, 23, SILVER, 8, 0.11, 0.6)
    m.disc(x, y, 6, 24, light, 0.5, 8)


def ridge(
    m: Model,
    spine: list[tuple[float, float, float]],
    z: float,
    plate: Color,
    trim: Color,
    light: Color,
) -> None:
    """Sweep a cut-metal profile along a curved, tapering spar. Widths are half spans."""
    # Offset across each cross section, height over the keel, material of the next face.
    profile = (
        (-1, 0, STEEL),
        (-0.88, 0.21, plate),
        (-0.28, 0.32, trim),
        (-0.19, 0.36, light),
        (-0.1, 0.36, INK),
        (0, 0.4, plate),
        (0.78, 0.18, trim),
        (0.9, 0.13, SILVER),
        (1, 0, INK),
    )
    previous: list[Vertex] = []
    for i, (x, y, width) in enumerate(spine):
        x0, y0, _ = spine[max(i - 1, 0)]
        x1, y1, _ = spine[min(i + 1, len(spine) - 1)]
        length = hypot(x1 - x0, y1 - y0)
        nx, ny = (y0 - y1) / length, (x1 - x0) / length
        section = [
            m.project(x + nx * f * width, y + ny * f * width, z + height * width)
            for f, height, _ in profile
        ]
        if i:
            for j, (_, _, color) in enumerate(profile[:-1]):
                a, b = previous[j : j + 2]
                c, d = section[j : j + 2]
                m.face([a, b, c], color)
                m.face([b, d, c], color)
        previous = section


def hunter_arm(m: Model) -> None:
    # The two plasma-edged scythes sweep up and away from the stranded relay pods.
    ridge(
        m,
        [
            (278, -12, 21),
            (331, -39, 30),
            (406, -36, 21),
            (462, -20, 25),
            (511, 12, 21),
            (542, 58, 13),
            (564, 122, 1),
        ],
        2,
        IRIS,
        LILAC,
        PLASMA,
    )
    m.slab([(276, -21), (322, -70), (435, -56), (345, -50), (306, -15)], 13, NIGHT, 2.1)
    m.slab([(296, -29), (324, -65), (401, -59), (340, -53)], 16, LILAC, 1.4, (-0.035, 0))
    m.slab([(310, -32), (344, -53), (383, -54), (416, -38), (366, -32), (319, -14)], 15, NIGHT, 2.6)
    for i in range(6):
        x = 316 + i * 11
        y = -27 - i * 2
        m.slab([(x, y), (x + 14, y - 11), (x + 22, y - 11), (x + 6, y)], 16, IRIS, 0.6)
        m.slab([(x + 1, y + 1), (x + 7, y - 4), (x + 11, y - 4), (x + 5, y + 1)], 17, PLASMA, 0)
    # Thin undercut and overlapping knife edge.
    ridge(
        m,
        [(380, -30, 9), (446, -17, 10), (493, 12, 11), (522, 55, 6), (532, 99, 1)],
        14,
        NIGHT,
        IRIS,
        ROSE,
    )
    m.slab([(424, -56), (493, -39), (532, 3), (501, -14), (455, -36)], 20, LILAC, 1.6)
    m.slab([(438, -49), (493, -35), (515, -10), (493, -23)], 22, NIGHT, 0.8)
    m.slab([(453, -44), (472, -40), (488, -33), (470, -38)], 23, ROSE, 0)
    for i in range(3):
        x, y = 386 + i * 26, -45 + 5 * i
        m.slab([(x, y), (x + 10, y + 1), (x + 34, y + 20), (x + 14, y + 15)], 20, STEEL, 1)
        m.slab([(x + 4, y + 2), (x + 8, y + 3), (x + 14, y + 9)], 21, PLASMA, 0)
    for i in range(5):
        x, y = 480 + 11 * i, -12 + 8 * i + i * i
        m.slab([(x, y), (x + 7, y + 4), (x + 11, y + 16), (x + 6, y + 12)], 21, NIGHT, 0.4)
        m.slab([(x + 3, y + 3), (x + 6, y + 5), (x + 10, y + 12)], 22, LILAC, 0)
    joint(m, 290, -16, IRIS, PLASMA)


def hunter_wing(m: Model) -> None:
    y: float
    # A skeletal fork leaves a window between the upper blade and the relay mount.
    m.slab(
        [
            (89, -24),
            (232, -55),
            (293, -40),
            (321, 3),
            (398, 12),
            (396, 52),
            (287, 31),
            (238, 11),
            (178, 54),
            (95, 39),
        ],
        0,
        INK,
        3,
    )
    m.machinery(210, -40, 88, 56, 2)
    m.machinery(310, 13, 75, 20, 2)
    for i in range(3):
        y = 6 + i * 8
        m.slab(
            [(278, y), (391, y + 16), (391, y + 22), (278, y + 6)], 5, (STEEL, IRIS, NIGHT)[i], 1.25
        )
    for i in range(6):
        x, y = 304 + 12 * i, 8 + 1.7 * i
        m.slab(
            [(x, y), (x + 7, y + 1), (x - 5, y + 26), (x - 12, y + 25)],
            7,
            SILVER if i in (0, 5) else STEEL,
            1,
        )
    m.slab([(247, 13), (299, 33), (373, 40), (398, 62), (365, 57), (297, 43)], 8, IRIS, 1.2)
    m.slab([(285, 33), (366, 45), (375, 51), (311, 41)], 9, PLASMA, 0)
    # Three short prongs point down-range behind the moving blade.
    for i in range(3):
        x, y = 140 + 42 * i, -10 - 10 * i
        ridge(
            m,
            [(x, y, 24), (x + 50, y + 38, 25), (x + 94, y + 78, 12), (x + 111, y + 114, 1)],
            7 - i,
            NIGHT,
            LILAC,
            PLASMA,
        )
        m.slab(
            [(x + 30, y + 30), (x + 54, y + 37), (x + 98, y + 89), (x + 63, y + 68)],
            15 - i,
            IRIS,
            1.1,
        )
        m.slab([(x + 58, y + 46), (x + 80, y + 74), (x + 68, y + 64)], 16 - i, NIGHT, 0.55)
        for j in range(3):
            u, v = x + 48 + j * 6, y + 39 + j * 6
            m.slab([(u, v), (u + 3, v + 4), (u + 1, v + 9), (u - 3, v + 4)], 17 - i, INK, 0.5)
            m.disc(u, v + 4, 1.1, 18 - i, PLASMA, 0.1, 6)
    ridge(
        m, [(112, -7, 32), (176, -39, 28), (232, -48, 25), (306, -15, 14)], 13, IRIS, NIGHT, PLASMA
    )
    for i in range(6):
        x, y = 147 + i * 18, -46 - 1.5 * i
        m.slab([(x, y), (x + 13, y - 2), (x + 34, y + 15), (x + 11, y + 6)], 23, LILAC, 0.8)
        m.slab([(x + 9, y + 22), (x + 32, y + 31), (x + 19, y + 28)], 24, ROSE, 0)
    m.disc(290, -16, 30, 18, NIGHT, 2, 12)
    m.band(290, -16, 23, 29, 20, LILAC, 12, 0.13, 0.7)
    for i in range(3):
        x = 354 + 22 * i
        m.slab(
            [(x, 34), (x + 28, 35), (x + 42, 75), (x + 31, 99 + 12 * i), (x + 13, 53)], 11, IRIS, 2
        )
    relay(m, IRIS, PLASMA, 6)


def hunter_body(m: Model) -> None:
    for m.side in (-1, 1):
        m.slab(
            [(0, -87), (73, -65), (158, -74), (175, -14), (105, 33), (70, 54), (26, 103), (0, 103)],
            0,
            INK,
            3,
        )
        m.machinery(0, -61, 126, 80, 2)
        m.machinery(0, 8, 62, 65, 2)
        m.slab([(0, -86), (90, -67), (75, -43), (0, -67)], 6, IRIS, 2)
        m.slab([(0, -81), (75, -68), (40, -68), (0, -76)], 7, PLASMA, 0)
        for i in range(7):
            x = 4 + 10 * i
            y = -68 + 2 * i
            m.box(x, y, 6, 13, 8, STEEL, 1)
            m.box(x + 1, y, 3, 6, 9, PLASMA, 0)
        ridge(m, [(45, 2, 13), (64, 28, 17), (40, 71, 11), (23, 109, 1)], 7, IRIS, NIGHT, PLASMA)
        ridge(
            m,
            [(84, -67, 22), (125, -53, 33), (142, -5, 20), (111, 66, 15), (76, 110, 1)],
            8,
            NIGHT,
            LILAC,
            PLASMA,
        )
        m.slab([(86, -50), (176, -86), (152, -49), (115, 21), (91, 68), (108, -16)], 24, IRIS, 2.5)
        m.slab([(104, -44), (168, -78), (137, -45), (122, -9)], 27, LILAC, 1.3)
        m.slab([(116, -43), (155, -67), (133, -46), (123, -23)], 28, NIGHT, 1.2)
        m.slab([(122, -41), (142, -57), (132, -45), (124, -30)], 29, IRIS, 0.5)
        for j in range(4):
            m.box(123 + j * 4, -43 - j * 3, 2, 2, 30, PLASMA, 0)
        m.band(120, -1, 14, 23, 22, IRIS, 16, 0.2, 0.6)
        m.slab([(93, -51), (101, -57), (125, -36), (108, 19), (79, 56), (100, -11)], 28, NIGHT, 2)
        m.slab([(80, -24), (102, -12), (87, 14), (65, 25), (61, 8)], 29, INK, 1.8)
        m.slab([(63, 3), (107, -12), (90, 4), (67, 11)], 30, ROSE, 0.6)
        m.slab([(65, 4), (99, -7), (73, 5)], 31, IVORY, 0)
        for i in range(5):
            x, y = 104 + i * 5, 44 - i * 8
            m.slab([(x, y), (x + 9, y - 6), (x + 2, y + 7)], 30, LILAC, 0.5)
    m.disc(0, 0, 64, 24, INK, 3, 12)
    m.band(0, 0, 48, 62, 26, IRIS, 12, 0.08, 1.9)
    m.band(0, 0, 50, 57, 28, LILAC, 24, 0.18, 1)
    m.band(0, 0, 46, 49, 29, PLASMA, 24, 0.1, 0.2)
    m.band(0, 0, 38, 45, 29, IRON, 24, 0.07, 0.85)


def pinion(m: Model, start: Point, tip: Point, width: float, z: float, color: Color) -> None:
    """A fluted solar collector with a recessed gold channel and a split ceramic tip."""
    x, y = start
    dx, dy = tip[0] - x, tip[1] - y
    scale = width / hypot(dx, dy)

    def pt(u: float, v: float) -> Point:
        return (x + u * dx - v * scale * dy, y + u * dy + v * scale * dx)

    outline = [
        pt(0, -0.45),
        pt(0.18, -0.86),
        pt(0.64, -1),
        pt(1, 0),
        pt(0.74, 0.75),
        pt(0.23, 1),
        pt(0, 0.36),
    ]
    m.slab(outline, z, BRONZE, 2)
    m.slab(inset(outline, 1.3), z + 1, BRASS, 1.3)
    m.slab(
        [
            pt(0.08, -0.39),
            pt(0.24, -0.68),
            pt(0.64, -0.82),
            pt(0.92, -0.1),
            pt(0.53, -0.18),
            pt(0.25, 0.6),
            pt(0.08, 0.38),
        ],
        z + 3,
        color,
        1.1,
    )
    m.slab([pt(0.24, 0.68), pt(0.57, -0.12), pt(0.88, 0.02), pt(0.68, 0.52)], z + 2, IVORY, 0.8)
    m.slab(
        [pt(0.10, -0.04), pt(0.29, -0.29), pt(0.59, -0.57), pt(0.38, -0.1), pt(0.23, 0.27)],
        z + 4,
        BRONZE,
        0.45,
    )
    m.slab([pt(0.12, -0.03), pt(0.54, -0.49), pt(0.20, 0.09)], z + 5, SUN, 0)
    for i in range(3):
        u = 0.38 + 0.055 * i
        m.slab(
            [pt(u, 0.62), pt(u + 0.06, 0.23), pt(u + 0.077, 0.22), pt(u + 0.024, 0.61)],
            z + 5,
            BRONZE,
            0.22,
        )


def beacon_arm(m: Model) -> None:
    # Four rays slide above the fixed arc of the collector. The hub stays on the axle.
    for i in range(4):
        tip = (283 + 24 * i, -64 - i + 9 * i * i)
        pinion(m, (210, 17), tip, 12 + 1.5 * i, 4 + i * 4, PEARL if i % 2 else IVORY)
    joint(m, 210, 17, BRASS, SUN)


def halo(m: Model, x: int, y: int, r: int) -> None:
    # An interrupted ring of luminous, individually wired prisms.
    m.band(x, y, r - 14, r + 1, 8, INK, 48, 0)
    m.band(x, y, r - 13, r, 9, BRONZE, 36, 0.04, 1.2)
    m.band(x, y, r - 12, r - 8, 10, BRASS, 36, 0.11, 0.7)
    m.band(x, y, r - 7, r - 5, 10, GOLD, 48, 0.07, 0.2)
    m.band(x, y, r - 4, r, 10, IVORY, 48, 0.06, 0.8)
    for i in range(12):
        a = i * tau / 12
        sx, sy = cos(a), sin(a)

        def notch(u: float, v: float, sx: float = sx, sy: float = sy) -> Point:
            return x + sx * (r + u) - sy * v, y + sy * (r + u) + sx * v

        m.slab(
            [notch(-20, -2), notch(-3, -6), notch(7, 0), notch(-3, 6), notch(-20, 2)], 11, BRASS, 1
        )
        m.disc(*notch(-3, 0), 3.2, 13, INK, 0.6, 8)
        m.disc(*notch(-3, 0), 1.65, 14, SUN, 0.25, 8)


def beacon_wing(m: Model) -> None:
    # The structural truss remains in place as the vanes open above it.
    m.slab(
        [(91, -36), (216, -9), (353, 23), (393, 14), (389, 65), (240, 66), (168, 38), (86, 25)],
        0,
        INK,
        2,
    )
    m.machinery(122, -9, 94, 46, 1)
    m.machinery(229, 11, 119, 41, 1)
    for i in range(4):
        off = 5 * i
        m.slab([(189, 24 + off), (359, 30 + off), (359, 34 + off), (189, 28 + off)], 3, STEEL, 1)
        m.box(233 + 11 * i, 29 + off, 37, 1.3, 4, GOLD, 0)
    for i in range(9):
        x = 221 + 15 * i
        m.slab([(x, 13), (x + 9, 15), (x + 23, 54), (x + 8, 52)], 5, BRONZE, 1.7)
        m.slab([(x + 2, 16), (x + 6, 16), (x + 17, 49), (x + 11, 48)], 6, BRASS, 0.8)
    for i in range(4):
        pinion(
            m,
            (166 + i * 39, 35 + i * 6),
            (196 + i * 48, 112 - i * 9),
            12,
            6,
            BRASS if i % 2 else IVORY,
        )
    for i in range(5):
        x = 172 + 35 * i
        pinion(m, (x, 17 + i * 6), (x + 79, 72 + i * 3), 11, 8, PEARL)
    for i in range(5):
        pinion(
            m,
            (440, 24 + 10 * i),
            (494 + 22 * i, -89 + 23 * i),
            14,
            1 + i * 4,
            PEARL if i % 2 else IVORY,
        )
    pinion(m, (439, 64), (564, 36), 17, 6, BRASS)
    pinion(m, (441, 85), (528, 85), 13, 4, IVORY)
    m.disc(210, 17, 32, 15, BRONZE, 2, 12)
    m.band(210, 17, 23, 31, 18, BRASS, 12, 0.09, 1)
    for i in range(8):
        a = i * tau / 8
        dx, dy = cos(a), sin(a)
        x0, y0 = 417 + 51 * dx, 39 + 51 * dy
        points = [
            (x0 + dx * u - dy * v, y0 + dy * u + dx * v)
            for u, v in [(-8, -7), (18, -4), (18, 4), (-8, 7)]
        ]
        m.slab(points, 5, BRASS, 1.3)
    halo(m, 417, 39, 72)
    relay(m, BRASS, SUN, 12)


def beacon_body(m: Model) -> None:
    for m.side in (-1, 1):
        m.slab(
            [(0, -80), (75, -53), (158, -23), (158, 24), (100, 56), (36, 100), (0, 108)], 0, INK, 2
        )
        m.machinery(0, -42, 149, 80, 1)
        m.machinery(0, 32, 70, 38, 1)
        for i in range(5):
            pinion(
                m,
                (35 + i * 20, -10),
                (43 + 31 * i, -90 + 3 * i * i),
                12,
                4,
                PEARL if i % 2 else BRASS,
            )
        for i in range(4):
            pinion(m, (44 + 12 * i, 33), (58 + i * 32, 108 - i * 13), 14, 3 + i, PEARL)
        pinion(m, (40, -31), (173, 5), 25, 7, BRASS)
        pinion(m, (49, 9), (173, 45), 18, 7, IVORY)
        m.disc(122, 5, 19, 16, BRONZE, 1, 10)
        m.band(122, 5, 12, 18, 17, BRASS, 10, 0.12, 0.7)
        m.disc(122, 5, 11, 18, INK, 0.8)
        m.disc(122, 5, 6.5, 19, GOLD, 0.8, 8)
        m.disc(122, 5, 4, 20, SUN, 0.6, 8)
    m.disc(0, 0, 77, 6, INK, 1, 24)
    halo(m, 0, 0, 83)
    m.band(0, 0, 56, 67, 15, BRASS, 24, 0.05, 1.2)
    m.band(0, 0, 55, 63, 16, IVORY, 24, 0.18, 0.8)
    m.band(0, 0, 48, 53, 15, BRONZE, 32, 0.13, 1)
    m.band(0, 0, 49, 51, 16, SUN, 32, 0.07, 0.2)
    m.disc(0, 0, 47, 19, INK, 1)


def export(mission: int) -> None:
    body = Model(368, 228)
    if mission == 3:
        hunter_body(body)
    else:
        beacon_body(body)
    body.export(f"boss{mission}_body")
    for side, name in ((-1, "l"), (1, "r")):
        wing = Model(598, 252, side * 300)
        wing.side = side
        if mission == 3:
            hunter_wing(wing)
            arm = Model(350, 252, side * 430)
            arm.side = side
            hunter_arm(arm)
        else:
            beacon_wing(wing)
            arm = Model(254, 174, side * 300)
            arm.side = side
            beacon_arm(arm)
        wing.export(f"boss{mission}_wing_{name}")
        arm.export(f"boss{mission}_arm_{name}")


if __name__ == "__main__":
    export(3)
    export(4)
