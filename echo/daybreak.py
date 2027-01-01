"""The dawn run aboard Marigold. The view moves independently of the cabins."""

from functools import lru_cache
from math import cos, sin

import pygame as pg

from .cinema import art
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, SIZE, TEAL, WHITE, Canvas, Color, px, tint

INK = (6, 10, 19)
IRON = (29, 38, 53)
STEEL = (74, 94, 112)
BRASS = (163, 95, 49)
CREAM = (255, 229, 178)
MINT = (103, 248, 177)


def _finish(
    c: Canvas, x: int, y: int, w: int, h: int, *colors: Color, across: bool = False
) -> None:
    """Shade metal or enamel from a narrow strip of sampled colours."""
    # Smooth scaling samples two neighbors on each expanded axis, even
    # along the constant edge. A single row could crash the Windows build.
    strip = pg.Surface((2, len(colors)))
    for i, color in enumerate(colors):
        strip.fill(color, (0, i, 2, 1))
    if across:
        strip = pg.transform.rotate(strip, 90)
    c.screen.blit(pg.transform.smoothscale(strip, px(w, h)), px(x, y))


def _oval(c: Canvas, x: float, y: float, w: float, h: float, color: Color) -> None:
    pg.draw.ellipse(c.screen, color, (*px(x - w, y - h), *px(w * 2, h * 2)))


def _brace(c: Canvas, x: int, y: int, lean: int, height: int) -> None:
    for dx, width, color in (
        (0, 42, INK),
        (5, 23, IRON),
        (17, 3, STEEL),
        (-17, 3, BRASS),
        (-21, 1, CREAM),
    ):
        c.line((x + dx, y), (x + dx + lean, y + height), color, width)
    for i in range(1, 9):
        a, b = x + 6 + lean * i / 9, y + height * i / 9
        c.disc(a, b, 3, INK)
        c.disc(a + 1, b - 1, 1.5, STEEL)


def _cup(c: Canvas, x: int, y: int, pale: bool) -> None:
    """A rolled enamel rim, dark roast and a hand-painted band."""
    body = (LINE, DIM, (255, 232, 201), WHITE) if pale else (INK, IRON, LINE, (104, 152, 169))
    _oval(c, x, y + 3, 50, 9, INK)
    for radius, color in ((19, body[1]), (21, body[3])):
        c.arc(x + 29, y - 35, radius, 0, 0.5, color, 5)
    _oval(c, x, y, 34, 7, body[0])
    _finish(c, x - 34, y - 62, 68, 62, *body, body[2], across=True)
    c.box(x - 34, y - 21, 68, 5, BRASS if pale else GOLD)
    c.box(x - 34, y - 14, 68, 2, GOLD)
    _oval(c, x, y - 62, 35, 10, CREAM)
    _oval(c, x, y - 62, 32, 8, (94, 43, 20))
    _oval(c, x, y - 60, 30, 6, (37, 16, 13))
    _oval(c, x + 16, y - 62, 8, 1, GOLD)
    c.line((x + 26, y - 53), (x + 26, y - 9), CREAM, 2)


def _steam(c: Canvas, x: int, y: int, t: float) -> None:
    # Wisps spread and fade as they rise. Small additive sprites soften the edges.
    for j in range(2):
        for i in range(25):
            u = (i / 25 + t * 0.32 + j * 0.5) % 1
            dx = 6 * j + (4 + 13 * u) * sin(6 * u + j * 2 + 1.6 * t)
            c.glow(
                x + dx + 13 * u, y - 103 * u, 14, tint((42, 46, 49), round(9 * (1 - u) ** 1.6) / 9)
            )


def _reflection(c: Canvas, props: Canvas, x: int, y: int, w: int, h: int) -> None:
    """Soften and fade a prop's reflection into a polished surface."""
    part = props.screen.subsurface((*px(x, y - h), *px(w, h)))
    reflected = pg.transform.flip(part, False, True)
    reflected = pg.transform.gaussian_blur(reflected, 3)
    for row in range(reflected.height):
        opacity = int(81 * (1 - row / reflected.height) ** 2)
        reflected.fill((*WHITE, opacity), (0, row, reflected.width, 1), pg.BLEND_RGBA_MULT)
    c.screen.blit(reflected, px(x, y))


