"""Articulated hulls shared by the live battle, briefing and story projections."""

from functools import lru_cache
from math import cos, radians, sin, tau

import pygame as pg

from .graphics import DARK, GOLD, WHITE, Canvas, Color, S, aura, px, sprite, tint
from .sim import CORE, CORE_HP, TURRET, TURRET_HP, Game

ACCENTS = ((255, 115, 59), (53, 227, 208), (255, 165, 67), (202, 128, 255), (255, 224, 145))
PATTERNS = ("Parallel fire", "Double pulse", "Fan fire", "Crossfire", "Fire curtain")


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


@lru_cache(maxsize=20)
def armor(mission: int, name: str) -> pg.Surface:
    part = sprite(name)
    if not mission:
        return part
    panel = part.copy()
    color = ((113, 227, 202), (229, 161, 104), (196, 135, 255), (255, 207, 158))[mission - 1]
    panel.fill(color, special_flags=pg.BLEND_RGB_MULT)
    return panel


@lru_cache(maxsize=10)
def _shadow(name: str) -> pg.Surface:
    shade = sprite(name).copy()
    shade.fill((6, 9, 15, 164), special_flags=pg.BLEND_RGBA_MULT)
    return shade


def _turned(part: pg.Surface, angle: float) -> pg.Surface:
    return pg.transform.rotozoom(part, angle, 1) if angle else part


