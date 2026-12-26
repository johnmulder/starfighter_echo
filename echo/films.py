"""Campaign shots. All movement follows the score, including when scrubbing a line."""

from functools import lru_cache
from math import cos, pi, sin, tau

import pygame as pg

from .cinema import Cinema, art, ease, hologram, resized
from .graphics import (
    DARK,
    ECHO,
    GOLD,
    ORANGE,
    TEAL,
    WHITE,
    Canvas,
    Color,
    Point,
    S,
    px,
    sprite,
    tint,
)
from .scene import ghost, mark, reflection
from .skies import sky
from .story import TIMES

STILLS = {
    "blackout": (2.4, 5.9, 10.6, 14.8),
    "graveyard": (2.5, 5.8, 10.7, 14.9),
    "fracture": (2.9, 6.7, 10.5, 13.8),
    "lastlight": (2.8, 6.7, 10.2, 14.1),
    "burn": (3.3, 5.8, 10.8, 13.7),
    "keep": (2.9, 7.1, 10.9, 14.3),
}


def _trail(c: Canvas, start: Point, end: Point, arc: float, color: Color, phase: float) -> None:
    """A pair of bowed filaments with moving points of light."""
    x, y = start
    dx, dy = end[0] - x, end[1] - y
    for strand in (-1, 1):
        points = []
        for i in range(61):
            f = i / 60
            offset = (arc + strand * 10 * sin(f * tau + phase)) * sin(pi * f)
            points.append(px(x + dx * f, y + dy * f + offset))
        pg.draw.aalines(c.screen, tint(color, 0.62), False, points)
        for j in range(4):
            u, v = points[int((phase * 14 + 15 * j + 4 * strand) % 60)]
            c.glow(u / S, v / S, 14, tint(color, 0.6))
            c.disc(u / S, v / S, 1.2, WHITE)


def _beacon(c: Canvas, x: float, y: float, t: float, color: Color) -> None:
    """A transmission radiates from a single point on a hull."""
    wave = pg.Surface(px(284, 284))
    for k in range(3):
        f = (t * 0.61 + k / 3) % 1
        pg.draw.circle(
            wave, tint(color, (1 - f) ** 1.6), wave.get_rect().center, round(S * (6 + f * 135)), 3
        )
    c.img(wave, x, y, True)
    c.glow(x, y, 55, color)
    c.disc(x, y, 4, WHITE)


def _formation(camera: Cinema, t: float, center: bool) -> None:
    """The flight plan is drawn with the same ships and hardpoints used in battle."""
    c = camera.c
    c.shade(130)
    for u in range(0, 1280, 64):
        for row in range(96, 521, 64):
            c.disc(u, row, 1, (45, 68, 85))
    sync = ease((t - 14.1) / 0.5)
    camera.carrier(t, 165, sync=sync, turret=not center)
    for side in (-1, 1, 0) if center else (-1, 1):
        slot = 1 if side < 0 else 2 if center and side > 0 else 0
        col = ECHO[slot]
        move = ease((t - (8.1 if slot else 12)) / 1.77)
        target = 640 + 417 * side
        start = 640 + 90 * side
        x = start + (target - start) * move
        y = 458 - 97 * move
        if not slot and t < 12:
            continue
        c.glow(x, y + 28, 62, (24, 118, 195))
        c.img(ghost(3, slot) if slot else sprite("pilot3"), x, y)
        if move == 1:
            for i in range(4):
                v = y - 33 - ((t * 420 + i * 30) % 120)
                c.line((x, v), (x, v - 17), col, 3)
            label = f"ECHO {slot}" if slot else "KIT"
            c.box(x - 52, y + 55, 104, 27, DARK)
            c.mono(label, x, y + 68, col, 16, "center", 2)
    c.mono("FLIGHT PLAN   /   16 s", 58, 103, TEAL, 15)
    if center:
        c.mono("TURRET DOWN", 1222, 103, GOLD, 15, "right")