def _galley(c: Canvas) -> None:
    # An octagonal port, with exposed ribs and a deep shelf on either side.
    _brace(c, 400, 60, -95, 324)
    _brace(c, 952, 57, 79, 325)
    c.box(0, 0, 1280, 91, INK)
    for side in (-1, 1):
        x = 640 + side * 345
        c.poly(
            [
                (x, 88),
                (x + side * 91, 174),
                (x + side * 91, 298),
                (x, 365),
                (x + side * 300, 365),
                (x + side * 300, 0),
                (x, 0),
            ],
            INK,
        )
        for dx, color, width in ((0, BRASS, 5), (8, IRON, 11), (17, STEEL, 2)):
            c.line((x + side * dx, 90), (x + side * (91 + dx), 176), color, width)
            c.line((x + side * dx, 365), (x + side * (91 + dx), 295), color, width)
    _finish(c, 0, 65, 1280, 28, IRON, STEEL, INK, BRASS)
    _finish(c, 0, 348, 1280, 55, GOLD, BRASS, INK, STEEL, IRON)
    for x in (0, 1050):
        _finish(c, x, 57, 230, 300, IRON, LINE, IRON, INK, across=True)
        for i in range(5):
            c.box(x + 24, 95 + i * 7, 182, 4, INK)
        c.box(x + 20, 321, 190, 9, DARK)
        c.box(x + 24, 322, 182, 2, STEEL)
    for i in range(4):
        for x in (18, 1069):
            c.box(x + 55 * i, 345, 3, 3, DIM)
    # A child's sketch held to the locker by a pair of magnets.
    c.poly([(73, 170), (213, 153), (226, 278), (86, 296)], (196, 176, 146))
    for i in range(10):
        c.line((86 + i, 263 + 2 * i), (207 + i, 242 + 2 * i), (77, 125, 157), 2)
    c.poly(
        [
            (91, 228),
            (126, 218),
            (136, 195),
            (157, 193),
            (166, 215),
            (193, 213),
            (171, 240),
            (119, 247),
        ],
        BRASS,
        3,
    )
    for i in range(5):
        c.disc(122 + i * 11, 232 - i * 1.7, 3, TEAL)
    c.disc(183, 189, 11, ORANGE)
    for x in (86, 201):
        c.disc(x, 173, 8, (142, 41, 27))
        c.disc(x + 2, 170, 3, GOLD)
    # Herbs on the sill.
    for i in range(15):
        angle = sin(4 * i) * 1.29
        x, y = round(964 + 82 * sin(angle)), 325 - (101 - 11 * (i % 4)) * cos(angle)
        c.line((964, 333), (x, y), (70, 89, 53), 3)
        c.poly(
            [(x, y), (x + 11, y - 21), (x + 26 * sin(angle), y - 42), (x - 10, y - 14)],
            (31, 65 + 8 * (i % 4), 50),
        )
        c.line((x, y), (x + 26 * sin(angle), y - 42), (135, 162, 85))
    _finish(c, 927, 310, 77, 48, BRASS, (114, 44, 20), (54, 23, 25), across=True)
    c.box(923, 310, 85, 9, (176, 89, 53))
    c.line((923, 310), (1008, 310), GOLD, 2)

    # Lacquered counter. The reflections use the silhouettes of the actual props.
    _finish(c, 0, 387, 1280, 333, STEEL, (102, 75, 57), IRON, INK, IRON)
    for x in range(-50, 1500, 315):
        c.line((x, 392), (1.7 * x - 455, 720), INK, 3)
    c.glow(826, 465, 230, (92, 51, 19))
    props = Canvas()
    props.screen = pg.Surface(px(900, 480), pg.SRCALPHA)
    _breakfast(props)
    for x0, width, base in ((233, 103, 455), (345, 274, 471), (619, 98, 470), (754, 120, 452)):
        _reflection(c, props, x0, base, width, 124)
    c.screen.blit(props.screen, (0, 0))
    c.glow(794, 467, 137, (49, 27, 4))
    c.glow(422, 356, 213, (15, 20, 25))
    _finish(c, 0, 600, 1280, 120, STEEL, INK, LINE, IRON, INK)


