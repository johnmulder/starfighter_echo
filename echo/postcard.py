"""Nell's crayon drawings and the letter delivered aboard Marigold."""

from functools import lru_cache
from math import cos, sin, tau
from random import Random

import pygame as pg

from .graphics import Canvas, Color, Point, S, label, px

PAPER = (248, 230, 194)
INK = (37, 53, 84)
RED = (195, 66, 39)
BLUE = (24, 118, 159)
YELLOW = (234, 151, 38)


def _crayon(c: Canvas, race: bool) -> None:
    rng = Random(12)

    def stroke(color: Color, *points: Point) -> None:
        for _ in range(5):
            noisy = [px(x + rng.uniform(-2, 2), y + rng.uniform(-2, 2)) for x, y in points]
            pg.draw.aalines(c.screen, color, False, noisy)

    for i in range(15):
        a = i * tau / 15
        stroke(YELLOW, (94, 117), (94 + 36 * cos(a), 117 + 35 * sin(a)))
    c.disc(94, 117, 20, YELLOW)
    if race:
        for x, y in ((406, 185), (172, 104), (305, 249)):
            stroke(
                YELLOW,
                *((x + 13 * sin(j * tau * 0.4), y - 13 * cos(j * tau * 0.4)) for j in range(6)),
            )
        for x, y, color in ((281, 117, RED), (223, 211, BLUE)):
            for i in range(4):
                stroke(color, (x - 145 - i * 17, y + 37 + i * 7), (x - 35, y + i * 6))
            stroke(
                color,
                (x + 120, y - 33),
                (x - 25, y + 12),
                (x - 65, y - 5),
                (x - 49, y + 18),
                (x - 76, y + 48),
                (x + 120, y - 33),
            )
            stroke(color, (x + 47, y - 9), (x - 59, y - 27), (x - 19, y + 8))
            for i in range(5):
                stroke(color, (x - 47 + i * 5, y - 21 + i * 3), (x + 5 + i, y - 11 + i * 2))
            stroke(INK, (x + 5, y + 3), (x + 47, y - 12), (x + 35, y), (x + 5, y + 3))
    else:
        for j in range(5):
            stroke(BLUE, *((54 + i * 12, 261 - 0.7 * i + 7 * sin(i) + j * 4) for i in range(30)))
        stroke(RED, (80, 180), (390, 150), (355, 209), (268, 230), (126, 236), (80, 180))
        stroke(RED, (158, 170), (182, 124), (275, 112), (315, 154))
        stroke(INK, (179, 152), (293, 137))
        for j in range(4):
            stroke(YELLOW, (130, 216 + 4 * j), (266, 206 + 4 * j), (352, 186 + 4 * j))
        for i in range(12):
            c.disc(122 + 20 * i, 194 - i * 2, 6, BLUE, 3)
    # Nell signs both pictures in the same uneven capitals.
    stroke(RED, (355, 309), (353, 282), (372, 306), (371, 279))
    stroke(RED, (397, 280), (381, 282), (384, 305), (398, 303))
    stroke(RED, (383, 292), (395, 291))
    for x in (404, 424):
        stroke(RED, (x, 278), (x + 2, 302), (x + 15, 300))


