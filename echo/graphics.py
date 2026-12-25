"""Draw in field coordinates on a 1080p surface."""

from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path

import pygame as pg

ASSETS = Path(__file__).parent / "assets"
SIZE = (1920, 1080)
S = 1.5
type Color = tuple[int, int, int]
type Point = tuple[float, float]
WHITE = (242, 249, 255)
DIM = (158, 182, 205)
DARK = (5, 13, 24)
LINE = (49, 73, 92)
TEAL = (98, 234, 243)
ORANGE = (255, 103, 49)
GOLD = (255, 183, 86)
ECHO = (WHITE, TEAL, (103, 171, 255), (183, 153, 255))


def tint(c: Color, f: float) -> Color:
    return int(c[0] * f), int(c[1] * f), int(c[2] * f)


def px(x: float, y: float) -> tuple[int, int]:
    return round(x * S), round(y * S)


@lru_cache(maxsize=80)
def sprite(name: str) -> pg.Surface:
    img = pg.image.load(ASSETS / (name + ".png"))
    if name in ("cover", "orbit"):
        return pg.transform.smoothscale(img.convert(), SIZE)
    return pg.transform.smoothscale_by(img.convert_alpha(), S / 3)


@lru_cache(maxsize=80)
def font(size: int, face: str) -> pg.font.Font:
    return pg.font.Font(ASSETS / "fonts" / (face + ".ttf"), round(size * S))


@lru_cache(maxsize=512)
def label(text: str, size: int, c: Color, face: str, tracking: float) -> pg.Surface:
    f = font(size, face)
    if not tracking:
        return f.render(text, True, c)
    glyphs = [f.render(ch, True, c) for ch in text]
    spacing = round(tracking * S)
    img = pg.Surface(
        (sum(g.get_width() for g in glyphs) + spacing * (len(glyphs) - 1), f.get_height()),
        pg.SRCALPHA,
    )
    x = 0
    for g in glyphs:
        img.blit(g, (x, 0))
        x += g.get_width() + spacing
    return img


@lru_cache(maxsize=90)
def aura(radius: int, c: Color) -> pg.Surface:
    r = round(radius * S)
    img = pg.Surface((r * 2, r * 2))
    for i in range(r, 0, -1):
        pg.draw.circle(img, tint(c, (1 - i / r) ** 2.5), (r, r), i)
    return img


@lru_cache(maxsize=10)
def wash(w: int, h: int, opacity: int, c: Color) -> pg.Surface:
    img = pg.Surface(px(w, h))
    img.fill(c)
    img.set_alpha(opacity)
    return img


class Canvas:
    def __init__(self) -> None:
        self.screen = pg.Surface(SIZE)

    def text(
        self,
        s: str,
        x: float,
        y: float,
        size: int = 18,
        c: Color = WHITE,
        face: str = "body",
        align: str = "left",
        tracking: float = 0,
        max_w: float = 1280,
    ) -> float:
        im = label(s, size, c, face, tracking)
        if im.get_width() > max_w * S:
            im = pg.transform.smoothscale(im, (int(max_w * S), im.get_height()))
        r = im.get_rect()
        setattr(r, "mid" + align if align != "center" else "center", px(x, y))
        self.screen.blit(im, r)
        return r.right / S

    def mono(
        self,
        s: str,
        x: float,
        y: float,
        c: Color = DIM,
        size: int = 13,
        align: str = "left",
        tracking: float = 1,
    ) -> float:
        return self.text(s, x, y, size, c, "mono", align, tracking)

    def img(self, image: pg.Surface, x: float, y: float, add: bool = False) -> None:
        self.screen.blit(
            image, image.get_rect(center=px(x, y)), special_flags=pg.BLEND_ADD if add else 0
        )

    def glow(self, x: float, y: float, radius: int, c: Color) -> None:
        self.img(aura(radius, c), x, y, True)

    def shade(
        self,
        opacity: int = 185,
        c: Color = DARK,
        x: int = 0,
        y: int = 0,
        w: int = 1280,
        h: int = 720,
    ) -> None:
        self.screen.blit(wash(w, h, opacity, c), px(x, y))

    def box(self, x: float, y: float, w: float, h: float, c: Color, width: float = 0) -> None:
        pg.draw.rect(self.screen, c, (*px(x, y), *px(w, h)), round(width * S))

    def line(self, a: Point, b: Point, c: Color, width: float = 1) -> None:
        if width == 1:
            pg.draw.aaline(self.screen, c, px(*a), px(*b))
        else:
            pg.draw.line(self.screen, c, px(*a), px(*b), round(width * S))

    def poly(self, points: list[Point], c: Color, width: float = 0) -> None:
        pts = [px(*pt) for pt in points]
        pg.draw.polygon(self.screen, c, pts, round(width * S))
        pg.draw.aalines(self.screen, c, True, pts)

    def disc(self, x: float, y: float, r: float, c: Color, width: float = 0) -> None:
        pg.draw.circle(self.screen, c, px(x, y), round(r * S), round(width * S))

    def arc(
        self, x: float, y: float, r: float, start: float, amount: float, c: Color, width: float = 2
    ) -> None:
        if amount <= 0:
            return
        n = max(2, round(r * amount * 2))
        path = [
            px(
                x + r * sin(2 * pi * (start + amount * i / n)),
                y - r * cos(2 * pi * (start + amount * i / n)),
            )
            for i in range(n + 1)
        ]
        pg.draw.lines(self.screen, c, False, path, round(width * S))
        pg.draw.aalines(self.screen, c, False, path)

    def diamond(self, x: float, y: float, r: float, c: Color, width: float = 0) -> None:
        self.poly([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], c, width)

    def stripes(self, x: float, y: float, c: Color, n: int = 3, h: float = 10) -> None:
        for i in range(n):
            a = x + i * h * 0.6
            self.poly(
                [
                    (a, y + h / 2),
                    (a + h * 0.4, y - h / 2),
                    (a + h * 0.76, y - h / 2),
                    (a + h * 0.36, y + h / 2),
                ],
                c,
            )

    def key(self, name: str, x: float, y: float, legend: str) -> float:
        w = max(25, len(name) * 9 + 14)
        self.box(x, y - 11, w, 22, (24, 43, 59))
        self.box(x, y - 11, w, 22, (94, 121, 141), 0.7)
        self.mono(name, x + w / 2, y, WHITE, 13, "center", 0)
        return self.text(legend, x + w + 9, y, 16, WHITE) + 24

    def heading(self, kicker: str, title: str, x: float = 86, y: float = 72) -> None:
        self.stripes(x, y, ORANGE)
        self.mono(kicker, x + 32, y, TEAL, 14, "left", 2)
        self.text(title, x, y + 48, 49, WHITE, "display")
