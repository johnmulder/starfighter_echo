"""Reverse angles from Echo 07. Pose, instruments and light follow the scene clock."""

from math import cos, pi, sin
from typing import TYPE_CHECKING

import pygame as pg

from .acting import BLINK, REST, SMILE, WORRIED, actor
from .fleet import ease
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas, Color, tint
from .story import SIGNALS

if TYPE_CHECKING:
    from .cinema import Cinema

STEEL = (42, 59, 76)
EDGE = (95, 126, 151)
TRIM = (23, 35, 49)
SEAL = (9, 18, 32)


def _canopy(c: Canvas, shift: float) -> None:
    """Two concentric bows frame the view beyond the pilot's shoulder."""
    for x, w in ((607 + shift, 46), (1142 + shift * 2, 68)):
        for offset, width, color in (
            (0, w + 13, DARK),
            (0, w, STEEL),
            (-0.28 * w, 4, EDGE),
            (6, 0.44 * w, SEAL),
            (0.49 * w, 2, GOLD),
        ):
            a = x + offset
            c.line((a, 35), (a + 141, 530), color, width)
        for i in range(7):
            c.disc(x + i * 16 + 18, 79 + i * 56, 4, LINE)
            c.disc(x + i * 16 + 18, 79 + i * 56, 2, DARK)
    c.poly([(0, 60), (900, 60), (720, 95), (97, 170), (0, 339)], DARK)
    c.line((607, 104), (1025, 51), EDGE, 3)
    for i in range(6):
        c.line((635 + i * 16, 86 - i * 2), (645 + i * 16, 85 - i * 2), TEAL, 4)
    c.poly([(0, 70), (142, 77), (230, 185), (255, 540), (0, 540)], TRIM)
    c.poly([(8, 191), (67, 98), (112, 98), (40, 195), (40, 355), (8, 407)], STEEL)
    c.line((8, 191), (67, 98), EDGE, 2)
    for i in range(5):
        y = 211 + i * 31
        c.box(15, y, 18, 6, TEAL if i % 2 else LINE)
    c.poly([(571, 517), (676, 433), (1280, 352), (1280, 540), (538, 540)], DARK)
    c.line((679, 437), (1280, 357), EDGE, 5)
    c.line((681, 447), (1280, 367), LINE, 6)


def _panel(c: Canvas, shift: float, light: Color, charge: float | None) -> None:
    """Keep the gauge and wing-light switch fixed in the pilot's field of view."""
    x = 906 + shift
    c.poly(
        [(x - 196, 546), (x - 122, 383), (x - 92, 364), (x + 224, 350), (1280, 412), (1280, 546)],
        STEEL,
    )
    c.poly(
        [(x - 178, 546), (x - 112, 392), (x - 90, 375), (x + 220, 361), (1280, 425), (1280, 552)],
        SEAL,
    )
    c.line((x - 95, 365), (x + 220, 350), EDGE, 3)
    c.line((x - 194, 545), (x - 122, 383), EDGE, 4)
    c.line((x - 112, 380), (x - 95, 367), GOLD, 3)
    for i in range(7):
        c.line((x + 210 + i * 13, 380), (x + 202 + i * 13, 409), STEEL, 5)
    for dx in (-84, 56, 193):
        c.disc(x + dx, 390, 6, STEEL)
        c.line((x + dx - 2, 388), (x + dx + 2, 392), DIM)
    c.disc(x + 129, 465, 61, LINE)
    c.disc(x + 129, 465, 57, DARK)
    for i in range(-9, 10):
        angle = i * pi / 12
        r = 42 if i % 3 else 37
        c.line(
            (x + 129 + r * sin(angle), 465 - r * cos(angle)),
            (x + 129 + 49 * sin(angle), 465 - 49 * cos(angle)),
            GOLD if i > 6 else EDGE,
            3,
        )
    c.arc(x + 129, 465, 32, 0.22, 0.5, TEAL, 3)
    c.line((x + 100, 471), (x + 158, 459), TEAL, 2)
    c.diamond(x + 129, 465, 5, WHITE)
    if charge is not None:
        c.arc(x + 129, 465, 54, -0.35, 0.7 * charge, ORANGE, 5)
    c.mono("WING LIGHT", x - 20, 407, light, 14, "center", 2)
    c.box(x - 83, 429, 128, 66, STEEL)
    c.box(x - 80, 432, 122, 60, DARK)
    c.box(x - 72, 439, 106, 44, LINE)
    c.box(x - 72, 438, 106, 6, EDGE)
    for i in range(6):
        c.line((x - 54 + i * 14, 451), (x - 61 + i * 14, 470), STEEL, 5)
    c.box(x - 72, 483, 106, 5, light)
    c.glow(x - 19, 483, 59, tint(light, 0.32))
    for i in range(4):
        c.box(x + 203, 436 + i * 18, 47 - i * 4, 7, light if i == 0 else LINE)


