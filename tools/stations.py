"""Offline parts for the Blackout signal array and the Graveyard salvage vault.

Coordinates are relative to the core. The wing mounts sit at (+/-300, 0).
Each detachable component has its own centered pivot for animation.
"""

from math import cos, radians, sin, tau

from models import BLUE, GOLD, HOT, INK, IRON, IVORY, SILVER, STEEL, Color, Model, Point

JADE = (31, 150, 147, 0)
DEEP = (11, 62, 77, 0)
MINT = (138, 224, 207, 0)
SIGNAL = (32, 245, 199, 1)
COPPER = (174, 86, 37, 0)
CLAY = (124, 54, 29, 0)
OCHRE = (248, 158, 45, 0)
SAND = (203, 170, 131, 0)
COAL = (63, 47, 45, 0)


def polar(x: float, y: float, radius: float, theta: float) -> Point:
    return x + radius * cos(theta), y + radius * sin(theta)


def rim(
    m: Model,
    x: int,
    y: int,
    inner: int,
    outer: int,
    z: float,
    colors: tuple[Color, ...],
    count: int,
    gap: float,
) -> None:
    """Radial plates with beveled edges and separate, glowing fasteners."""
    for i in range(count):
        a, b = (i + gap) * tau / count, (i + 1 - gap) * tau / count
        m.slab(
            [polar(x, y, r, t) for r, t in ((inner, a), (outer, a), (outer, b), (inner, b))],
            z,
            colors[i % len(colors)],
            1.3,
        )
        m.disc(*polar(x, y, outer - 4, (a + b) / 2), 1.8, z + 1, INK, 0.3, 8)


def socket(m: Model, station: int) -> None:
    """A recessed aperture. The targeting HUD fits inside its mechanical rim."""
    light, rim_color, edge = (SIGNAL, JADE, MINT) if station == 1 else (HOT, COPPER, OCHRE)
    x, y = 417, 39
    m.disc(x, y, 63, 20, INK, 2, 12)
    m.disc(x, y, 59, 21, STEEL, 2, 12)
    m.disc(x, y, 55, 22, INK, 1, 12)
    rim(m, x, y, 42, 60, 23, (edge, rim_color, rim_color), 12, 0.05)
    m.disc(x, y, 42, 24, IRON, 1.5)
    m.disc(x, y, 38, 25, INK, 2)
    m.band(x, y, 35, 37, 26, light, 24, 0.22)
    m.band(x, y, 24, 32, 26, BLUE, 12, 0.16, 0.75)
    m.disc(x, y, 23, 27, DEEP if station == 1 else COAL, 1)
    m.band(x, y, 13, 21, 28, IRON, 8, 0.12)
    m.disc(x, y, 9, 29, light, 1, 8)


def pedestal(m: Model, station: int) -> None:
    light = SIGNAL if station == 1 else HOT
    m.disc(0, 0, 73, 18, INK, 2)
    m.band(0, 0, 59, 71, 19, STEEL, 24, 0.09, 1)
    m.band(0, 0, 55, 57, 20, light, 12, 0.16)
    m.disc(0, 0, 50, 20, IRON, 2, 12)
    m.disc(0, 0, 44, 21, INK, 1, 12)
    m.disc(0, 87, 30, 22, IRON, 2, 12)
    m.band(0, 87, 17, 25, 23, BLUE, 12, 0.13, 1)
    m.disc(0, 87, 17, 24, INK, 1, 12)


def array_body() -> None:
    m = Model(360, 240)
    for m.side in (-1, 1):
        m.slab(
            [
                (0, -89),
                (54, -77),
                (92, -52),
                (120, -42),
                (173, -48),
                (147, 36),
                (98, 57),
                (63, 70),
                (28, 104),
                (0, 104),
            ],
            2,
            DEEP,
            3,
        )
        m.machinery(0, -72, 66, 134, 4)
        m.machinery(78, -37, 59, 74, 4)
        for j in range(5):
            m.box(90, -30 + j * 12, 76 - j * 4, 7, 7, STEEL, 1)
            m.box(96, -29 + j * 12, 53 - j * 2, 2, 7.2, SIGNAL if j % 2 == 0 else DEEP)
        # Curved ceramic fairings extend into the receivers on both sides.
        m.slab(
            [(52, -69), (91, -59), (128, -68), (174, -54), (153, -34), (112, -28), (86, -19)],
            8,
            JADE,
            2.7,
        )
        m.slab([(79, -55), (137, -78), (165, -70), (145, -54), (94, -34)], 11, MINT, 1.8)
        m.slab([(102, -53), (137, -72), (160, -69), (131, -60)], 12, DEEP, 1)
        m.slab([(67, 29), (145, 12), (168, 35), (133, 41), (89, 68), (44, 80)], 8, JADE, 2.5)
        m.slab([(93, 47), (130, 24), (160, 24), (126, 36), (80, 74), (52, 78)], 10, MINT, 2)
        for j in range(5):
            m.box(123 + j * 4, 24 - j * 2, 2, 9, 12, DEEP)
            m.box(100 + j * 5, -52 - j * 2, 3, 3, 13, SIGNAL)
        m.slab([(0, 50), (39, 47), (35, 100), (0, 106)], 11, STEEL, 2)
    m.disc(0, 0, 90, 13, DEEP, 3, 36)
    rim(m, 0, 0, 68, 90, 15, (IVORY, MINT, JADE, JADE), 24, 0.04)
    m.band(0, 0, 75, 78, 16, SIGNAL, 8, 0.2)
    pedestal(m, 1)
    m.export("boss1_body")