def _breakfast(c: Canvas) -> None:
    _oval(c, 495, 447, 135, 28, INK)
    for y, color in ((441, LINE), (434, INK), (432, BRASS), (429, DARK)):
        _oval(c, 495, y, 113, 24, color)
    # Stainless carafe, with a thermally insulated handle and lid.
    c.poly(
        [
            (449, 283),
            (373, 273),
            (349, 302),
            (363, 393),
            (390, 397),
            (377, 314),
            (381, 304),
            (436, 315),
        ],
        INK,
    )
    c.line((359, 294), (377, 276), STEEL, 4)
    c.line((357, 302), (369, 378), IRON, 3)
    c.line((378, 387), (423, 384), INK, 18)
    c.line((391, 379), (420, 377), STEEL, 2)
    c.poly([(546, 315), (589, 254), (622, 248), (584, 356), (542, 368)], STEEL)
    c.line((620, 249), (583, 355), CREAM, 4)
    c.line((594, 260), (566, 328), INK, 5)
    _oval(c, 496, 420, 76, 16, IRON)
    _finish(
        c,
        420,
        283,
        152,
        137,
        IRON,
        STEEL,
        IRON,
        (35, 30, 31),
        BRASS,
        CREAM,
        GOLD,
        IRON,
        across=True,
    )
    for x, width, col in ((430, 4, DIM), (441, 2, STEEL), (541, 6, CREAM), (552, 2, WHITE)):
        c.box(x, 286, width, 126, col)
    c.box(420, 345, 152, 45, INK)
    c.mono("MARIGOLD", 493, 368, GOLD, 14, "center", 3)
    _oval(c, 496, 283, 77, 15, INK)
    _oval(c, 496, 279, 73, 13, CREAM)
    _oval(c, 496, 276, 70, 13, IRON)
    c.box(474, 258, 44, 20, INK)
    _oval(c, 496, 257, 23, 7, STEEL)
    _cup(c, 284, 446, False)
    _cup(c, 655, 463, True)
    # One orange soda.
    _oval(c, 804, 446, 61, 12, INK)
    _finish(c, 791, 266, 30, 63, BRASS, ORANGE, GOLD, CREAM, across=True)
    c.poly([(792, 296), (819, 296), (839, 330), (773, 330)], ORANGE)
    c.poly([(791, 297), (797, 297), (784, 327), (773, 327)], (145, 54, 15))
    c.poly([(811, 297), (819, 297), (839, 327), (829, 327)], GOLD)
    c.line((818, 291), (831, 322), CREAM, 2)
    _finish(c, 773, 326, 66, 116, (108, 38, 11), ORANGE, (225, 76, 11), GOLD, across=True)
    _oval(c, 806, 441, 33, 5, BRASS)
    c.line((781, 330), (781, 434), ORANGE, 1)
    c.box(788, 261, 36, 9, GOLD)
    for i in range(8):
        c.box(789 + i * 4, 264, 2, 6, BRASS)
    c.box(773, 352, 66, 57, CREAM)
    c.disc(806, 373, 15, ORANGE)
    for i in range(8):
        c.line((806, 374), (806 + 16 * sin(i * 0.785), 374 + 16 * cos(i * 0.785)), CREAM, 1)
    c.poly([(806, 358), (813, 351), (824, 352), (816, 357)], (45, 111, 61))
    c.mono("ORANGE", 806, 398, (103, 43, 18), 12, "center")
    c.line((832, 330), (832, 435), CREAM, 3)