@lru_cache(maxsize=1)
def _ion_front() -> pg.Surface:
    """Build the charged leading edge once. Dark gaps in the curtain reveal the ferry."""
    wave = pg.Surface(px(460, 520))
    for y in range(wave.get_height()):
        offset = 36 * sin(y * 0.012) + 8 * cos(y * 0.048) + 4 * sin(y * 0.153)
        x = round(161 + 0.27 * y + offset)
        for i in range(15):
            v = round(x + (i - 4) * (11 + 8 * cos(y * 0.019 + i / 15)))
            color = tint((85, 247, 202), 1 / (1 + abs(i - 4) * 0.6))
            pg.draw.line(wave, color, (v, y), (v + 3, y))
    return wave


def _blackout(camera: Cinema, t: float) -> None:
    c = camera.c
    if t >= TIMES["blackout"][2]:
        _formation(camera, t, False)
        return
    x, y = 270 + 63 * t, 406 - 9 * t
    camera.ferry(x, y, 0.72 + 0.04 * t, t)
    camera.dart(538 + 86 * t, 218 - 7 * t, 0.46, 4 + 3 * sin(t), t)
    front = 640 - 450 * (t - 5.7)
    if t > 3.3:
        c.shade(round(134 * ease((t - 4.9) / 1.9)), (1, 10, 18))
        for i in range(9):
            c.glow(front + 16 * (i - 4), 70 + i * 58, 175, (5, 47, 52))
        c.img(_ion_front(), front, 290, True)
        # The sound and the telemetry break up together behind the advancing front.
        if front < 1280:
            left = max(0, round(front))
            for j in range(45):
                y = 65 + (j * 77 + t * 160) % 457
                c.line((left, y), (1280, y), (12, 42, 47))
            if front < 720:
                c.box(56, 106, 258, 30, DARK)
                c.mono("MARIGOLD   /   SIGNAL LOST", 67, 121, GOLD, 14)


@lru_cache(maxsize=1)
def _wreck() -> pg.Surface:
    hull = art("damaged").copy()
    hull.fill((131, 101, 85), special_flags=pg.BLEND_RGB_MULT)
    return hull


def _graveyard(camera: Cinema, t: float) -> None:
    c = camera.c
    _, scan, recorder, plan, _ = TIMES["graveyard"]
    if t < scan:
        # A slow lateral dolly across the same wreck at three different depths.
        for i, (x, y, z) in enumerate(
            ((410.0, 198.0, 0.49), (220.0, 379.0, 0.7), (995.0, 307.0, 1.12))
        ):
            x -= (t - 2) * 54 * z
            a = 39 * i + 5 * t
            c.img(pg.transform.rotozoom(_wreck(), a, z * S), x, y)
            c.line((x, y), (x + 59, y - 52), GOLD)
            c.box(x + 59, y - 68, 84, 30, DARK)
            c.mono("E-07", x + 101, y - 53, GOLD, 18, "center", 2)
        camera.wreckage(t + 1)
    elif t < recorder:
        u = t - scan
        c.img(pg.transform.rotozoom(_wreck(), -22 + u * 2.8, S * 1.94), 318 - u * 38, 358)
        x, y = 677 + 51 * u, 321 - 13 * u
        c.glow(x, y, 119, (97, 42, 7))
        c.img(pg.transform.rotozoom(_recorder(), u * -16, S), x, y)
        _beacon(c, x, y, u, GOLD)
        c.mono("E-07   /   IDENTITY MATCH", 850, 445, GOLD, 17, tracking=2)
    elif t < plan:
        u = t - recorder
        camera.wreckage(u)
        x, y = 730 + 29 * u, 254 - 6 * u
        c.img(pg.transform.rotozoom(_recorder(), -63 - u * 16, S * 0.66), x, y)
        _beacon(c, x, y, u, GOLD)
        camera.dart(175 + 98 * u, 387 - 14 * u, 0.86, 4 + 3 * cos(u), t)
        c.mono("E-07   /   FLIGHT RECORDER", 850, 445, GOLD, 17, tracking=2)
    else:
        _formation(camera, t, True)


