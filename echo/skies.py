"""Cached orbital scenery and a slow foreground drift shared with the cinematics."""

from functools import lru_cache
from math import cos, pi, sin, tau
from random import Random

import pygame as pg

from .graphics import ASSETS, SIZE, Canvas, S, px, sprite, tint


def _aurora(c: Canvas, rng: Random) -> None:
    # Backlit curtains. Close, narrow creases and broad, dim fans share a moving edge.
    c.screen.blit(pg.transform.flip(sprite("orbit"), True, False), (0, 0))
    c.screen.fill((86, 177, 140), special_flags=pg.BLEND_RGB_MULT)
    curtain = pg.Surface(SIZE)
    for offset, color in ((80, (28, 70, 130)), (0, (28, 192, 143))):
        tape = pg.Surface((1, 200))
        for i in range(200):
            f = max(0, 1 - abs((i - 182) / (182 if i < 182 else 18))) ** 2
            tape.set_at((0, i), tint(color, f))
        for x in range(SIZE[0]):
            t = (x / S + offset) / 100
            ripple = sin(t * 4 + 2 * sin(t * 2)) + 0.25 * sin(19 * t)
            y = 412 + offset + 74 * sin(t * 0.7) - 95 * cos(0.36 * t) + 8 * ripple
            h = int((230 + 125 * cos(0.85 * t) + 27 * ripple) * rng.uniform(0.84, 1))
            k = int((0.51 + 0.31 * cos(t + 1.3) + 0.12 * sin(3 * t)) * rng.randrange(171, 250))
            strand = pg.transform.smoothscale(tape, (1, h))
            strand.fill((k, k, k), special_flags=pg.BLEND_RGB_MULT)
            curtain.blit(strand, (x, round(y * S - h * 0.91)), special_flags=pg.BLEND_RGB_ADD)
    c.screen.blit(curtain, (0, 0), special_flags=pg.BLEND_RGB_ADD)


def _graveyard(c: Canvas, rng: Random) -> None:
    horizon = pg.image.load(ASSETS / "story" / "dawn.png").convert()
    c.screen.blit(pg.transform.flip(pg.transform.smoothscale(horizon, SIZE), True, False), (0, 0))
    c.screen.fill((85, 76, 93), special_flags=pg.BLEND_RGB_MULT)
    # The ring of fragments is darkest in silhouette against the morning limb.
    for i in range(2200):
        x = rng.uniform(-40, 1320)
        y = rng.gauss(531 - 0.28 * x, 48 if i < 1800 else 127)
        r = 0.8 + 5 * rng.random() ** 6
        c.line((x, y), (x + r, y - r * 0.3), (6, 9, 18), r)
        c.line((x, y), (x + 0.5 * r, y - 0.3 * r), tint((151, 112, 75), rng.random()))
    for i in range(33):
        x = rng.uniform(50, 1250)
        y = rng.gauss(531 - 0.28 * x, 63)
        size = 0.07 + 0.48 * rng.random() ** 4
        piece = sprite(rng.choice(("wing_l", "wing_r", "pilot1", "pilot4", "door_l")))
        wreck = pg.transform.rotozoom(piece, rng.randrange(360), size)
        wreck.fill((60, 54, 56), special_flags=pg.BLEND_RGB_MULT)
        c.img(wreck, x, y)


def _rift(c: Canvas, rng: Random) -> None:
    c.screen.blit(pg.transform.flip(sprite("orbit"), False, True), (0, 0))
    c.screen.fill((165, 65, 164), special_flags=pg.BLEND_RGB_MULT)
    # Violet filaments braid around a shared path. Blur a copy for diffuse light.
    rift = pg.Surface(SIZE)
    for _ in range(100):
        path = []
        phase = rng.uniform(0, tau)
        spread = rng.gauss(0, 1)
        for x in range(-10, 1292, 8):
            a = x * 0.008
            y = 675 - 0.38 * x + 42 * sin(a) + 12 * sin(3 * a)
            w = 14 + 9 * cos(1.54 * a) + 3 * sin(5.6 * a)
            f = sin(1.5 * a + phase) + 0.43 * sin(6 * a + phase)
            path.append(px(x, y + w * spread * (2.2 + f) + rng.uniform(-2, 2)))
        shade = tint((83, 39, 150), 0.15 + rng.random() * 0.75)
        pg.draw.aalines(rift, shade, False, path)
    blur = pg.transform.smoothscale(rift, (80, 45))
    for layer in (pg.transform.smoothscale(blur, SIZE), rift):
        c.screen.blit(layer, (0, 0), special_flags=pg.BLEND_RGB_ADD)