def _window(c: Canvas) -> None:
    # Ghosts of cabin lights in the passenger glass.
    for i in range(3):
        x = 625 + 125 * i
        y0 = 145 - 9 * i
        pg.draw.line(c.screen, (*CREAM, 37), px(x, y0), px(x + 81, y0 - 6), 7)
        pg.draw.line(c.screen, (*CREAM, 13), px(x, y0 + 8), px(x + 81, y0 + 2), 5)
    pg.draw.polygon(c.screen, (*DIM, 24), [px(818, 62), px(853, 65), px(684, 454), px(642, 457)])
    # Deep hull under the glass, with the sun just clearing the sill.
    c.poly([(0, 0), (1280, 0), (1280, 720), (1143, 720), (1081, 105), (0, 44)], INK)
    c.poly([(0, 0), (237, 0), (345, 580), (0, 720)], IRON)
    _brace(c, 243, 0, 103, 530)
    _brace(c, 1080, 70, 96, 469)
    c.poly([(0, 573), (1280, 354), (1280, 720), (0, 720)], INK)
    for off, width, color in (
        (0, 8, BRASS),
        (3, 1, CREAM),
        (19, 19, IRON),
        (39, 2, STEEL),
        (65, 29, IRON),
        (126, 4, STEEL),
    ):
        c.line((0, 573 + off), (1280, 354 + off), color, width)
    for i in range(22):
        x = 715 + 28 * i
        y = 630 - 0.171 * x
        c.line((x, y), (x + 5, y + 15), STEEL if i % 6 else GOLD, 5)
    for x in (54, 102, 1190):
        _finish(c, x, 0, 34, 720, INK, LINE, IRON, INK, across=True)
    # Contoured passenger seat and stitched headrest.
    c.poly(
        [
            (122, 720),
            (143, 221),
            (198, 136),
            (269, 112),
            (521, 119),
            (579, 154),
            (597, 220),
            (650, 289),
            (703, 659),
            (640, 720),
        ],
        INK,
    )
    c.poly(
        [
            (143, 675),
            (161, 211),
            (215, 141),
            (274, 126),
            (516, 136),
            (560, 163),
            (578, 239),
            (593, 680),
        ],
        IRON,
    )
    c.poly(
        [
            (293, 299),
            (285, 167),
            (322, 138),
            (524, 138),
            (561, 160),
            (586, 295),
            (549, 343),
            (324, 339),
        ],
        (52, 70, 90),
    )
    c.poly([(313, 182), (341, 151), (511, 149), (552, 171), (562, 203), (328, 207)], (66, 84, 99))
    c.poly([(266, 136), (293, 131), (318, 330), (295, 334)], ORANGE)
    c.line((521, 121), (578, 155), CREAM, 3)
    c.line((578, 155), (596, 218), GOLD, 5)
    c.line((596, 218), (649, 289), CREAM, 3)
    c.line((649, 289), (704, 659), ORANGE, 8)
    c.line((638, 294), (688, 659), GOLD, 2)
    c.poly(
        [(268, 325), (356, 349), (576, 330), (616, 368), (645, 584), (338, 598), (254, 564)],
        (42, 53, 74),
    )
    for i in range(6):
        x = 287 + i * 58
        c.line((x, 363), (x + 29, 571), INK, 5)
        c.line((x + 3, 363), (x + 32, 571), STEEL, 2)
    for i in range(24):
        x = 318 + i * 10
        y = 329 + 0.05 * (x - 318)
        c.line((x, y), (x + 6, y), BRASS, 2)
    # Chrome plaque from the final shot of the campaign.
    c.stripes(380, 187, GOLD)
    c.mono("MARIGOLD", 416, 187, CREAM, 14, tracking=3)
    c.box(327, 210, 242, 78, INK)
    _finish(c, 330, 213, 236, 70, LINE, DIM, WHITE, GOLD, WHITE, STEEL, across=True)
    c.box(334, 217, 228, 62, DARK)
    c.mono("KIT  /  WINDOW", 448, 248, WHITE, 18, "center", 2)
    for x in (343, 552):
        c.disc(x, 247, 3, DIM)
    # The warm fold of a woven throw left over the cushion.
    c.poly([(160, 515), (380, 490), (617, 509), (766, 653), (729, 720), (137, 720)], (104, 41, 22))
    for i in range(23):
        y = 529 + 6 * i
        color = CREAM if i in (1, 4, 5, 9) else (141, 53, 27)
        c.line((164, y), (380, y - 24), color, 3)
        c.line((380, y - 24), (619, y - 4), color, 3)
    # Armrest, recessed cup warmer and front bolster.
    c.poly([(572, 476), (742, 443), (983, 569), (982, 720), (615, 720)], INK)
    c.poly([(572, 476), (742, 443), (983, 569), (796, 626)], STEEL)
    c.poly([(593, 478), (737, 452), (962, 568), (800, 611)], IRON)
    c.line((598, 478), (738, 452), BRASS, 3)
    c.line((757, 463), (949, 566), GOLD, 2)
    c.line((767, 485), (895, 555), (99, 72, 57), 2)
    for i, color in enumerate((INK, BRASS, GOLD, IRON)):
        _oval(c, 730, 492, 83 - 6 * i, 22 - 2 * i, color)
    props = Canvas()
    props.screen = pg.Surface(px(790, 500), pg.SRCALPHA)
    _cup(props, 724, 485, True)
    _reflection(c, props, 681, 496, 104, 80)
    c.screen.blit(props.screen, (0, 0))
    c.glow(750, 496, 74, (125, 36, 7))
    c.poly([(67, 720), (99, 437), (189, 391), (258, 441), (322, 720)], DARK)
    c.poly([(105, 467), (117, 441), (191, 409), (241, 447), (291, 676)], IRON)
    c.line((194, 404), (249, 444), BRASS, 4)
    c.line((249, 444), (302, 678), GOLD, 3)
    c.glow(607, 264, 201, (93, 43, 9))
    c.glow(354, 153, 219, (11, 24, 39))
    c.glow(187, 434, 108, (20, 30, 41))


