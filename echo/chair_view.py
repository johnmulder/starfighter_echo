"""Marigold's forward glass, between the captain's readouts and power console."""

from functools import lru_cache
from math import cos, sin

import pygame as pg

from . import fleet
from .cinema import Cinema, art, resized
from .escort_art import MINT, backdrop, kestrel
from .fleet import ease
from .graphics import DARK, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas, px, tint
from .sim import CROSS_START, HZ, OPEN, SYNC
from .skies import sky

STEEL = (36, 52, 71)
EDGE = (102, 134, 154)


def _glass(c: Canvas, lamp: bool, flare: int, safe: bool) -> None:
    """Inclined window pillars, the foredeck and its signal mirror."""
    for side in (-1, 1):
        for offset, width, shade in (
            (0, 74, DARK),
            (13, 28, STEEL),
            (29, 2, EDGE),
            (-25, 4, LINE),
            (-35, 2, GOLD),
        ):
            x = 640 + side * (480 + offset)
            c.line((x, 55), (x + side * 123, 370), shade, width)
        for j in range(7):
            x, y = 640 + side * (494 + j * 9), 126 + j * 23
            c.line((x, y), (x - 6 * side, y + 2), TEAL if j == 3 else LINE, 3)
        c.poly(
            [
                (640 + side * x, y)
                for x, y in ((640, 264), (548, 291), (421, 333), (142, 347), (142, 366), (640, 366))
            ],
            DARK,
        )
        c.line((640 + side * 638, 268), (640 + side * 422, 337), EDGE, 3)
        for j in range(14):
            x, y = 640 + side * (432 + j * 14), 348 - j * 4
            c.line((x, y), (x - 3 * side, y + 15), STEEL, 9)
            c.line((x, y), (x + 8 * side, y - 2), TEAL if j % 5 else GOLD, 2)
        # Recessed, gold-painted hull plating below the bow lamp.
        c.poly([(640 + side * x, y) for x, y in ((0, 307), (66, 307), (234, 355), (0, 355))], STEEL)
        c.line((640 + side * 69, 312), (640 + side * 210, 353), GOLD, 7)
        c.line((640 + side * 29, 311), (640 + side * 75, 353), EDGE, 2)
        for j in range(5):
            x, y = 640 + side * (76 + j * 14), 322 + j * 5
            c.line((x, y), (x + 13 * side, y + 6), DARK, 4)
    c.box(614, 302, 52, 52, DARK)
    c.box(620, 309, 40, 27, LINE)
    c.arc(640, 308, 20, -0.25, 0.5, EDGE, 4)
    c.disc(640, 308, 18, DARK)
    c.disc(640, 308, 13, GOLD if lamp else LINE, 2)
    c.disc(640, 308, 8, WHITE if lamp else TEAL if safe else ORANGE)
    if lamp and flare:
        c.glow(640, 307, 73 + 6 * flare, (222, 129, 30))
        c.line((601 - 4 * flare, 308), (679 + 4 * flare, 308), GOLD, 2)
        c.disc(640, 308, 9, WHITE)
    for i in range(3):
        c.box(625 + 11 * i, 339, 8, 4, TEAL if safe or lamp else LINE)


@lru_cache(maxsize=4)
def _carrier(index: int, linked: bool) -> pg.Surface:
    """Project the same articulated hulls as Kit's view at a greater distance."""
    plane = Canvas()
    plane.screen = pg.Surface(px(1280, 300), pg.SRCALPHA)
    fleet.hull(plane, index, 0, 130, link=float(linked))
    for sign, part in ((-1, "door_l"), (1, "door_r")):
        plane.img(fleet.armor(index, part), 640 + sign * (75 if linked else 26), 130)
    plane.img(fleet.armor(index, "turret"), 640, 220)
    return pg.transform.smoothscale_by(plane.screen, 0.46)


