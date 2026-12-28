"""Mara's bridge shots. All movements are functions of the current line's clock."""

from functools import lru_cache
from math import cos, pi, sin

import pygame as pg

from .acting import REST, SMILE, WORRIED, actor
from .cinema import Cinema, art, resized
from .fleet import ease
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas, Color, tint
from .skies import sky
from .throttle import draw_hand

STEEL = (34, 52, 70)
RIM = (103, 132, 153)


def _headset(c: Canvas, x: float, y: float, size: int, lift: float) -> None:
    """Pivot Mara's mic around the earpiece in sync with the mute indicator."""
    r = 0.042 * size
    c.line((x - r, y - 2.4 * r), (x, y), DARK, 0.53 * r)
    c.line((x - r, y - 2.4 * r), (x, y), RIM, 0.12 * r)
    for radius, color in ((1.19, DARK), (1, RIM), (0.9, STEEL), (0.69, DARK)):
        c.disc(x, y, r * radius, color)
    angle = 0.6 - 2.1 * lift
    tx, ty = x + 4.5 * r * cos(angle), y + 4.5 * r * sin(angle)
    c.line((x, y), (tx, ty), DARK, r * 0.27)
    c.line((x, y), (tx, ty), RIM, r * 0.065)
    c.line((tx - 0.68 * r * cos(angle), ty - 0.68 * r * sin(angle)), (tx, ty), DARK, r * 0.45)
    c.disc(tx, ty, r * 0.23, DARK)
    led = GOLD if lift else TEAL
    c.disc(x, y, r * 0.26, led)
    c.glow(x, y, round(r), tint(led, 0.35))


def _mute(u: float) -> float:
    # Finish calling Sol before raising the boom. Her breath stays on our side.
    return ease((u - 0.08) / 0.37)


def _portrait(
    camera: Cinema, clip: str, u: float, elapsed: float, sample: pg.mixer.Sound | None
) -> None:
    c = camera.c
    close = clip in ("nine", "ask")
    size = 858 if close else 598
    x = (253 if close else 291) + 16 * u
    y = -98 if close else 31
    mood = WORRIED if close else REST if clip == "keep" else SMILE
    c.glow(404, 212, 321, (57, 34, 13))
    actor(c, "MARA", x, y, size, elapsed, sample=sample, rest=mood, reduced=camera.settings.reduced)
    lift = _mute(u) if clip == "nine" else 0.0
    _headset(c, x - 0.2 * size, y + 0.414 * size, size, lift)
    t = 4 * u
    c.glow(100 + 94 * sin(t / 2), 410, 233, (11, 29, 41))
    c.glow(501 + 45 * sin(t), 260, 198, (40, 17, 3))


def _glass(c: Canvas, u: float) -> None:
    """A recessed windscreen with two inclined struts and an instrument sill."""
    for side in (-1, 1):
        x = 640 + side * (532 + 14 * u)
        for dx, w, color in ((0, 73, DARK), (12, 32, STEEL), (30, 4, RIM), (-33, 2, GOLD)):
            top = x + side * dx
            c.line((top, 40), (top + 139 * side, 540), color, w)
    c.poly([(0, 431), (376, 485), (904, 485), (1280, 431), (1280, 540), (0, 540)], DARK)
    for sign in (-1, 1):
        edge = 640 + sign * 640
        c.line((edge, 431), (640 + sign * 264, 485), RIM, 3)
        for i in range(19):
            x = 640 + sign * (616 - i * 16)
            y = 471 + i * 2.3
            color = GOLD if i % 7 == 1 else LINE if i % 3 else TEAL
            c.line((x, y), (x - 10 * sign, y + 1.4), color, 5)
            c.box(x - 5, y + 15, 11, 13, STEEL)
    c.line((376, 485), (904, 485), RIM, 2)
    for k in range(-21, 22):
        c.box(640 + 11 * k, 504, 2, 10 if k % 5 == 0 else 5, DIM if k % 5 == 0 else LINE)
    x = 640 + 112 * sin(2.4 * u)
    c.poly([(x, 506), (x - 7, 495), (x + 7, 495)], GOLD)


def _wave(c: Canvas, x: float, y: float, color: Color, t: float, level: float) -> None:
    for j in range(-22, 23):
        h = level * (2 + 14 * cos(0.2 * j + 2 * t) ** 2 + 12 * sin(3.6 * j - t * 3) ** 2)
        h *= cos(j * pi / 46)
        c.box(x + j * 6, y - h, 3, h * 2 + 2, color)