def array_wing(side: int, tag: str) -> None:
    m = Model(560, 240, 300 * side)
    m.side = side
    # The long dorsal spar crosses open space over the dish's gimbal.
    m.slab(
        [
            (113, -30),
            (211, -73),
            (283, -74),
            (405, -36),
            (487, -40),
            (475, -4),
            (405, -7),
            (274, -46),
            (220, -46),
            (106, 4),
        ],
        1,
        DEEP,
        2,
    )
    m.slab(
        [
            (108, -23),
            (211, -72),
            (281, -74),
            (402, -37),
            (407, -23),
            (274, -56),
            (214, -56),
            (116, -11),
        ],
        5,
        JADE,
        2,
    )
    m.slab([(255, -70), (282, -71), (401, -33), (403, -28), (276, -62)], 6, MINT, 1)
    m.slab(
        [
            (106, 18),
            (142, 13),
            (216, 51),
            (322, 46),
            (395, 17),
            (453, 25),
            (451, 60),
            (375, 73),
            (314, 78),
            (222, 85),
            (171, 65),
        ],
        3,
        STEEL,
        3,
    )
    m.slab(
        [(129, 34), (208, 57), (331, 56), (401, 26), (439, 43), (335, 70), (215, 77)], 7, DEEP, 1.5
    )
    m.slab(
        [(154, 41), (208, 60), (333, 60), (392, 40), (401, 42), (332, 65), (209, 65)],
        8,
        SIGNAL,
        0.5,
    )
    m.slab([(211, 77), (320, 69), (379, 56), (381, 67), (342, 83), (217, 89)], 9, JADE, 1.6)
    for j in range(6):
        x = 307 + j * 9
        m.box(x, 57 - j * 1.6, 6, 23, 10, MINT if j == 2 else STEEL, 0.9)
    m.disc(267, 10, 72, 9, INK, 2)
    m.band(267, 10, 62, 71, 11, JADE, 32, 0.13, 1)
    # A staggered comb of waveguides, with lit terminal caps.
    for i in range(7):
        x, y = 365 + 15 * i, -20
        h = (26, 35, 51, 67, 48, 34, 27)[i]
        m.box(x, y - h, 4, h, 7, SILVER, 1)
        m.box(x - 2, y - h + 8, 8, h - 6, 8, JADE, 1)
        m.box(x - 1, y - h - 3, 6, 5, 9, SIGNAL)
    m.machinery(370, -30, 100, 35, 2)
    m.slab(
        [
            (359, -41),
            (390, -40),
            (434, -18),
            (466, -35),
            (510, -29),
            (475, 65),
            (450, 82),
            (390, 76),
            (358, 37),
        ],
        10,
        DEEP,
        2.4,
    )
    m.slab(
        [
            (367, -31),
            (422, -23),
            (471, -39),
            (536, -76),
            (511, -26),
            (480, 9),
            (471, 61),
            (446, 78),
            (393, 74),
            (375, 26),
        ],
        12,
        JADE,
        3,
    )
    # Forked antenna tips and a suspended conductor.
    m.slab([(456, -21), (489, -36), (537, -76), (521, -43), (468, 7)], 14, MINT, 2)
    m.slab([(462, 36), (494, -3), (563, -32), (535, 3), (489, 70), (459, 85)], 13, MINT, 2.3)
    m.slab([(474, 43), (520, 3), (544, -13), (533, 6), (494, 56), (458, 78)], 14, DEEP, 1.6)
    m.slab([(473, 67), (500, 51), (561, 12), (526, 61), (440, 109), (457, 90)], 12, JADE, 2)
    m.slab([(471, 72), (541, 33), (521, 53), (451, 94)], 13, SIGNAL, 0.4)
    m.box(472, 20, 99, 4, 8, STEEL)
    m.box(547, 18, 19, 7, 9, DEEP)
    m.box(553, 20, 17, 2, 10, SIGNAL)
    for k in range(7):
        x, y = 483 + 6 * k, 37 - 5 * k
        m.slab([(x, y), (x + 7, y - 5), (x + 3, y + 5), (x - 4, y + 11)], 17, STEEL, 0.6)
    for k in range(4):
        m.box(486 + 4 * k, -26 - k * 2, 2, 6, 16, INK)
    for k in range(5):
        m.box(505 + 4 * k, -26 - k * 5, 2, 4, 17, SIGNAL)
    for k in range(12):
        m.box(283 + k * 6, -62 + k * 2, 3, 6, 9, DEEP)
    socket(m, 1)
    m.export(f"boss1_wing_{tag}")