def _crossing(camera: Cinema, index: int, t: float, choice: int) -> None:
    c = camera.c
    x, y = 768 - 5 * t, 158 + 7 * sin(t * 0.51)
    linked = t >= (OPEN + SYNC) / HZ
    if t < 26:
        c.img(_carrier(index, linked), x, y + 9.2)
        if linked:
            c.disc(x, y, 13, ORANGE)
            c.disc(x, y, 7, WHITE)
            c.glow(x, y, 64, (197, 69, 13))
        for side in (-1, 1):
            a, b = x + side * 192, y + 18
            c.glow(a, b, 46, (6, 108, 143) if linked else (149, 44, 4))
            if index and t >= 4 and not linked:
                # Concentric jamming wavefronts spreading out from each dish.
                r = (0.68 * t) % 1
                c.arc(a, b, 20 + 77 * r, 0, 1, tint(TEAL, 0.64 - 0.48 * r), 1.5)
            if linked:
                c.arc(a, b, 16, 0, 1, TEAL)
        c.glow(x, y + 42, 38, (232, 66, 3))
    elif t < 29:
        camera.breakup(t - 26, y, x)
    if t >= 26:
        # The ferry keeps making headway as the wreck drifts behind.
        for j, (angle, speed, delay) in enumerate(camera.fragments[:52]):
            age = t - 26 - delay
            if age < 0:
                continue
            u = 638 + 7 * speed * cos(angle) * age / (age + 10) - 32 * age
            v = 158 + speed * sin(angle) * age / (age + 5)
            if -30 < u < 1310 and 50 < v < 380:
                fleet.fragment(c, u, v, angle + 0.7 * age, 2 + j % 13, 0.8 / (1 + age))
    # The echo holds the near relay. Kit slips underneath it on his way to the far one.
    launch = CROSS_START / HZ if index else 2
    crossing = ease((t - launch) / 1.74) * (1 - ease((t - 17) / 3))
    dive = ease((t - launch + 1.2) / 1.6) * (1 - ease((t - 19.9) / 2))
    drift = ease((t - 28) / 10)
    fx = 251 + 20 * sin(t * 0.76) + 553 * crossing + 308 * drift
    fy = 197 + 18 * sin(t * 0.88) - 12 * drift
    fy += (253 - fy) * dive
    size = 0.36 - 0.18 * dive + 0.078 * drift
    camera.dart(fx, fy, size, 2.4 + 2.2 * sin(t), t)
    if t < 18:
        ex, ey = 410 + 12 * sin(t * 0.6) - 2.7 * t, 148 + 6 * cos(t)
        camera.dart(ex, ey, 0.21 * ease((18 - t) * 4), 5 + 1.2 * sin(t), t, slot=1)
        if 15.7 <= t < 17 and camera.settings.flashes:
            for side, u, v in ((-1, ex, ey), (1, fx, fy)):
                dx, dy = x + 192 * side - u, y + 18 - v
                for n in range(3):
                    part = (4 * t + n / 3) % 1
                    p, q = u + dx * part, v + dy * part
                    c.line((p, q), (p + 0.11 * dx, q + 0.11 * dy), TEAL, 2)
    if 22 <= t < 26 and camera.settings.flashes:
        # Kit finishes the core while moving out of the debris path.
        for i in range(5):
            u = (1.9 * t + i / 5) % 1
            p = fx + 64 + (x - fx - 64) * u
            q = fy + (y - fy) * u
            c.line((p, q), (p + 14, q + 0.04 * (y - fy)), TEAL, 2)
    if choice == 0:
        for j in range(4):
            c.arc(fx, fy, 99, j / 4 + 0.04, 0.062, TEAL, 1.3)


def _approach(camera: Cinema, t: float, choice: int, docked: bool) -> None:
    c = camera.c
    final = ease((t - 42) / 14)
    approach = ease(t / 56)
    x = 542 + 292 * approach + 37 * final
    y = 208 + (1 - final) * 19 * sin(0.46 * t)
    scale = 1.06 + 0.92 * approach + 0.58 * final
    if docked:
        x, y, scale = 871, 208, 2.56
        c.img(resized(art("kestrel"), scale / 6.4), x, y)
    else:
        kestrel(c, x, y, scale, t)
    if choice == 0 or final or docked:
        # The starboard clamp locks around the launch after the engines cut.
        ax, ay = x + 53 * scale, y - 19 * scale
        if choice == 0:
            c.line((ax, ay), (1094, 160), GOLD, 2)
            c.disc(ax, ay, 6, GOLD)
        head = ax + 17 if docked else 1094 - 41 * final
        c.line((head, 160), (1165, 160), DARK, 20)
        c.line((head, 160), (1165, 160), EDGE, 7)
        for side in (-1, 1):
            dy = 23 if docked else 38
            tip = (head - 10, 160 + side * dy)
            c.line((head, 160), tip, STEEL, 12)
            c.line(tip, (head - 39, 160 + side * dy), EDGE, 7)
            c.disc(head - 37, 160 + side * dy, 4, MINT if docked else GOLD)
        c.disc(head, 160, 13, STEEL)
        c.disc(head, 160, 8, MINT if docked else GOLD, 2)
    camera.dart(287 + 31 * sin(0.64 * t), 207 + 41 * sin(0.33 * t), 0.36, 3 + 2 * sin(t), t)


def draw(
    camera: Cinema,
    index: int,
    t: float,
    *,
    lamp: bool = False,
    choice: int = -1,
    docked: bool = False,
    safe: bool = False,
) -> None:
    """Render Marigold's view at ship time t in seconds, independent of display rate."""
    c = camera.c
    if camera.settings.reduced:
        # Change the still only when the external situation changes.
        if index == 2 or safe:
            t = 8.0
        elif t >= 26:
            t = 38.0
        elif t >= (OPEN + SYNC) / HZ:
            t = 20.0
        elif index and t >= 4:
            t = 8.0
        else:
            t = 0.0
    if safe:
        camera.background(t * 0.1, dawn=True, speed=9)
        c.screen.scroll(*px(0, -152))
        camera.dart(643 + 79 * sin(t), 190, 0.45, 2, t, power=1.8)
    else:
        if index == 2:
            c.screen.blit(backdrop(), (0, 0))
        else:
            sky(c, index, t)
            c.screen.scroll(*px(0, -113))
        for x0, y0, depth in camera.stars:
            x = (x0 - 14 * depth * t) % 1440 - 80
            c.line((x, y0), (x + 4 * depth, y0 - depth), tint(WHITE, depth * 0.53))
        if index == 2:
            _approach(camera, t, choice, docked)
        else:
            _crossing(camera, index, t, choice)
    _glass(c, lamp, 0 if camera.settings.reduced else camera.settings.flashes, safe)