def _reach(c: Canvas, x: float, t: float, clip: str, still: bool) -> None:
    """A tremor before the flashback. The same hand steadies on the return."""
    if clip == "convoy":
        u, push, shake = 0.84, 0.0, 1.0
    else:
        until = SIGNALS[clip][0][0] - t
        push = ease(1 - until / 0.29)
        if clip == "docking":
            u = 0.84 + 0.16 * ease((2.8 - until) / 1.6)
            shake = 1 - ease((3 - until) / 1.5)
        else:
            u = ease((1.7 - until) / 1.5)
            shake = 0.0
    x -= 90 * (1 - u)
    y = 453 + 152 * (1 - u) + push * 9
    if not still:
        x += 3.4 * shake * sin(31 * t)
        y += 4.1 * shake * sin(37 * t)
    c.poly([(x - 22, y + 65), (x - 131, y + 153), (x - 220, y + 114), (x - 110, y + 41)], DARK)
    c.poly([(x - 54, y + 98), (x - 133, y + 156), (x - 212, y + 116), (x - 165, y + 83)], EDGE)
    c.poly([(x - 103, y + 89), (x - 141, y + 122), (x - 205, y + 116), (x - 165, y + 87)], DIM)
    c.line((x - 158, y + 74), (x - 107, y + 107), ORANGE, 12)
    c.poly([(x - 145, y + 60), (x - 91, y + 7), (x - 10, y + 42), (x - 77, y + 108)], TRIM)
    for i in range(3):
        a = x - 36 - i * 24
        b = y + 43 + i * 8
        c.line((a - 40, b + 18), (a, b), STEEL, 24)
        c.disc(a, b, 13, DARK)
        c.disc(a, b, 11, EDGE)
    # The last joint flexes independently as it makes contact.
    joint = (x - 58, y + 6 - 11 * push)
    tip = (x - 18, y)
    for w, col in ((35, DARK), (30, EDGE), (24, STEEL)):
        c.line((x - 116, y + 44), joint, col, w)
        c.disc(*joint, w / 2, col)
        c.line(joint, tip, col, w)
        c.disc(*tip, w / 2, col)
    c.line((x - 42, y - 6 - 6 * push), (x - 27, y - 8), DIM, 4)
    c.line((x - 86, y + 17), (x - 78, y + 26), LINE, 5)
    c.line((x - 75, y + 10), (x - 67, y + 19), LINE, 5)


def pilot(
    camera: "Cinema",
    clip: str,
    t: float,
    line_time: float,
    sample: pg.mixer.Sound | None,
    *,
    charge: float | None = None,
) -> None:
    """Frame the pilot against the current exterior. Only his lines drive his face."""
    c = camera.c
    still = camera.settings.reduced
    shift = 11 * sin(0.65 * t)
    _canopy(c, shift)
    mood = REST
    if clip == "intro":
        mood = SMILE
    if clip in ("echo", "graveyard", "convoy", "keep"):
        mood = WORRIED
    # Hold the glance through the recorded pause, never over a spoken word.
    pause = {
        "echo": (0.68, 1.61),
        "graveyard": (1.42, 2.35),
        "keep": (0.56, 1.52),
        "burn": (0.52, 1.53),
    }.get(clip)
    if pause and pause[0] <= line_time < pause[1]:
        sample, mood = None, WORRIED
    if clip == "home":
        # Mara's last words, one breath in the dark, then Kit reaches for the light.
        sample = None
        if 14.34 <= t < 14.69:
            mood = BLINK
        elif t >= 14.69:
            mood = WORRIED
    size, y, center = {
        "home": (757, -88, 322),
        "echo": (803, -112, 408),
        "burn": (803, -112, 365),
        "convoy": (757, -88, 272),
        "nine": (757, -88, 347),
    }.get(clip, (608, 22, 322))
    x = center + shift * 0.58
    actor(c, "PILOT", x, y, size, line_time, rest=mood, sample=sample, reduced=still)
    c.glow(x + 0.23 * size, y + 0.33 * size, 159, (65, 30, 8))
    c.glow(x - 0.19 * size, y + 0.61 * size, 193, (6, 28, 49))
    if clip == "home":
        c.shade(100, (4, 10, 26))
    if clip in ("convoy", "burn", "docking"):
        c.glow(x + 197, 240, 236, (66, 31, 8))
    if clip == "echo":
        c.shade(55, (4, 21, 41))
    if clip == "lastlight":
        c.glow(x + 166, 215, 244, (112, 42, 7))
    if clip not in ("burn", "nine", "echo", "lastlight"):
        _panel(c, shift * 1.35, GOLD if clip in ("home", "docking") else TEAL, charge)
    if clip in ("home", "convoy", "docking"):
        _reach(c, 906 + shift * 1.35, t, clip, still)


def playback(camera: "Cinema", t: float, sample: pg.mixer.Sound | None) -> None:
    """Light from the recovered track crosses Kit's visor, clear of the plot."""
    c = camera.c
    c.shade(114, DARK, 752, 64, 528, 459)
    c.line((869, 61), (778, 522), TRIM, 56)
    c.line((844, 61), (753, 522), EDGE, 4)
    c.glow(1060, 264, 209, (39, 26, 22))
    actor(
        c,
        "PILOT",
        1033 + 6 * cos(t),
        29,
        561,
        t,
        rest=WORRIED,
        sample=sample,
        reduced=camera.settings.reduced,
    )
    c.glow(902, 255 + 24 * cos(t), 205, (10, 72, 85))
    c.line((778, 63), (750, 523), DARK, 14)
    c.line((773, 63), (745, 523), TEAL, 2)
    c.glow(757, 454 - 320 * ease(t / 3.2), 110, (18, 94, 119))