def _bridge(c: Canvas) -> None:
    # The sloping supports match the view from the captain's chair.
    _brace(c, 260, 0, -146, 388)
    _brace(c, 1020, 0, 146, 388)
    c.poly([(0, 0), (1280, 0), (1280, 153), (1011, 112), (640, 76), (269, 112), (0, 153)], INK)
    _finish(c, 0, 463, 1280, 257, LINE, INK, IRON, INK)
    for s in (-1, 1):

        def panel(*points: tuple[int, int], color: Color = INK, side: int = s) -> None:
            c.poly([(640 + side * x, y) for x, y in points], color)

        panel((0, 442), (252, 389), (417, 387), (640, 290), (640, 550), (0, 630))
        panel(
            (0, 444),
            (295, 387),
            (424, 384),
            (640, 293),
            (640, 318),
            (408, 407),
            (314, 409),
            (0, 490),
            color=IRON,
        )
        panel((0, 68), (390, 79), (580, 66), (640, 127), (339, 97), color=IRON)
        panel((0, 442), (53, 396), (210, 418), (211, 562), (0, 560))
        panel((0, 401), (56, 391), (178, 405), (142, 421), (0, 429), color=STEEL)
        panel((0, 400), (57, 389), (189, 403), (142, 413), (0, 418), color=IRON)
        panel((209, 453), (432, 408), (635, 475), (558, 632), (198, 572), color=STEEL)
        panel((212, 459), (426, 417), (622, 480), (554, 621), (206, 564), color=IRON)
        for i in range(24):
            x = 640 + s * (43 + 21 * i)
            y = 81 + (x - 640) * s * 0.09
            c.line((x, y), (x + s * 14, y + 2), GOLD if i % 7 == 1 else LINE, 4)
        for i in range(12):
            x = 640 + s * (445 + 17 * i)
            y = 389 - 6.6 * i
            c.line((x, y), (x + s * 9, y - 3), GOLD if i % 4 == 1 else STEEL, 5)
        x = 640 + s * 320
        for r, color in ((71, INK), (66, LINE), (61, DARK)):
            c.disc(x, 506, r, color)
        for i in range(-9, 10):
            angle = i * 0.21
            a, b = sin(angle), cos(angle)
            c.line(
                (x + a * 48, 506 - b * 48), (x + a * 56, 506 - b * 56), ORANGE if i > 6 else DIM, 2
            )
        for i in range(5):
            for j in range(3):
                u, v = 640 + s * (411 + i * 31), 460 + i * 10 + 27 * j
                c.box(u - 14, v - 8, 28, 19, DARK)
                c.box(u - 10, v - 6, 20, 12, LINE if (i + j) % 3 else BRASS)
                c.box(u - 10, v - 6, 20, 2, DIM)
    _finish(c, 469, 428, 342, 103, STEEL, IRON, DARK, INK)
    c.glow(204, 315, 199, (145, 66, 31))
    c.glow(941, 426, 163, (9, 17, 40))
    c.box(478, 434, 324, 84, INK)
    c.line((496, 481), (784, 481), LINE)
    for i in range(33):
        x = 512 + 8 * i
        c.box(x, 464, 2, 11 if i % 4 == 0 else 5, DIM)
    c.mono("MARIGOLD", 640, 504, DIM, 14, "center", 4)