def _channel(c: Canvas, clip: str, t: float, u: float) -> None:
    if clip == "nine":
        level = 1 - _mute(u)
        c.shade(91)
        c.glow(923, 262, 224, (78, 41, 34))
        # A pivot on the left earpiece shows the boom folding back.
        angle = 0.6 - 2.1 * (1 - level)
        x, y = 888 + 97 * cos(angle), 258 + 97 * sin(angle)
        c.arc(888, 258, 97, 0.01, 0.34, LINE, 2)
        c.disc(888, 258, 40, DARK)
        c.disc(888, 258, 35, GOLD, 3)
        c.disc(888, 258, 24, STEEL)
        c.line((888, 258), (x, y), GOLD, 5)
        c.disc(x, y, 11, GOLD)
        c.disc(x, y, 7, DARK)
        c.shade(185, DARK, 741, 342, 364, 111)
        state = "MUTED" if level < 0.5 else "LIVE"
        c.mono(f"MIC   /   {state}", 923, 374, GOLD, 17, "center", 3)
        _wave(c, 923, 410, GOLD, t, level)
    elif clip == "home":
        x = 711 + 380 * u
        c.shade(107)
        c.mono("ROUTE REQUEST", 736, 182, DIM, 17, tracking=3)
        c.text("DAWN RUN", 733, 229, 43, WHITE, "display")
        c.glow(1111, 286, 128, (150, 88, 26))
        c.arc(1111, 286, 36, -0.25, 0.5, GOLD, 3)
        c.line((1068, 286), (1154, 286), GOLD, 2)
        for k in range(-2, 3):
            a = k * pi / 6
            c.line(
                (1111 + 46 * sin(a), 286 - 46 * cos(a)),
                (1111 + 55 * sin(a), 286 - 55 * cos(a)),
                GOLD,
                2,
            )
        for i in range(36):
            r = 712 + 11 * i
            c.line(
                (r, 351 - (r - 711) * 0.16),
                (r + 7, 350 - (r - 711) * 0.16),
                GOLD if r <= x else DIM,
                2,
            )
        y = 351 - (x - 711) * 0.16
        c.glow(x, y, 69, (231, 98, 28))
        c.diamond(x, y, 9, WHITE)
    elif clip == "recorder":
        c.box(841, 146, 164, 32, DARK)
        c.mono("ECHO   07", 923, 162, GOLD, 18, "center", 3)
        c.line((923, 178), (923, 221), GOLD)
    else:
        paired = clip == "keep"
        c.shade(159, DARK, 686, 372, 437, 87)
        c.mono("MARIGOLD   /   ECHO 07", 904, 395, WHITE, 15, "center", 2)
        _wave(c, 904, 426, GOLD, t, 0.62)
        if paired:
            _wave(c, 904, 441, TEAL, t + 2, 0.46)


def _power(c: Canvas, camera: Cinema, t: float, u: float, manual: bool) -> None:
    """Cabin load falls as the bow circuit comes online, then the switch closes."""
    # The hull falls into shadow as the bow lights up. The exhaust stays bright.
    x, y, scale = (
        (395 + 85 * u, 396 - 40 * u, 1.67) if manual else (669 + 120 * u, 340 - 29 * u, 1.24)
    )
    charge = 1.0 if manual else ease((u - 0.12) * 1.5)
    camera.ferry(x, y, scale, t)
    shadow = resized(art("ferry"), scale / 2)
    shadow.fill((25, 46, 70), special_flags=pg.BLEND_RGB_MULT)
    shadow.set_alpha(round(199 * charge))
    c.img(shadow, x, y)
    bx, by = x + 272 * scale, y - 84 * scale
    if manual:
        c.shade(212, DARK, 138, 163, 350, 164)
        c.mono("BOW    /    MANUAL", 170, 193, GOLD, 16)
        c.line((158, 217), (465, 217), LINE)
        depth = 16 * ease((u - 0.18) * 3)
        c.box(167, 246, 143, 63, LINE)
        c.box(172, 249 + depth, 133, 41, ORANGE)
        c.box(172, 249 + depth, 133, 4, GOLD)
        for i in range(3):
            c.box(336 + 31 * i, 275, 17 if i < 2 else 51, 9, GOLD)
        c.line((488, 193), (bx - 110, 193), GOLD)
        c.line((bx - 110, 193), (bx, by), GOLD)
        c.glow(bx, by, 146, tint((227, 138, 36), depth / 16))
        c.glow(bx, by, 31, WHITE)
    else:
        c.shade(211, DARK, 84, 102, 393, 113)
        for n, (name, col, load) in enumerate((("CABIN", TEAL, 1 - charge), ("BOW", GOLD, charge))):
            yy = 137 + 42 * n
            c.mono(name, 110, yy, col, 17, tracking=3)
            for i in range(20):
                c.box(201 + 12 * i, yy - 9, 9, 18, col if i < round(load * 20) else LINE)
        c.glow(bx, by, 165, tint((244, 146, 42), charge))
        c.disc(bx, by, 4, WHITE)
        c.line((477, 180), (bx - 106, 180), GOLD)
        c.line((bx - 106, 180), (bx, by), GOLD)


