"""Render the carrier's retracting launch bays and four specialist escorts."""

from models import (
    BLUE,
    GOLD,
    HOT,
    ICE,
    INK,
    IRON,
    IVORY,
    RED,
    RUST,
    SILVER,
    STEEL,
    Color,
    Model,
)

TURQUOISE: Color = (27, 146, 166, 0)
COPPER: Color = (197, 112, 58, 0)
VIOLET: Color = (120, 75, 178, 0)


def bay(side: int) -> None:
    # A ventral flight deck with three recessed catapults and overlapping
    # blast shutters. The entire deck rolls back on the original wing's rails.
    m = Model(238, 108)
    m.side = side
    m.slab(
        [(-116, -45), (32, -43), (108, -24), (116, 18), (88, 49), (-57, 41), (-108, 17)], 0, INK, 3
    )
    m.slab(
        [(-111, -39), (15, -39), (103, -22), (108, 17), (86, 42), (-51, 36), (-99, 13)], 3, BLUE, 3
    )
    m.machinery(-72, -23, 145, 54, 4)
    for i in range(3):
        x = i * 46 - 70
        m.box(x, -22, 44, 59, 7, STEEL, 2)
        m.box(x + 3, -20, 38, 57, 8, INK, 1)
        m.box(x + 7, -13, 30, 41, 9, IRON, 1.6)
        for j in range(6):
            m.box(x + 9, -10 + j * 6, 26, 4, 10, BLUE, 1.4)
        for rail in (5, 34):
            m.box(x + rail, -14, 4, 47, 11, INK)
            m.box(x + rail + 1, -10, 1.4, 35, 12, HOT, 0)
        m.box(x + 5, 29, 34, 11, 12, STEEL, 1.3)
        for j in range(3):
            p = x + 9 + 9 * j
            m.slab([(p, 38), (p + 4, 31), (p + 9, 31), (p + 5, 38)], 13, INK, 0)
        m.box(x + 12, 21, 17, 3, 11, GOLD, 0)
    m.slab(
        [(-112, -45), (24, -48), (97, -29), (110, 2), (51, -9), (-75, -6), (-91, 14)],
        14,
        STEEL,
        3.6,
        (-0.02, 0),
    )
    m.slab([(-105, -42), (21, -45), (13, -11), (-76, -10)], 17, BLUE, 1.8, (0, 0.08))
    m.slab([(-32, -43), (-14, -44), (-34, -10), (-49, -10)], 21, RED, 1)
    m.slab([(-9, -44), (-4, -44), (-24, -11), (-29, -10)], 21, IVORY, 0.4)
    m.slab([(27, -44), (88, -29), (100, -5), (20, -14)], 17, IRON, 1.6)
    for j in range(5):
        m.box(35 + j * 9, -34 + j * 2, 4, 16 - j, 18, INK)
    for x in (-82, 84):
        m.disc(x, 9, 12, 15, INK, 1.6)
        m.disc(x, 9, 9, 16, SILVER, 1.5)
        m.disc(x, 9, 5, 17, IRON)
        m.disc(x, 9, 2, 18, HOT)
    m.export("boss0_arm_" + ("l" if side < 0 else "r"))


def escorts() -> None:
    for kind in ("jammer", "salvager", "tracker", "guard"):
        m = Model(60, 58)
        for m.side in (-1, 1):
            if kind == "jammer":
                m.slab([(0, -10), (21, -13), (18, 5), (0, 9)], 1, STEEL, 1)
                m.slab([(8, -17), (23, -21), (21, 10), (13, 18), (8, 9)], 2, TURQUOISE, 1.3)
                m.disc(14, -5, 11, 4, INK, 1)
                m.band(14, -5, 7, 11, 5, IVORY, 9, 0.08, 0.7)
                m.disc(14, -5, 6, 6, BLUE)
                m.disc(14, -5, 4, 7, HOT)
                m.box(10, 5, 2, 14, 6, ICE)
            elif kind == "salvager":
                m.slab([(0, -15), (13, -17), (23, -6), (20, 14), (9, 19), (0, 12)], 1, IRON, 2)
                m.box(13, -6, 8, 14, 3, INK)
                for j in range(4):
                    m.box(14, -5 + j * 3, 6, 1.8, 4, HOT, 0)
                m.slab([(10, 8), (22, 7), (21, 17), (7, 24), (7, 14)], 5, COPPER, 2)
                m.slab([(0, -18), (13, -19), (24, -9), (13, -3), (10, 6), (0, 4)], 6, SILVER, 1.5)
                m.box(4, -15, 8, 9, 7, RUST, 1)
            elif kind == "tracker":
                m.slab([(0, -13), (26, -23), (13, 9), (1, 15)], 1, VIOLET, 1.8)
                m.slab([(4, -9), (23, -19), (13, -4), (2, 9)], 3, STEEL, 1.1)
                m.slab([(3, -7), (22, -19), (10, -7)], 4, HOT, 0)
                m.slab([(0, -17), (9, -8), (5, 16), (0, 25)], 5, BLUE, 1.7, (-0.35, 0))
                m.slab([(4, -4), (7, -3), (3, 14)], 6, IVORY, 0.4)
            else:
                m.slab([(0, -19), (26, 4), (13, 16), (0, 5)], 1, STEEL, 1.2)
                m.slab([(4, -20), (20, -13), (26, 1), (13, -4), (3, -1)], 2, IVORY, 1.2)
                m.slab([(6, 1), (21, 6), (11, 20), (10, 9)], 4, COPPER, 0.9)
                m.slab([(0, -12), (12, 1), (0, 23)], 6, IVORY, 1.1, (-0.18, 0))
                m.box(10, -14, 3, 11, 5, HOT, 0.4)
        m.disc(0, 0, 8, 10, INK, 1)
        m.disc(0, 0, 6, 11, RED, 1.2)
        m.disc(0, 0, 3.4, 12, GOLD)
        m.export(kind)


if __name__ == "__main__":
    for sign in (-1, 1):
        bay(sign)
    escorts()
