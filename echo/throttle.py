"""Mara's and Sol's work gloves on Marigold's controls."""

from .fleet import ease
from .graphics import DARK, GOLD, LINE, Canvas, Color, Point

LEATHER = (38, 49, 64)
PAD = (69, 86, 104)
RIM = (141, 164, 175)
MARA_SLEEVE = ((145, 54, 28), (214, 80, 28), (255, 139, 55), (121, 50, 32), (249, 153, 60))
SOL_SLEEVE = ((17, 55, 66), (31, 93, 105), (69, 141, 145), (16, 45, 55), (99, 188, 187))


def draw_hand(c: Canvas, x: float, y: float, u: float, *, engineer: bool = False) -> None:
    """Follow the interlock, ease the thumb off first, then draw the hand back."""
    tense = ease((u - 0.33) / 0.17) * (1 - ease((u - 0.53) / 0.12))
    release = ease((u - 0.67) / 0.2)
    away = ease((u - 0.77) / 0.23)
    x += 244 * away
    y += 148 * away

    def plate(color: Color, *points: Point) -> None:
        c.poly([(x + a, y + b) for a, b in points], color)

    # Flared pressure sleeve and rubber seal.
    shadow, mid, light, fold, rim = SOL_SLEEVE if engineer else MARA_SLEEVE
    plate(DARK, (101, 132), (166, 20), (520, 222), (425, 423))
    plate(shadow, (120, 136), (179, 39), (520, 242), (416, 398))
    plate(mid, (136, 121), (178, 39), (520, 242), (492, 305))
    plate(light, (179, 39), (342, 135), (256, 114), (162, 77))
    plate(fold, (191, 181), (217, 110), (207, 167), (278, 135))
    plate(rim, (238, 90), (255, 99), (240, 132), (207, 167))
    plate(LEATHER, (105, 125), (166, 27), (204, 53), (142, 151))
    plate(GOLD, (137, 142), (197, 49), (202, 52), (143, 146))
    plate(DARK, (127, 87), (153, 44), (187, 64), (160, 108))
    plate(PAD, (133, 89), (155, 50), (180, 65), (157, 101))

    for i in range(3):
        c.line((x + 145 + 6 * i, y + 87 - 9 * i), (x + 154 + 6 * i, y + 93 - 9 * i), GOLD, 3)

    # Back of the glove, thumb saddle and knuckle guard.
    plate(
        DARK,
        (-25, -18),
        (72, -45),
        (112, -20),
        (170, 33),
        (111, 123),
        (53, 83),
        (10, 64),
        (-19, 36),
    )
    plate(LEATHER, (-17, -15), (72, -39), (109, -16), (161, 32), (108, 114), (44, 70), (-13, 35))
    plate(PAD, (9, -5), (92, -18), (141, 28), (98, 75), (47, 52))
    plate(LINE, (11, -3), (77, 13), (134, 29), (97, 70), (50, 51))
    plate(DARK, (40, 40), (100, 61), (99, 69), (49, 50))

    for i in range(4):
        a = x + 55 + 12 * i
        b = y + 16 + 5 * i
        c.line((a, b), (a + 11, b + 15), LEATHER, 4)

    def segment(a: Point, b: Point, r: float, color: Color) -> None:
        for pad, shade in ((r + 2, DARK), (r, color)):
            c.disc(*a, pad, shade)
            c.line(a, b, shade, 2 * pad)
            c.disc(*b, pad, shade)

    # The fingertips curl behind the handle. As the grip opens they straighten in sequence.
    for i, length in enumerate((45, 46, 44, 39)):
        opening = ease((u - 0.7 - 0.02 * i) / 0.17)
        a = x - 4 + i * 31
        b = y - (7, 16, 13, 5)[i] - 4 * tense
        joint = a - 28 + 4 * i - 7 * opening, b - length - 9 * opening + 6 * tense
        tip = joint[0] - (34 - i * 7) * opening, joint[1] - length * 0.8 * opening
        if opening:
            segment(tip, joint, 13, LEATHER)
            c.arc(*tip, 12, -0.3, 0.36, RIM, 2)
        segment(joint, (a, b), 15, PAD)
        c.arc(*joint, 14, -0.25, 0.34, RIM, 2)
        jx, jy = joint
        c.line((jx - 5, jy + 16), (jx + 13, jy + 7), LEATHER, 5)
        c.line((a - 11, b - 4), (a + 6, b - 12), LINE, 7)
        c.arc(a, b, 12, 0.1, 0.31, LEATHER, 3)
    thumb = x - 24, y + 31 - 3 * tense
    segment((x + 28, y + 45), thumb, 20, LEATHER)
    segment(thumb, (x - 48 - 13 * release, y + 2 + 40 * release - 5 * tense), 17, PAD)
    c.arc(*thumb, 16, 0.24, 0.29, RIM, 2)
    c.line((x + 4, y + 42), (x + 53, y + 50), LEATHER, 23)