def dish(side: int, tag: str) -> None:
    m = Model(194, 194)
    m.side = side
    # Sloped panels beneath a three-point feed tower catch light as a bowl.
    m.disc(0, 0, 74, 1, IRON, 3, 32)
    for i in range(24):
        a, b = (i + 0.04) * tau / 24, (i + 0.96) * tau / 24
        color = (JADE, MINT, JADE, DEEP)[i % 4]
        m.face(
            [
                m.project(*polar(0, 0, r, t), h)
                for r, t, h in ((14, a, 4), (63, a, 21), (63, b, 21), (14, b, 4))
            ],
            color,
        )
    for r in (28, 43, 57):
        m.band(0, 0, r, r + 1.4, 22, DEEP, 48, 0, 0)
    rim(m, 0, 0, 62, 74, 24, (STEEL, IVORY, MINT, JADE), 24, 0.045)
    m.band(0, 0, 59, 62, 25, SIGNAL, 24, 0.16)
    for i in range(3):
        a = radians(120 * i - 10)
        for w, z, mat in ((0.095, 25, INK), (0.05, 26, SILVER)):
            m.slab(
                [
                    polar(0, 0, r, angle)
                    for r, angle in ((11, a - 2 * w), (70, a - w), (70, a + w), (11, a + 2 * w))
                ],
                z,
                mat,
                0.65,
            )
        m.disc(*polar(0, 0, 65, a), 6, 27, DEEP, 0.7)
        m.disc(*polar(0, 0, 65, a), 3, 28, SIGNAL, 0.3)
    m.disc(0, 0, 21, 29, DEEP, 1.8)
    m.band(0, 0, 13, 19, 30, IVORY, 8, 0.08)
    m.disc(0, 0, 12, 31, INK, 1)
    for k in range(-1, 2):
        m.box(-6, k * 4 - 1, 12, 2, 32, SIGNAL if k == 0 else JADE)
    for n in (-1, 1):
        m.box(-5, n * 79 - 12, 10, 24, 27, DEEP, 1.5)
        m.box(-2, n * 85 - 10, 4, 19, 28, SILVER)
        m.box(-1, n * 91 - 3, 2, 6, 29, SIGNAL)
    m.export(f"boss1_arm_{tag}")