@lru_cache(maxsize=2)
def _stripe(close: bool) -> pg.Surface:
    """The old landing scuffs sit beneath a thin coat of Marigold orange."""
    ship = art("damaged").copy()
    pg.draw.polygon(ship, ORANGE, [(318, 223), (394, 207), (352, 228), (312, 238)])
    for i in range(7):
        x, y = 323 + i * 6, 225 - i
        pg.draw.line(ship, (128, 52, 31), (x, y), (x + 2, y + 7 - i % 3), 2)
        pg.draw.line(ship, (255, 186, 113), (x + 1, y), (x + 3, y + 7 - i % 3), 1)
    if close:
        # Magnify the visible section only. Center the crop on the identification stripe.
        return resized(ship.subsurface((201, 166, 280, 120)), 5.4)
    return resized(ship, 1.42)


def _evidence(c: Canvas, u: float, close: bool) -> None:
    x, y = (664 - 100 * u, 297 + 12 * u) if close else (1000 - 60 * u, 317 + 21 * u)
    c.img(_stripe(close), x if close else x - 85 * 1.42, y if close else y + 30 * 1.42)
    r = 168 if close else 71
    for k in range(4):
        c.arc(x, y, r, k / 4 + 0.06, 0.13, GOLD, 3)
    if close:
        c.shade(209, DARK, 810, 118, 326, 46)
        c.mono("NOSE   /   MAGNIFIED", 973, 141, WHITE, 16, "center", 2)
        scan = 450 + 380 * u
        c.line((scan, 155), (scan, 435), TEAL, 2)
        c.glow(scan, y, 104, (25, 57, 51))


def _gate(c: Canvas, camera: Cinema, t: float, u: float) -> None:
    camera.carrier(t, 154, mission=0)
    camera.ferry(879 - 52 * u, 342 + 14 * u, 0.64, t)
    camera.dart(322 + 132 * u, 360 - 15 * u, 0.45, 4 - 3 * u, t)
    c.mono("SPLIT GATE", 640, 451, GOLD, 17, "center", 4)