def hull(
    c: Canvas,
    mission: int,
    time: float,
    y: float,
    *,
    fold: float = 0,
    link: float = 0,
    damage: float = 0,
    blast: float = 0,
) -> None:
    """Translate whole wings on approach. Once deployed only the secondary parts move."""
    prefix = f"boss{mission}_"
    body = sprite(prefix + "body" if mission else "body")
    # A broken core pulls the spars apart, while its service panels coast away faster.
    drift = max(0.0, blast - 0.06)
    for side, suffix in ((-1, "l"), (1, "r")):
        x = 640 + side * (drift * 140 - 226 * fold)
        base = y - 83 * fold + 33 * drift * drift
        wing = sprite((prefix if mission else "") + "wing_" + suffix)
        wx, wy = (300, 0) if mission else (293, 6)
        c.img(_turned(wing, -side * drift * 17), x + side * wx, base + wy)
        # The arm sprites use local centers. Rotate the outer blades about
        # their actual hinge so the root stays attached during deployment.
        if mission == 0:
            ax, ay, angle = 259.0 + link * 38, 52.0 - link * 68, 0.0
        elif mission == 1:
            ax, ay, angle = 267.0, 10.0, (time * 12 + 65 * link) % 360
        elif mission == 2:
            ax, ay, angle = 258.0 + link * 10, -9.0 + link * 49, 0.0
        else:
            cx, cy, center, sweep = (290, -16, 430, 14) if mission == 3 else (210, 17, 300, 17)
            angle = sweep * link - 12 * fold
            a = radians(angle)
            ax = cx + (center - cx) * cos(a) - cy * sin(a)
            ay = cy - (center - cx) * sin(a) - cy * cos(a)
        name = prefix + "arm_" + suffix
        ax = x + side * (ax + 110 * drift)
        ay += base + drift * (163 if mission in (0, 2) else -109)
        angle = side * (angle - 75 * drift)
        if not drift:
            c.img(_turned(_shadow(name), angle), ax + 4, ay + 8)
        c.img(_turned(sprite(name), angle), ax, ay)
        if drift:
            w, h = body.get_size()
            half = body.subsurface(0 if side < 0 else w // 2, 0, w // 2, h)
            c.img(
                _turned(half, side * drift * 35),
                640 + side * (w / (4 * S) + drift * 110),
                y + drift * 88,
            )
    if not drift:
        c.img(body, 640, y + (0 if mission else 9))
    if damage and not drift:
        # Use remaining health so scars still match after a backwards seek.
        for i in range(int(10 * damage)):
            a = 0.35 + i * 2.4
            _breach(c, 640 + 108 * cos(a), y + 56 * sin(a), i, time)


def _breach(c: Canvas, x: float, y: float, index: int, time: float) -> None:
    # Staggered, irregular burns expose a bright fracture under the armor.
    r = 8 + index % 4
    c.disc(x, y, r, DARK)
    for j in range(4):
        a = 1.8 * j + index
        end = x + 1.6 * r * cos(a), y + 1.3 * r * sin(a)
        c.line((x, y), end, DARK, 4)
        c.line((x, y), end, (190, 63, 20), 1)
    c.glow(x, y, 24, tint((239, 72, 5), 0.65 + 0.17 * sin(time * 8 + index)))
    c.line((x - 4, y + 4), (x + 3, y - 4), GOLD, 2)


def damage(c: Canvas, game: Game, time: float) -> None:
    """The cannon can fail independently of the two locks."""
    if game.turret_hp:
        for i in range(int(4 * (1 - game.turret_hp / TURRET_HP))):
            _breach(c, TURRET[0] + (-1) ** i * 15, TURRET[1] - 17 + i * 10, i, time)
    else:
        c.disc(*TURRET, 25, DARK)
        c.disc(*TURRET, 23, (68, 53, 51), 3)
        _breach(c, *TURRET, 0, time)
    if 0 < game.core_hp <= CORE_HP // 2:
        for i in range(6):
            a = i * tau / 6 + time * 0.8
            x, y = CORE
            p = x + 46 * cos(a), y + 46 * sin(a)
            q = x + 67 * cos(a + 0.16), y + 67 * sin(a + 0.16)
            c.line(p, q, GOLD, 2)
            c.line(q, (x + 86 * cos(a), y + 86 * sin(a)), WHITE)


def warnings(c: Canvas, game: Game) -> None:
    """Show the exact muzzle and trajectory, including the gap between crossing fans."""
    for lane in game.barrage:
        x, y = lane.muzzle
        dx, dy = lane.end[0] - x, lane.end[1] - y
        color = tint((255, 148, 65), 0.72 + lane.charge * 0.28)
        for i in range(18):
            a, b = i / 18, (i + 0.44) / 18
            start = (x + dx * a, y + dy * a)
            end = (x + dx * b, y + dy * b)
            c.line(start, end, DARK, 4)
            c.line(start, end, color, 1.45)
        c.disc(x, y, 14, DARK)
        c.glow(x, y, 33, tint((222, 60, 8), lane.charge))
        c.arc(x, y, 13, 0, lane.charge, GOLD, 3)
        c.diamond(x, y, 4 + 2 * lane.charge, GOLD)
        # The arrow lands at the pilot's altitude even on a diagonal lane.
        at = game.pilot.y - 30
        mid = lane.x_at(at)
        for s in (-1, 1):
            c.line((mid + s * 6, at - 6), (mid, at), color, 2)


def fragment(c: Canvas, x: float, y: float, angle: float, size: float, heat: float) -> None:
    """A spinning shard with a dark underside and a hot torn edge."""
    u, v = size * cos(angle), size * sin(angle)
    pitch = 0.57 * cos(angle * 1.63)
    a, b = (x - u, y - v), (x + u, y + v)
    tip = x - v * pitch, y + u * pitch
    c.poly([a, b, tip], (75, 89, 110) if pitch > 0 else (15, 22, 34))
    c.line(a, tip, tint(GOLD, heat), 1.5)


@lru_cache(maxsize=48)
def _flare(color: Color, size: int, brightness: int) -> pg.Surface:
    # Scale a small radial falloff. A new stack of hundreds of large circles
    # for every expanding fireball would cost several frames on a laptop.
    return pg.transform.smoothscale(aura(32, tint(color, brightness / 14)), px(size, size))


def breakup(c: Canvas, mission: int, seconds: float, flashes: int) -> None:
    """An expanding breach, then simultaneous secondary explosions along the two spars."""
    # The wreck falls behind the pilot as the camera clears the explosion.
    scroll = 540 * max(0.0, seconds - 0.75) ** 2
    hull(c, mission, seconds, CORE[1] + scroll, link=1, blast=seconds)
    scale = flashes / 10
    for i in range(11):
        age = seconds - 0.047 * i
        if age <= 0 or age >= 0.87:
            continue
        x = 640 + (-1) ** i * (i * 45 + age * 105) if i else 640
        y = 159 + 36 * sin(i * 13) + 70 * age + scroll
        fade = 1 - age / 0.87
        r = 20 + 135 * age
        level = round(14 * fade)
        c.img(_flare((252, 85, 12), 410, round(level * (0.38 + 0.62 * scale))), x, y, True)
        c.img(_flare((255, 192, 46), 198, level), x, y, True)
        for j in range(7):
            a = j * 0.9 + i * 1.7
            d = r * (0.62 + 0.31 * sin(i + j))
            c.img(_flare((255, 94, 15), 104, level), x + d * cos(a), y + d * sin(a), True)
        for j in range(12):
            a = i + j * tau / 12
            dist = 2 * r * (0.6 + 0.28 * cos(7 * j + i))
            center = x + dist * cos(a), y + dist * sin(a)
            c.line(center, (center[0] + 13 * cos(a), center[1] + 13 * sin(a)), tint(GOLD, fade), 2)
        if not i:
            for j in range(8):
                c.arc(x, y, 90 + 575 * age, j / 8, 0.116, tint(ACCENTS[mission], fade), 2)
    if scale and seconds < 0.19:
        c.shade(round(120 * scale * (1 - seconds / 0.19)), WHITE)
    for j in range(68):
        age = seconds - 0.04 * (j % 11)
        if age <= 0:
            continue
        angle = j * 2.4
        speed = 140 + 390 * (j % 17) / 17
        x = 640 + (-1) ** j * (j % 11) * 45 + age * speed * cos(angle)
        y = 159 + age * speed * sin(angle) + scroll
        fragment(c, x, y, angle + age * (5 + j % 7), 4 + j % 11, max(0.2, 1 - age))