def hatch(m: Model, x: int, y: int, w: int, h: int, z: int, paint: Color) -> None:
    """Cargo plating with scored corners, chipped enamel and a recessed service hatch."""
    m.box(x, y, w, h, z, paint, 2.2)
    m.box(x + 4, y + 4, w - 8, 2, z + 1, IRON)
    for u in (x + 4, x + w - 4):
        m.disc(u, y + h - 4, 1.2, z + 1, INK, 0.2, 6)
    for _ in range(w * h // 100):
        u, v = m.random.randrange(x + 3, x + w - 5), m.random.randrange(y + 3, y + h - 3)
        m.box(
            u, v, m.random.uniform(0.6, 3.8), 0.9, z + 0.5, m.random.choice((STEEL, COAL, SAND)), 0
        )
    m.box(x + 6, y + h - 11, w - 12, 7, z + 1, COAL)
    for u in range(x + 8, x + w - 7, 5):
        m.box(u, y + h - 10, 2, 5, z + 2, STEEL)


def hazard(m: Model, x: int, y: int, n: int, z: int) -> None:
    m.box(x, y, n * 9 + 5, 10, z, INK)
    for j in range(n):
        u = x + 9 * j
        m.slab([(u + 1, y + 9), (u + 5, y + 1), (u + 10, y + 1), (u + 6, y + 9)], z + 1, OCHRE, 0.2)


def vault_body() -> None:
    m = Model(366, 244)
    for m.side in (-1, 1):
        m.slab(
            [(0, -89), (103, -89), (161, -64), (178, 50), (114, 84), (34, 110), (0, 110)],
            0,
            COAL,
            4,
        )
        m.machinery(7, -76, 120, 155, 2)
        m.machinery(122, -56, 45, 101, 3)
        # Induction bars bracketing the cylindrical safe.
        for i in range(6):
            x = 82 + 8 * i
            m.box(x, -57, 6, 121, 6, IRON, 1.5)
            m.box(x + 1, -36, 2, 69, 6.5, HOT if i % 2 else GOLD)
        m.slab(
            [(0, -87), (94, -87), (147, -63), (130, -36), (78, -44), (57, -61), (0, -63)],
            7,
            COPPER,
            2.5,
        )
        m.slab([(0, -87), (76, -87), (97, -74), (43, -71), (0, -73)], 8, SAND, 1.6)
        m.slab([(52, 46), (127, 38), (167, 58), (88, 84), (30, 110), (16, 79)], 8, CLAY, 3)
        m.slab([(44, 69), (131, 41), (142, 58), (57, 89), (26, 103)], 9, OCHRE, 1.6)
        for i in range(4):
            x = 90 + i * 7
            m.box(x, 68 - 3 * i, 3, 12, 11, INK)
        for i in range(3):
            hatch(m, 123, -66 + 45 * i, 32 + 7 * (i % 2), 40, 10, (COPPER, SAND, CLAY)[i])
        m.box(96, -51, 13, 102, 10, BLUE, 1.8)
        for i in range(6):
            m.box(95, -45 + 16 * i, 16, 7, 11, SILVER, 1.2)
        m.slab([(50, -61), (85, -58), (96, 47), (54, 58)], 12, COAL, 2)
        m.box(75, -39, 9, 81, 14, COPPER, 1)
        m.box(79, -34, 2, 70, 15, HOT, 0)
        for j in range(8):
            m.box(25 + j * 6, -84, 3, 7, 17, COAL)
            m.box(25 + j * 6, -83, 2, 2, 18, GOLD)
    pedestal(m, 2)
    rim(m, 0, 0, 54, 79, 25, (COPPER, SAND, COPPER, CLAY), 12, 0.043)
    hazard(m, -21, -76, 4, 27)
    m.export("boss2_body")


def vault_wing(side: int, tag: str) -> None:
    m = Model(552, 252, side * 300)
    m.side = side
    # Parallel freight spines bridge the gaps between the surviving ribs.
    for y in (-56, 25):
        m.box(118, y, 372, 24, 1, COAL, 2)
        m.box(120, y + 1, 365, 9, 2, STEEL, 1)
        m.box(130, y + 12, 346, 5, 3, CLAY, 1)
        m.box(169, y + 19, 271, 2, 3, HOT, 0)
        for i in range(14):
            m.box(148 + 24 * i, y - 3, 7, 28, 4, IRON, 1)
    for x in (154, 289, 343):
        m.slab([(x, -45), (x + 10, -46), (x + 62, 33), (x + 48, 34)], 2, STEEL, 1.6)
        m.slab([(x + 50, -43), (x + 61, -43), (x + 15, 31), (x + 4, 31)], 3, COPPER, 2)
    for y in (-74, 51):
        m.box(204, y, 105, 17, 4, INK, 1.5)
        m.box(209, y + 3, 94, 5, 5, SILVER)
        m.box(219, y + 11, 71, 3, 5, OCHRE)
    # Hydraulic runners revealed when the landing jaws slide free.
    for x in (225, 272):
        m.box(x, -70, 18, 142, 6, COAL, 1.2)
        m.box(x + 5, -65, 8, 135, 7, SILVER, 1.4)
        for k in range(15):
            m.box(x + 1, -60 + 8 * k, 5, 5, 8, STEEL)
    # Salvaged cargo holds. Missing plates expose fire damage and buckled ribs.
    for j, x in enumerate((161, 186, 307, 336, 364)):
        y = (-60, -79, -79, -67, -70)[j]
        m.machinery(x, y, 24, 123, 5)
        m.box(x - 1, y, 5, 124, 8, STEEL, 1.4)
        for k in range(3):
            if (side, j, k) in ((-1, 2, 1), (1, 3, 0), (-1, 0, 2), (1, 1, 1)):
                m.box(x + 4, y + 40 * k + 8, 12, 3, 9, HOT)
                continue
            hatch(m, x, y + 40 * k, 24, 38, 9, (COPPER, CLAY, SAND, COAL)[(j + k) % 4])
    for x in (182, 308):
        m.slab([(x, 46), (x + 24, 40), (x + 13, 77), (x - 4, 105), (x - 11, 82)], 10, CLAY, 2)
        m.slab([(x + 1, 50), (x + 16, 48), (x + 7, 79), (x - 5, 91)], 11, SAND, 1.4)
    m.slab(
        [(368, -70), (441, -70), (508, -26), (516, 54), (449, 102), (374, 110), (352, 61)],
        6,
        CLAY,
        3,
    )
    m.machinery(377, -57, 90, 104, 7)
    m.machinery(469, -11, 62, 70, 7)
    m.box(366, -62, 108, 17, 10, STEEL, 2)
    hazard(m, 379, -59, 8, 11)
    # Broken gantry and a bank of cooling pipes pointing outboard.
    for k in range(8):
        y = -23 + k * 13
        length = (57, 72, 98, 87, 65, 78, 61, 47)[k] - (20 if side < 0 and k > 4 else 0)
        m.box(470, y, length, 9, 11, STEEL if k in (2, 4, 6) else CLAY, 1.1)
        m.box(465 + length, y - 1, 6, 11, 12, IRON, 1)
        m.box(468 + length, y + 2, 2, 5, 13, GOLD if k in (1, 7) else COPPER)
    m.slab(
        [
            (396, -83),
            (459, -75),
            (530, -36),
            (549, -22),
            (521, -6),
            (472, -15),
            (449, -36),
            (396, -44),
        ],
        12,
        COPPER,
        3,
    )
    m.slab([(409, -78), (457, -70), (524, -34), (507, -28), (448, -56), (407, -61)], 13, SAND, 1.8)
    m.slab(
        [(392, 75), (458, 64), (533, 50), (530, 83), (467, 95), (426, 119), (385, 105)],
        14,
        COPPER,
        3,
    )
    m.slab([(441, 102), (491, 66), (524, 61), (520, 77)], 15, OCHRE, 1.5)
    for k in range(6):
        x = 453 + 10 * k
        m.box(x, -59 + 5 * k, 4, 11, 15, COAL)
    hatch(m, 481, -8, 35, 64, 15, COPPER)
    if side == 1:
        hatch(m, 519, 0, 21, 47, 15, SAND)
    else:
        # A broken cowling exposes the cooling pipes on the port pod.
        m.machinery(519, -4, 18, 48, 14)
        m.slab([(519, 2), (523, 10), (550, 49), (538, 42), (519, 17)], 17, SAND, 1)
        m.box(530, 2, 2, 13, 18, HOT)
    socket(m, 2)
    m.export(f"boss2_wing_{tag}")


def clamp(side: int, tag: str) -> None:
    m = Model(136, 172)
    m.side = side
    m.box(-47, -68, 94, 108, 3, IRON, 3)
    m.machinery(-41, -58, 84, 88, 4)
    for j in range(7):
        y = -45 + j * 11
        m.box(-35, y, 70, 8, 8, COAL, 1)
        m.box(-26, y + 2, 52, 3, 9, HOT, 0)
    for dx in (-1, 1):
        m.side = side * dx
        m.slab(
            [
                (24, -72),
                (50, -72),
                (60, -52),
                (50, 18),
                (59, 47),
                (27, 78),
                (14, 76),
                (30, 33),
                (23, 14),
            ],
            11,
            COAL,
            2.3,
        )
        m.slab(
            [(33, -67), (49, -63), (56, -53), (43, 25), (54, 45), (23, 72), (38, 33), (30, 12)],
            12,
            OCHRE,
            1.7,
        )
        m.slab(
            [(27, -54), (42, -43), (35, 8), (47, 42), (18, 73), (34, 41), (23, 15)], 14, COPPER, 1.4
        )
        m.disc(42, 25, 11, 15, IRON, 1.4, 10)
        m.disc(42, 25, 6, 16, STEEL, 1, 10)
        m.disc(42, 25, 2, 17, INK, 0.35, 6)
    m.side = side
    hatch(m, -37, -65, 74, 27, 17, SAND)
    hazard(m, -29, -53, 6, 19)
    m.box(-43, 8, 86, 13, 17, COPPER, 2)
    for x in (-38, -23, 17, 32):
        m.box(x, 10, 7, 8, 18, STEEL, 0.6)
    m.export(f"boss2_arm_{tag}")


if __name__ == "__main__":
    array_body()
    vault_body()
    for side, tag in ((-1, "l"), (1, "r")):
        array_wing(side, tag)
        dish(side, tag)
        vault_wing(side, tag)
        clamp(side, tag)