@lru_cache(maxsize=1)
def _mailboat() -> pg.Surface:
    """A short-range postal tug seen bow-on, with two slung freight pods."""
    c = Canvas()
    c.screen = pg.Surface(px(300, 152), pg.SRCALPHA)
    for s in (-1, 1):

        def plate(color: Color, *points: tuple[int, int], side: int = s) -> None:
            c.poly([(150 + side * x, y) for x, y in points], color)

        plate(IRON, (18, 82), (42, 60), (125, 35), (133, 39), (109, 87), (84, 103), (22, 116))
        plate(CREAM, (46, 72), (92, 52), (125, 35), (104, 66))
        plate(BRASS, (43, 48), (79, 46), (90, 63), (84, 120), (48, 133), (35, 103))
        plate(ORANGE, (41, 53), (78, 52), (86, 68), (39, 73))
        for i in range(4):
            v = 76 + i * 13
            plate(IRON, (44, v), (80, v - 5), (80, v + 3), (43, v + 8))
        x = 150 + s * 100
        for radius, color in ((21, INK), (18, STEEL), (15, DARK), (8, LINE), (4, CREAM)):
            c.disc(x, 74, radius, color)
        c.arc(x, 74, 20, -0.21, 0.42, CREAM, 3)
        plate(INK, (0, 19), (34, 22), (51, 62), (41, 115), (24, 127), (0, 131))
        plate(STEEL, (0, 24), (32, 26), (45, 65), (36, 105), (25, 114), (0, 122))
        plate(WHITE if s < 0 else DIM, (0, 22), (32, 25), (45, 61), (32, 93), (0, 101))
        plate(DARK, (2, 33), (26, 34), (39, 59), (2, 66))
        plate((29, 104, 138), (4, 37), (24, 38), (32, 49), (4, 60))
        plate(ORANGE, (0, 81), (30, 69), (29, 76), (0, 90))
        c.line((150 + s * 20, 13), (150 + s * 20, 24), LINE, 3)
        c.arc(x, 74, 16, 0.2, 0.43, LINE, 2)
        c.line((150 + s * 53, 54), (150 + s * 53, 123), INK, 4)
        c.line((150 + s * 71, 55), (150 + s * 71, 119), IRON, 3)
        for i in range(4):
            c.box(150 + 58 * s, 79 + 13 * i, 4, 2, CREAM)
        c.line((150 + s * 7, 37), (150 + s * 23, 39), (114, 174, 192), 3)
        c.line((150 + s * 39, 63), (150 + s * 34, 81), BRASS, 2)
    c.mono("MAIL", 150, 110, WHITE, 11, "center", 2)
    return c.screen


def _traffic(c: Canvas, t: float, signal: Color, docked: bool, approach: float) -> None:
    scale = 1.46 if docked else 0.84 + 0.46 * approach
    x = 640 if docked else 640 + 15 * sin(0.41 * t)
    y = 242 if docked else 232 + 9 * cos(0.6 * t)
    if docked:
        for s in (-1, 1):
            for w, color in ((34, INK), (23, STEEL), (15, IRON), (4, BRASS)):
                c.line((640 + s * 94, 291), (640 + s * 198, 446), color, w)
            c.disc(640 + s * 97, 310, 27, IRON)
            c.disc(640 + s * 97, 310, 22, MINT, 4)
    c.img(pg.transform.smoothscale_by(_mailboat(), scale), x, y)
    for s in (-1, 1):
        u = x + s * 125 * scale
        v = y - 39 * scale
        c.glow(u, v, 58, tint(signal, 0.8 + round(3 * sin(3 * t)) * 0.06))
        c.disc(u, v, 4, WHITE)
        c.glow(x + s * 100 * scale, y - 2 * scale, 32, signal)
    c.glow(x, y - 52 * scale, 41, signal)