def _sign(c: Canvas) -> None:
    # A distinctive capital, a running hand, sometimes an underline.
    rng = Random(86)
    for i in range(86):
        x, y = 23 + 40 * (i % 11) + rng.uniform(-3, 3), 96 + 29 * (i // 11) + rng.uniform(-3, 3)
        color = rng.choice((INK, BLUE, (79, 62, 61), (93, 62, 122), (31, 101, 95)))
        rise = rng.uniform(-0.12, 0.28)
        top = y - rng.uniform(8, 16)
        pen = [(x - 2, y), (x + rng.uniform(-3, 12), top), (x + 5, y + 3)]
        if rng.random() < 0.55:
            pen += [(x - 1, top + 3), (x + 11, top), (x + 4, y - 4)]
        loops = rng.randrange(2, 8)
        reach = rng.uniform(18, 27)
        lean = rng.uniform(-4, 4)
        for j in range(loops):
            height = rng.uniform(1, 6)
            for k in range(9):
                f = tau * k / 9
                u = reach * (j + k / 9) / loops
                pen.append((x + 5 + u + lean * sin(f), y - rise * u + height * cos(f)))
        pg.draw.aalines(c.screen, color, False, [px(*pt) for pt in pen])
        if rng.random() < 0.4:
            c.line((x - 2, y + 6), (x + 30, y + 2 - 30 * rise), color)
        if rng.random() < 0.35:
            c.line((x - 2, top + 4), (x + 14, top + 5), color, 1.3)
    c.disc(408, 291, 8, RED)
    c.disc(421, 289, 8, RED)
    c.poly([(401, 295), (412, 288), (428, 293), (417, 308)], RED)


def _heading(c: Canvas, rng: Random) -> None:
    pen = 45.0
    for ch in "To the pilot who brought us home":
        glyph = label(ch, 25, INK, "body", 0)
        # Slant the nib and vary the baseline a little, even for repeated letters.
        slanted = pg.Surface((glyph.width + 14, glyph.height), pg.SRCALPHA)
        for y in range(glyph.height):
            slanted.blit(glyph, (round(12 * (1 - y / glyph.height)), y), (0, y, glyph.width, 1))
        width = glyph.width / S
        c.img(
            pg.transform.rotozoom(slanted, rng.uniform(-6, 6), 1),
            pen + width / 2,
            43 + 2 * sin(pen / 19),
        )
        pen += width
    c.line((32, 63), (436, 59), RED, 1.5)


@lru_cache(maxsize=4)
def _layers(kind: str) -> tuple[pg.Surface, pg.Surface, pg.Surface]:
    c = Canvas()
    c.screen = pg.Surface(px(470, 334), pg.SRCALPHA)
    c.screen.fill(PAPER)
    c.box(0, 331, 470, 3, (170, 123, 85))
    rng = Random(17)
    for _ in range(6600):
        c.screen.set_at(
            (rng.randrange(c.screen.width), rng.randrange(c.screen.height)), (212, 183, 140)
        )
    if kind == "letter":
        for i in range(9):
            c.box(15, 76 + i * 29, 440, 1, (224, 199, 164))
        _heading(c, rng)
    else:
        c.box(0, 0, 470, 5, RED)
        c.stripes(21, 30, RED, h=14)
        c.text("MARIGOLD", 58, 30, 20, INK, "display", tracking=1)
        c.mono("BOARDING PASS", 214, 30, INK, 14, tracking=2)
        for i in range(24):
            c.box(370 + i * 3, 16, 1 + rng.randrange(2), 27, INK)
        for i in range(46):
            c.box(8 + i * 10, 57, 6, 1, (166, 130, 95))
        for x in (0, 470):
            pg.draw.circle(c.screen, (0, 0, 0, 0), px(x, 57), 13)
    paper = pg.transform.rotozoom(c.screen, 2, 1)
    shadow = paper.copy()
    shadow.fill((16, 11, 8, 115), special_flags=pg.BLEND_RGBA_MULT)
    c.screen.fill((0, 0, 0, 0))
    if kind == "letter":
        _sign(c)
    elif kind in ("race", "ride"):
        _crayon(c, kind == "race")
    return shadow, paper, pg.transform.rotozoom(c.screen, 2, 1)


def draw(c: Canvas, kind: str, t: float, reduced: bool, x: int = 640) -> None:
    shadow, paper, ink = _layers(kind)
    c.img(shadow, x + 6, 299)
    c.img(paper, x, 290)
    rect = ink.get_rect(center=px(x, 290))
    progress = 1.0 if reduced else min(1.0, max(0.0, t / 1.5))
    area = ink.get_rect()
    if kind == "letter":
        area.height = round(area.height * progress)
    else:
        area.width = round(area.width * progress)
    c.screen.blit(ink, rect, area)