def _reverse(c: Canvas, u: float) -> None:
    """The captain reaches the interlock. The handle never passes into reverse."""
    c.shade(155)
    c.poly([(110, 106), (1140, 106), (1245, 538), (14, 538)], STEEL)
    c.poly([(121, 119), (1129, 119), (1218, 535), (43, 535)], DARK)
    c.mono("MARIGOLD    /    CABIN", 174, 170, DIM, 18, tracking=3)
    c.text("86", 161, 260, 101, WHITE, "display")
    c.mono("ABOARD", 326, 281, GOLD, 18, tracking=4)
    for i in range(86):
        row, col = divmod(i, 22)
        x: float = 155 + col * 22 + 23 * (col // 11) - row * 3
        c.box(x, 341 + 29 * row, 14, 20, TEAL if i < 86 * min(1, 2 * u) else LINE)
    for x in (712, 751, 916, 1079):
        c.line((x, 139), (x + 69, 525), LINE, 3)
    c.mono("REVERSE", 835, 444, ORANGE, 21, tracking=3)
    c.box(795, 409, 274, 9, ORANGE)
    y = 211 + 138 * sin(pi * u) ** 2
    x = 875 + 0.15 * (y - 195)
    c.line((848, 154), (891, 396), STEEL, 24)
    c.line((875, 154), (918, 396), STEEL, 24)
    for i in range(11):
        c.box(766 + i * 4, 172 + i * 22, 18 if i % 5 else 34, 4, RIM)
    c.box(x - 101, y - 34, 233, 64, (2, 4, 9))
    for k, color in enumerate((LINE, RIM, STEEL, LINE)):
        c.box(x - 112, y - 54 + 14 * k, 224, 14, color)
    for side in (-1, 1):
        c.box(x + side * 98 - 9, y - 55, 18, 60, GOLD)
        c.disc(x + side * 98, y - 27, 4, DARK)
    draw_hand(c, x, y, u)


def _seat(c: Canvas, u: float) -> None:
    """A reserved seat in the morning light. Pull past the cabin partition."""
    x = 223 - 89 * u
    c.poly([(0, 50), (46, 50), (113, 445), (1280, 481), (1280, 545), (0, 545)], DARK)
    c.line((97, 446), (1280, 482), GOLD, 4)
    c.line((1160 + 37 * u, 54), (1266, 481), DARK, 58)
    c.line((1129 + 37 * u, 54), (1235, 481), GOLD, 3)
    c.poly(
        [
            (x - 154, 530),
            (x - 143, 208),
            (x - 107, 165),
            (x + 177, 151),
            (x + 215, 177),
            (x + 259, 431),
            (x + 297, 530),
        ],
        DARK,
    )
    c.poly(
        [
            (x - 124, 526),
            (x - 117, 221),
            (x - 93, 184),
            (x + 164, 169),
            (x + 190, 187),
            (x + 235, 523),
        ],
        STEEL,
    )
    c.line((x + 177, 151), (x + 215, 177), GOLD, 4)
    c.line((x + 215, 177), (x + 258, 431), ORANGE, 5)
    c.line((x - 116, 306), (x + 205, 291), LINE, 9)
    for i in range(5):
        c.line((x - 113 + i * 73, 332), (x - 117 + i * 77, 527), LINE, 2)
    c.box(x - 70, 218, 218, 53, DARK)
    c.mono("KIT   /   WINDOW", x + 39, 244, GOLD, 17, "center", 1)
    c.mono("MARIGOLD", x + 39, 196, DIM, 12, "center", 4)
    c.glow(x + 178, 265, 253, (95, 38, 9))


def draw(
    camera: Cinema,
    clip: str,
    beat: int,
    elapsed: float,
    duration: float,
    sample: pg.mixer.Sound | None = None,
) -> None:
    """Render a single bridge beat, also when entered by a skip or a backward seek."""
    c = camera.c
    u = 0.69 if camera.settings.reduced else ease(elapsed / duration)
    t = u * 4
    if clip in ("burn", "keep") and beat:
        camera.background(t, dawn=True)
        c.glow(1046, 342, 236, (62, 38, 8))
        c.glow(720 - 62 * u, 256, 66, (25, 31, 34))
        if beat == 1:
            _seat(c, u)
        else:
            camera.ferry(759 + 124 * u, 234 - 16 * u, 1.1 - 0.19 * u, t)
            camera.dart(237 + 343 * u, 409 - 12 * u, 0.69 - 0.18 * u, 4, t)
        return
    mission = {"home": 0, "blackout": 1, "recorder": 2, "nine": 3, "ask": 4, "keep": 1, "burn": 0}[
        clip
    ]
    sky(c, mission, t)
    if clip == "blackout":
        _power(c, camera, t, u, bool(beat))
    elif clip == "recorder":
        _evidence(c, u, not beat)
        if beat:
            _channel(c, clip, t, u)
            _portrait(camera, clip, u, elapsed, sample)
    elif clip == "nine" and beat:
        camera.dart(333 + 266 * u, 236 + 41 * u, 0.69, 2 + 4 * u, t)
        _glass(c, u)
        c.mono("HELM   /   MARIGOLD", 640, 447, GOLD, 16, "center", 4)
    elif clip == "ask" and beat == 1:
        sky(c, 0, t)
        _gate(c, camera, t, u)
    elif clip == "ask" and beat == 2:
        _reverse(c, u)
    elif clip == "ask" and beat == 0:
        camera.dart(462 + u * 238, 268 + u * 30, 1.24 - u * 0.28, 1 + 5 * u, t)
        _glass(c, u)
    elif clip == "ask" and beat == 3 and (camera.settings.reduced or elapsed < 1.5):
        camera.dart(678 + u * 100, 278, 2.1 - 0.38 * u, 2 - 3 * u, t)
    elif (clip == "home" and beat) or (clip == "ask" and beat == 5):
        camera.ferry(812 + 130 * u, 256 - 24 * u, 0.83, t)
        camera.dart(255 + 269 * u, 375 - 37 * u, 0.66, 3 + 3 * sin(pi * u), t)
    else:
        if clip == "ask" and beat == 3:
            # Cut to Mara for the end of Kit's reply. Stay on her through “No.”
            sample = None
            u = 0.0
        if clip in ("burn", "keep", "ask"):
            camera.dart(799 + 184 * u, 246 - 27 * u, 0.65, 4 + 3 * sin(pi * u), t)
        _channel(c, clip, t, u)
        _portrait(camera, clip, u, elapsed, sample)