@lru_cache(maxsize=1)
def _recorder() -> pg.Surface:
    body = pg.Surface((105, 70), pg.SRCALPHA)
    pg.draw.rect(body, (62, 45, 32), (0, 0, 105, 70), border_radius=8)
    pg.draw.rect(body, ORANGE, (3, 3, 99, 59), border_radius=6)
    for y in (17, 27, 37, 47):
        pg.draw.line(body, (105, 43, 26), (18, y), (85, y), 3)
    for x in (10, 85):
        pg.draw.rect(body, (31, 38, 51), (x, 0, 10, 70))
        pg.draw.line(body, (162, 182, 194), (x, 0), (x, 69), 2)
    return body


def _fracture(camera: Cinema, t: float) -> None:
    c = camera.c
    if t < TIMES["fracture"][2]:
        # Kit's answer leaves his ship before the question travels back.
        x, y = 318 + t * 52, 282 - t * 18
        fx, fy = 766 + t * 28, 395 - t * 7
        camera.ferry(fx, fy, 0.85, t)
        camera.dart(x, y, 0.93 - 0.064 * t, 4 + 2 * sin(0.8 * t), t)
        if t < TIMES["fracture"][1]:
            _beacon(c, x - 70, y, t, TEAL)
        else:
            _beacon(c, fx + 205, fy - 45, t, GOLD)
        return
    # The hunter commits to the recorded position. The cyan ship leaves the
    # reticle, and the pilot following it has just enough time to turn away.
    u = t - 8
    x, y = 567.0, 342.0
    aim = ease((u - 1.2) / 4.3)
    hx, hy = 410 + 110 * sin(u * 0.54), 155 + 19 * cos(u)
    ex = x + 340 * sin((u - 1.2) * 0.43)
    ey = y + 37 * sin((u - 1.2) * 1.05)
    avoid = ease((u - 3.8) / 1.55)
    kx, ky = x - 268 * (1 - ease(u / 3.6)) + 314 * avoid, y + 53 * sin(u * 0.72)
    c.img(resized(sprite("fighter"), 2.4 / S), hx, hy)
    c.glow(hx, hy + 9, 44, (222, 58, 23))
    if 1.2 < u < 6.16:
        c.line((hx, hy), (x, y), ORANGE, 2)
        mark(c, x, y, aim, u >= 5.5)
        if u >= 5.5:
            c.line((hx, hy), (x, y), ORANGE, 15)
            c.line((hx, hy), (x, y), WHITE, 5)
        c.mono("HUNTER   /   ECHO 1", 988, 139, GOLD, 16)
    if u > 5.5:
        age = u - 5.5
        f = max(0.0, 1 - age * 0.65)
        for i in range(32):
            a = i * 2.4
            r = 16 + age * (80 + (99 * i) % 140)
            c.line(
                (x + r * cos(a), y + r * sin(a)),
                (x + (r + 12) * cos(a), y + (r + 12) * sin(a)),
                tint(GOLD, f),
                2,
            )
    _trail(c, (kx - 30 - 279 * avoid, ky + 127), (kx, ky), -27, TEAL, u)
    c.img(ghost(3, 1), ex, ey)
    c.img(sprite("pilot6" if 0 < avoid < 1 else "pilot3"), kx, ky)