@lru_cache(maxsize=5)
def _beam(side: int, echo: bool) -> pg.Surface:
    """Light scattered between a landing lamp and the approaching pilot."""
    light = pg.Surface(px(1280, 152))
    source = 640 + 396 * side
    target = 640 + 63 * side
    for width in range(62, 0, -2):
        rgb = (66, 190, 210) if echo else (232, 164, 78)
        pg.draw.polygon(
            light,
            tint(rgb, 0.42 * (1 - width / 62) ** 1.7),
            [
                px(source + width, 152),
                px(target + width * 0.3, 44),
                px(target - width * 0.3, 44),
                px(source - width, 152),
            ],
        )
    return light


def lamp(c: Canvas, side: int, *, echo: bool = False) -> None:
    c.screen.blit(_beam(side, echo), px(0, 200), special_flags=pg.BLEND_ADD)
    hue = (70, 155, 187) if echo else (209, 145, 60)
    c.glow(640 + side * 396, 352, 115, hue)
    c.glow(640 + side * 63, 244, 62, tint(hue, 0.56))


@lru_cache(maxsize=3)
def _interior(room: str) -> pg.Surface:
    c = Canvas()
    c.screen = pg.Surface(SIZE, pg.SRCALPHA)
    {"galley": _galley, "window": _window, "bridge": _bridge}[room](c)
    return c.screen


@lru_cache(maxsize=3)
def _sky(room: str) -> pg.Surface:
    image = art("dawn")
    if room == "bridge":
        return pg.transform.flip(image, True, False)
    if room == "window":
        return pg.transform.rotozoom(image, 8, 1.03)
    return image


def draw(
    c: Canvas,
    room: str,
    t: float,
    *,
    reduced: bool,
    alarm: bool = False,
    docked: bool = False,
    approach: float = 0.0,
) -> None:
    if reduced:
        t = 4.0
    drift = 9 * sin(t * 0.16)
    x, y = {"galley": (424, 238), "window": (560, 290), "bridge": (640, 272)}[room]
    c.screen.fill(INK)
    c.img(_sky(room), x + (0 if room == "bridge" else drift), y + 4 * cos(t * 0.23))
    signal = MINT if docked else ORANGE if alarm else TEAL
    if room == "bridge":
        _traffic(c, t, signal, docked, 0.5 if reduced else approach)
    c.screen.blit(_interior(room), (0, 0))
    if room == "bridge":
        for s in (-1, 1):
            angle = s * (0.34 + 0.26 * sin(1.6 * t + s))
            u = 640 + 320 * s
            c.line((u, 506), (u + 48 * sin(angle), 506 - 48 * cos(angle)), signal, 3)
            c.disc(u, 506, 6, DIM)
            for i in range(7):
                u = 640 + s * (76 + 12 * i)
                c.box(u - 4, 444, 8, 8, signal if sin(1.9 * t + i) > -0.6 else LINE)
            c.glow(640 + s * 101, 447, 63, tint(signal, 0.23))
            c.glow(640 + s * 401, 117, 109, tint(signal, 0.42 + round(3 * sin(t * 2)) * 0.05))
            c.box(640 + s * 401 - 27, 110, 54, 6, signal)
        return

    if room == "galley":
        _steam(c, 655, 401, t)
        _steam(c, 284, 383, t + 1.3)
        sx, sy = 831 + drift, 211
    else:
        _steam(c, 724, 424, t)
        sx, sy = 972 + drift, 205
    c.glow(sx, sy, 243, (86, 43, 11))
    c.glow(sx - 222, sy + 80, 41, (18, 14, 7))
    c.glow(sx - 376, sy + 139, 87, (2, 9, 16))
    for i in range(33):
        speed = 0.5 + (i % 7) * 0.07
        phase = (i * 0.618 + t * speed / 31) % 1
        height = 130 + (i * 173) % 305
        c.glow(
            sx - 720 + 916 * phase,
            height + 23 * sin(t * speed + height),
            5,
            tint(CREAM, round(12 * speed * phase * (1 - phase)) / 18),
        )
