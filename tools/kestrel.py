"""Render the rescue launch from the same camera as the Marigold."""

from cinema_models import AMBER, LAMPS, NAVY, WARM, Ferry
from models import BLUE, GLASS, ICE, INK, IRON, IVORY, SILVER, STEEL

JADE = (22, 172, 146, 0)
MINT = (131, 255, 215, 1)


def kestrel() -> None:
    m = Ferry(192, 108, 10, 25, 33)
    # Passenger capsule and wraparound observation windows.
    m.deck(18, 57, 75, -9, 7, NAVY)
    m.deck(22, 60, 80, -5, 5, JADE)
    m.deck(24, 58, 79, 4, 9, INK, 0.7)
    # Kit counts twelve windows from the wing root around the bow.
    for x, y, dx, dy, count in (
        (24, 4, 0, -59, 8),
        (24, -55, -4.56, -12.72, 2),
        (19.44, -67.72, -7.92, -7.44, 2),
    ):
        for i in range(count):
            m.face(
                [
                    m.project(x + 0.15 + dx * (i + u) / count, y - 0.15 + dy * (i + u) / count, z)
                    for u, z in ((0.12, 2), (0.88, 2), (0.88, -3), (0.12, -3))
                ],
                WARM if i % 3 == 1 else LAMPS,
            )
    m.deck(25, 53, 81, 7, 4, IVORY)
    m.deck(22, 48, 73, 10, 4, JADE)
    m.deck(16, 11, 64, 17, 8, IVORY, 3)
    m.deck(15, -15, 63, 18, 5, GLASS)
    m.deck(16, -15, 47, 21, 4, IVORY)
    m.box(-12, -38, 24, 7, 22, JADE)
    for m.side in (-1, 1):
        # Swept stabilizers carry matching external engines clear of the cabin.
        m.slab([(15, -9), (36, 14), (47, 49), (12, 39)], 2, IRON, 2, depth=5)
        m.slab([(15, -11), (36, 13), (47, 46), (12, 35)], 5, IVORY, 1)
        m.slab([(15, 1), (38, 22), (41, 34), (13, 10)], 6, JADE)
        m.slab([(28, 12), (33, 7), (43, 11), (46, 53), (38, 72), (29, 66)], 7, NAVY, 2, depth=15)
        m.slab([(27, 17), (35, 4), (42, 10), (45, 49), (29, 56)], 11, IVORY, 2, depth=10)
        m.box(29, 24, 14, 15, 12, JADE, 1)
        m.box(30, 20, 12, 2, 12, AMBER)
        for i in range(4):
            y = 50 + i * 5
            m.slab([(29, y), (45, y), (45, y + 5), (29, y + 5)], 10 - i, STEEL, 1, depth=15)
        m.slab([(31, 67), (43, 67), (43, 74), (31, 74)], 4, ICE, 1, depth=8)
        m.box(33, 12, 6, 3, 11.5, MINT)
        m.slab([(18, 18), (21, 31), (21, 57), (18, 49)], 13, BLUE, 0.5, (0, 0.3), depth=14)
        m.slab([(17, 24), (21, 32), (21, 53), (17, 49)], 14, JADE, 0.5, (0, 0.3), depth=8)
    m.side = 1
    # A rescue winch, two roof chevrons and a lit bow transponder.
    m.machinery(-13, 7, 26, 36, 10)
    m.disc(0, 23, 13, 14, INK)
    m.band(0, 23, 8, 12, 16, SILVER, 8, 0.12)
    m.disc(0, 23, 6, 15, JADE)
    m.disc(0, 23, 3, 16, MINT)
    for y in (-22, -9):
        m.slab([(-12, y), (0, y - 7), (12, y), (12, y + 6), (0, y - 1), (-12, y + 6)], 22, JADE)
    m.disc(0, -69, 4, 12, INK)
    m.disc(0, -69, 3, 13, MINT)
    m.save("kestrel", 960)


if __name__ == "__main__":
    kestrel()