def _lastlight(camera: Cinema, t: float) -> None:
    c = camera.c
    if t < TIMES["lastlight"][2]:
        # Counter-rotating gyros around a hot transmitter silhouetted against the eclipse.
        x, y = 881 - 32 * t, 288.0
        r = 58 + 11 * t
        c.glow(x, y, 280, (115, 38, 6))
        for i in range(3):
            size = r * (1.45 - i * 0.3)
            turn = (t * 0.064 + 0.14 * i) * (-1 if i == 1 else 1)
            for j in range(6):
                at = turn + j / 6
                c.arc(x, y, size, at, 0.144, DARK, 17)
                c.arc(x, y, size, at, 0.144, ORANGE, 2)
                c.arc(x, y, size - 7, at, 0.05, GOLD, 2)
                c.glow(x + size * sin(tau * at), y - size * cos(tau * at), 33, (204, 68, 4))
        c.glow(x, y, 138, (249, 129, 34))
        c.disc(x, y, r * 0.49, ORANGE)
        c.disc(x, y, r * 0.4, GOLD)
        c.disc(x, y, r * 0.32, WHITE)
        c.mono("SOURCE   /   THE BEACON", 67, 112, GOLD, 16, tracking=2)
        if t < TIMES["lastlight"][1]:
            for slot in (2, 1, 0):
                dx = 96 + t * 104 - 76 * slot
                camera.dart(
                    dx, 345 - 21 * t + (slot - 1) * 84, 0.65 - t * 0.055, 4 + 2 * sin(t), t, slot
                )
        else:
            for sign in (-1, 1):
                f = ease((t - 4) / 3.5)
                dx = x + sign * 387 * f
                dy = y + f * 84
                _trail(c, (x, y), (dx, dy), -128 * f, ORANGE, t)
                c.img(resized(reflection(3), 1.9 * f / S), dx, dy)
                for i in range(3):
                    age = t - 6.1 - i * 0.53
                    if 0 < age < 0.75:
                        c.glow(dx, dy + 47 + 280 * age, 43, (239, 43, 11))
                        c.diamond(dx, dy + 47 + 280 * age, 10, ORANGE)
                        c.diamond(dx, dy + 47 + 280 * age, 5, WHITE)
        return
    u = t - 8
    camera.carrier(u, 118)
    for i, sign in enumerate((-1, 1), start=1):
        x = 640 + sign * (366 + 99 * cos(u * 1.6))
        y = 422 + sign * 36 * sin(u * 1.1)
        rx, ry = 1280 - x, 240 - (y - 422) * 0.47
        c.img(ghost(3, i), x, y)
        c.glow(rx, ry, 77, (141, 25, 29))
        c.img(reflection(3), rx, ry)
        for k in range(3):
            age = u - 4.5 - k * 1.1
            if 0 <= age < 1.35:
                ox = 640 - sign * (366 + 99 * cos((u - age) * 1.6))
                oy = 240 - sign * 17 * sin((u - age) * 1.1)
                for j in (-1, 0, 1):
                    bx, by = ox + j * (13 + 44 * age), oy + 16 + 314 * age
                    c.glow(bx, by, 38, (159, 28, 14))
                    c.diamond(bx, by, 7, ORANGE)
                    c.diamond(bx, by, 3, WHITE)
    kx = 640 + sin(u) * 125
    c.glow(kx, 430, 70, (32, 139, 199))
    c.img(sprite(f"pilot{round(3 + 3 * cos(u))}"), kx, 409)


def _drive(c: Canvas, x: float, y: float, t: float, size: float) -> None:
    """The physical drive has two annuli around the light at its center."""
    c.disc(x, y, size * 0.78, DARK)
    for i in range(8):
        at = i * pi / 4 + t
        p = (x + size * cos(at), y + size * sin(at))
        c.line((x, y), p, (74, 86, 109), size * 0.33)
        c.line((x, y), p, GOLD, size * 0.065)
    c.arc(x, y, size * 0.88, 0, 1, WHITE, 2)
    c.arc(x, y, size * 0.56, 0, 1, TEAL, 3)
    c.disc(x, y, size * 0.36, TEAL)
    c.glow(x, y, 68, (31, 140, 159))
    c.disc(x, y, size * 0.23, WHITE)