def _eclipse(c: Canvas, rng: Random) -> None:
    c.screen.blit(sprite("orbit"), (0, 0))
    c.screen.fill((158, 102, 61), special_flags=pg.BLEND_RGB_MULT)
    x, y, r = 244, 395, 148
    # Attenuate the rays with distance from the limb. Upscale the bloom only
    # after the rays have been painted, keeping it smooth at laptop resolution.
    corona = pg.Surface((700, 700))
    falloff = pg.Surface(corona.get_size())
    for i in range(349, 95, -1):
        attenuation = max(0, 1 - (i - 96) / 250) ** 3.5
        pg.draw.circle(falloff, tint((255, 236, 215), attenuation), (350, 350), i)
    for i in range(4800):
        a = i * tau / 4800
        f = 0.54 + 0.18 * sin(7 * a) + 0.13 * sin(17 * a) + 0.08 * sin(94 * a)
        v = f * rng.uniform(0.37, 1)
        distance = 145 + v * 300
        pg.draw.aaline(
            corona,
            tint((255, 141, 60), v),
            (350, 350),
            (350 + cos(a) * distance, 350 + sin(a) * distance),
        )
    corona.blit(falloff, (0, 0), special_flags=pg.BLEND_RGB_MULT)
    c.img(pg.transform.smoothscale(corona, px(1080, 1080)), x, y, True)
    limb = pg.Surface(px(440, 440))
    for i in range(55, 0, -1):
        color = tint((212, 113, 49), (1 - i / 55) ** 4)
        pg.draw.circle(limb, color, px(220, 220), round((r + i) * S))
    c.img(limb, x, y, True)
    c.disc(x, y, r, (7, 8, 16))
    c.arc(x, y, r, 0, 1, (241, 176, 116), 1.4)
    c.glow(x + 129, y - 73, 132, (245, 131, 46))
    c.glow(x + 129, y - 73, 36, (182, 156, 114))


@lru_cache(maxsize=4)
def _plate(mission: int) -> pg.Surface:
    image = Canvas()
    rng = Random(703 + mission)
    (_aurora, _graveyard, _rift, _eclipse)[mission - 1](image, rng)
    for _ in range(1200):
        color = tint((174, 190, 220), rng.uniform(0.12, 0.65))
        x, y = rng.randrange(SIZE[0]), rng.randrange(SIZE[1])
        if mission != 4 or (x / S - 244) ** 2 + (y / S - 395) ** 2 > 148**2:
            image.screen.set_at((x, y), color)
    return image.screen


def sky(c: Canvas, mission: int, seconds: float) -> None:
    c.screen.blit(_plate(mission) if mission else sprite("orbit"), (0, 0))
    if mission == 1:
        c.glow(407 + 38 * sin(seconds / 4), 369, 255, (4, 21, 14))
    elif mission == 2:
        for i in range(45):
            z = (i % 13) / 13
            x = (39 + i * 827 - seconds * z * 13) % 1300 - 10
            y = (89 + i * 331 + seconds * z * 4) % 730 - 5
            c.line((x, y), (x + 8 * z, y - z * 3), (6, 9, 15), z * 4 + 1)
            c.line((x, y), (x + 5 * z, y - z * 2), (87, 64, 56))
    elif mission == 3:
        x = 600 + 370 * sin(seconds / 8)
        c.glow(x, 675 - 0.38 * x, 186, (26, 14, 48))
    elif mission == 4:
        a = -pi / 6 + 0.12 * sin(seconds / 4)
        c.glow(244 + 148 * cos(a), 395 + 148 * sin(a), 46, (54, 29, 14))