def _burn(camera: Cinema, t: float) -> None:
    c = camera.c
    if t < TIMES["burn"][1]:
        camera.wreckage(t)
        x, y = 490 + 98 * t, 329 - 25 * t
        u = max(0, t - 1.5)
        _drive(c, x - 53 - 136 * u, y + 22 + 89 * u, t, 32)
        camera.dart(x, y, 1.18, 4 - 3 * sin(t), t, power=0.56)
    elif t < TIMES["burn"][2]:
        u = t - 4
        x, y = 835 - 75 * u, 228 + 40 * u
        f = ease((u - 1) / 1.8)
        for i in (1, 2, 3):
            echo = resized(hologram(2 * i, i), 0.68)
            echo.set_alpha(round((1 - f) * 220))
            c.img(echo, 242 + (i - 1) * 381 + 47 * u, 295 - i * 44)
        c.glow(x, y, 170, (130, 51, 9))
        if u < 2.6:
            _drive(c, x, y, u * 1.8, 66 - 16 * u)
            for i in range(45):
                d = 293 * ((i / 45 + u * 1.1) % 1)
                dy = d * (0.48 + 0.13 * sin(i * 13))
                c.line((x + d, y - dy), (x + d + 45, y - dy - 22), tint(GOLD, (1 - d / 300) * f), 2)
        else:
            camera.breakup(u - 2.6, 332)
    else:
        u = t - TIMES["burn"][2]
        camera.background(u, True)
        x, y = 299 + 84 * u, 381 - 13 * u
        k = 0.83 - 0.045 * u
        camera.ferry(x, y, k, t)
        camera.signal(x + 272 * k, y - 84 * k, t, "burn")
        camera.dart(190 + 71 * u, 235 - 8 * u, k * 0.74, 4 + 3 * sin(u * 0.82), t)


def _keep(camera: Cinema, t: float) -> None:
    c = camera.c
    if t < TIMES["keep"][2]:
        camera.wreckage(t)
        x, y = 235 + 27 * t, 341 + 22 * sin(t * 0.48)
        fx, fy = 885 + 13 * t, 202 + 12 * t
        camera.dart(x, y, 0.84, 2 + 0.7 * t, t)
        camera.ferry(fx, fy, 0.68, t)
        u = ease((t - 2.6) / 3.6)
        p, q = x + 81, y - 24
        hx, hy = fx - 57, fy - 29
        if u:
            _beacon(c, p, q, t, TEAL)
            for sign, col in ((-1, TEAL), (1, GOLD)):
                _trail(c, (p, q), (p + u * (hx - p), q + u * (hy - q)), sign * 78 * u, col, 2 * t)
        if u == 1:
            _beacon(c, hx, hy, t, GOLD)
        return
    u = t - TIMES["keep"][2]
    sky(c, 1, u)
    c.glow(981, 207, 250, (105, 63, 47))
    x, y = 395 + 75 * u, 376 - 4 * u
    fx, fy = 574 + 51 * u, 191 - 2 * u
    _trail(c, (0, 375 - 64 * sin(u)), (x, y), -124 * cos(u * 0.7), TEAL, u * 2)
    _trail(c, (0, 194 + 61 * sin(u)), (fx, fy), 117 * cos(u * 0.7), GOLD, u * 2)
    if u < 5:
        for i in (3, 2, 1):
            f = ease((u - 1 - 0.53 * i) / 2)
            ship = resized(hologram(i * 2, i), 0.52)
            ship.set_alpha(round(255 * (1 - f)))
            c.img(ship, x + 282 * (i - 2) * (1 - f), y + 91 * (-1 if i == 2 else 0.6) * (1 - f))
    camera.dart(x, y, 0.56, 4 + 3 * sin(u), t)
    camera.ferry(fx, fy, 0.64, t)


def draw_film(camera: Cinema, clip: str, t: float) -> None:
    renderers = {
        "blackout": (1, _blackout),
        "graveyard": (2, _graveyard),
        "fracture": (3, _fracture),
        "lastlight": (4, _lastlight),
        "burn": (4, _burn),
        "keep": (4, _keep),
    }
    mission, render = renderers[clip]
    if clip not in {"burn", "keep"} or t < TIMES[clip][2]:
        sky(camera.c, mission, 0 if camera.settings.reduced else t)
    render(camera, t)
