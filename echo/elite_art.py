"""Elite squad silhouettes, projected defenses and attack telegraphs."""

from functools import lru_cache
from math import cos, hypot, sin

import pygame as pg

from . import fleet
from .elite import COVER_H, COVER_W, MINE_R, SQUADS, UNIT_R, Elite, Unit
from .escort_art import countdown
from .graphics import DARK, ORANGE, WHITE, Canvas, Color, Point, px, tint
from .sim import HZ, Shot
from .skies import sky

ICE = (128, 191, 255)
AMBER = (255, 200, 73)
PINK = (255, 79, 133)
COLORS = {"carrier": ICE, "layer": AMBER, "interceptor": PINK}


@lru_cache(maxsize=3)
def _hull(kind: str) -> pg.Surface:
    """Paint mirrored armor at eight pixels per field unit for the close-up flyby."""
    shape = pg.Surface((512, 512), pg.SRCALPHA)
    color = COLORS[kind]
    steel, dark = (125, 146, 170), (29, 38, 56)

    def panel(col: Color, *points: tuple[int, int]) -> None:
        pg.draw.polygon(shape, col, [(256 + 8 * side * x, 256 + 8 * y) for x, y in points])

    def disc(x: int, y: int, radius: float, col: Color) -> None:
        pg.draw.circle(shape, col, (256 + 8 * side * x, 256 + 8 * y), round(8 * radius))

    for side in (-1, 1):
        # Broad generator arms, a pair of armored mine drums or swept vanes.
        if kind == "carrier":
            panel(DARK, (0, -17), (20, -19), (30, -4), (26, 16), (14, 20), (9, 12), (0, 13))
            panel(steel, (0, -13), (17, -16), (25, -5), (21, 9), (0, 10))
            panel(dark, (4, -8), (19, -12), (23, -4), (18, 9), (4, 9))
            panel(ICE, (16, -19), (23, -15), (29, -3), (24, 14), (15, 18), (12, 11), (17, 3))
            panel((38, 78, 139), (25, -9), (27, -4), (23, 13), (16, 16), (20, 4))
            panel(WHITE, (16, -19), (22, -15), (19, -2), (16, 1))
            panel(steel, (0, -18), (9, -13), (13, -4), (8, 14), (0, 18))
            panel((43, 66, 99), (0, -16), (6, -12), (10, -5), (7, 10), (0, 15))
            panel(ICE, (0, -10), (7, -5), (7, 6), (0, 12))
            panel(DARK, (0, -7), (5, -3), (5, 5), (0, 9))
            panel(WHITE, (0, -4), (3, -2), (3, 4), (0, 6))
            for y in (-3, 1, 5):
                panel(dark, (21, y), (27, y - 2), (26, y), (20, y + 2))
            disc(18, 12, 1.5, dark)
            disc(18, 12, 0.7, WHITE)
        elif kind == "layer":
            panel(DARK, (0, -23), (10, -23), (24, -14), (23, 15), (12, 21), (0, 14))
            panel(steel, (0, -20), (9, -21), (22, -12), (19, 9), (0, 10))
            panel(dark, (0, -18), (9, -19), (14, -11), (10, 9), (0, 17))
            panel(AMBER, (11, -18), (20, -15), (24, -9), (24, 9), (20, 14), (11, 11), (8, -12))
            for y in (-13, -6, 1):
                panel((97, 55, 17), (14, y), (23, y + 4), (23, y + 8), (14, y + 4))
            panel(WHITE, (12, -18), (15, -15), (14, 6), (11, -9))
            for size, shade in ((11, DARK), (9, steel), (7, dark), (5, AMBER), (3, DARK)):
                disc(13, 10, size, shade)
            for x, y in ((13, 2), (5, 10), (13, 18), (21, 10)):
                disc(x, y, 0.9, WHITE)
            panel(AMBER, (0, -14), (6, -10), (4, -2), (0, 0))
            panel(WHITE, (0, -12), (4, -9), (0, -5))
            panel(ORANGE, (0, 0), (5, 7), (0, 14))
        else:
            panel(DARK, (0, -17), (8, -13), (25, -25), (20, -1), (11, 8), (0, 28))
            panel(steel, (5, -7), (24, -23), (18, -1), (6, 10))
            panel((92, 29, 64), (6, -6), (22, -20), (14, 1), (7, 10))
            panel(PINK, (9, -7), (23, -22), (17, -5), (11, 0))
            panel(WHITE, (13, -10), (23, -22), (19, -13))
            panel(PINK, (0, -15), (7, -10), (10, 3), (0, 25))
            panel((95, 24, 53), (0, -13), (6, -7), (7, 5), (0, 21))
            panel(WHITE, (0, -8), (4, -3), (0, 13))
            panel((255, 165, 115), (0, -5), (3, -2), (0, 6))
            panel((222, 37, 91), (7, 2), (3, 13), (1, 18), (4, 6))
            panel(WHITE, (16, 0), (18, -3), (12, 5), (8, 8))
        for y in (-10, -6, -2):
            panel(dark, (9, y), (13, y - 2), (13, y), (9, y + 2))
        panel(color, (5, -18), (12, -18), (12, -14), (5, -14))
        panel(WHITE, (6, -18), (10, -18), (10, -16), (6, -16))
    # Grade the lower facets into shadow, keeping the engine rims bright.
    for row in range(128, 512):
        light = 255 - (row - 128) // 5
        shape.fill((light, light, min(255, light + 15)), (0, row, 512, 1), pg.BLEND_RGB_MULT)
    return shape


@lru_cache(maxsize=9)
def _sprite(kind: str, size: int) -> pg.Surface:
    return pg.transform.smoothscale(_hull(kind), px(size, size))


def _ship(c: Canvas, kind: str, x: float, y: float, t: float, scale: int = 1) -> None:
    color = COLORS[kind]
    for side in (-1, 1):
        u, v = x + 8 * side * scale, y - 16 * scale
        length = (15 + 3 * sin(28 * t + side)) * scale
        c.glow(u, v, 21 * scale, tint(color, 0.5))
        c.poly([(u - 2 * scale, v), (u, v - length), (u + 2 * scale, v)], color)
    c.img(_sprite(kind, 64 * scale), x, y)


def _shield(c: Canvas, source: Point, center: Point) -> None:
    """The bright solid rectangle is the only part that stops shots."""
    x, y = center
    left, top = x - COVER_W / 2, y - COVER_H / 2
    for edge in (left, left + COVER_W):
        c.line(source, (edge, top), tint(ICE, 0.62), 1.4)
        c.glow(edge, y, 41, (23, 52, 105))
    c.box(left, top, COVER_W, COVER_H, (20, 55, 114))
    c.box(left, top, COVER_W, COVER_H, ICE, 2)
    c.stripes(left + 5, y, ICE, int((COVER_W - 10) / 5.4), 9)
    c.line((left, top + COVER_H), (left + COVER_W, top + COVER_H), WHITE, 1.5)


def _mine(c: Canvas, x: float, y: float, r: float, charge: float, active: bool) -> None:
    color = ORANGE if active else AMBER
    c.arc(x, y, r, 0, 1, DARK, 5)
    c.arc(x, y, r, 0, 1, color, 2)
    c.arc(x, y, r - 5, 0, charge, WHITE if active else ORANGE, 3)
    if active:
        c.glow(x, y, 136, (234, 57, 8))
        for i in range(12):
            c.arc(x, y, r - 10, i / 12, 0.058, WHITE, 4)
    else:
        c.glow(x, y, 62, (142, 57, 4))
        c.disc(x, y, MINE_R, DARK)
        c.disc(x, y, MINE_R, AMBER, 2)
        for i in range(8):
            c.arc(x, y, MINE_R + 2, i / 8, 0.04, AMBER, 5)
        c.diamond(x, y, 11, ORANGE)
        c.diamond(x, y, 6, WHITE)


def _sight(c: Canvas, a: Point, b: Point, color: Color) -> None:
    x, y = a
    dx, dy = b[0] - x, b[1] - y
    n = max(1, round(hypot(dx, dy) / 16))
    for i in range(n):
        start = x + dx * i / n, y + dy * i / n
        end = x + dx * (i + 0.6) / n, y + dy * (i + 0.6) / n
        c.line(start, end, DARK, 4)
        c.line(start, end, color, 2)


def _approach(c: Canvas, unit: Unit) -> None:
    color = COLORS[unit.kind]
    x, y = unit.end
    _sight(c, (unit.x, unit.y), unit.end, color)
    for sign in (-1, 1):
        c.line((x + sign * 11, y - 9), (x, y + 2), color, 2)
    if unit.kind == "carrier":
        c.diamond(x, y, UNIT_R, color, 1.5)
    elif unit.kind == "layer":
        c.arc(x, y, MINE_R, 0, 1, color, 1.5)


def _attack(c: Canvas, u: Unit, tick: int) -> None:
    x, y = u.x, u.y
    remaining = countdown(u.fire - tick)
    if u.cover:
        _shield(c, (x, y), u.cover)
        name = "SHIELD"
    elif u.aim:
        _sight(c, (x, y), u.aim, PINK)
        charge = (tick - u.arrive) / (u.fire - u.arrive)
        c.arc(*u.aim, 32, 0, 1, DARK, 5)
        c.arc(*u.aim, 32, 0, 1, PINK, 2)
        c.arc(*u.aim, 32, 0, charge, WHITE, 3)
        for dx in (-1, 1):
            for dy in (-1, 1):
                c.line(
                    (u.aim[0] + dx * 30, u.aim[1] + dy * 30),
                    (u.aim[0] + dx * 17, u.aim[1] + dy * 17),
                    PINK,
                    3,
                )
        name = f"E{u.owner} LOCK" if u.owner else "PILOT"
    elif u.kind == "layer":
        name = "DROP"
    else:
        return
    c.box(x - 76, y - 64, 152, 23, DARK)
    c.mono(f"{name}  {remaining}", x, y - 52, COLORS[u.kind], 14, "center")


def squad(c: Canvas, g: Elite, reduced: bool) -> None:
    """Draw defenses and frozen locks from the same geometry used to test impacts."""
    for u in g.units:
        if g.tick < u.arrive:
            _approach(c, u)
        elif g.tick < u.fire:
            _attack(c, u, g.tick)
    for u in g.units:
        _ship(c, u.kind, u.x, u.y, 0 if reduced else g.tick / HZ)
        c.box(u.x - 23, u.y + 26, 46, 6, DARK)
        c.box(u.x - 22, u.y + 27, 44 * u.hp / u.max_hp, 4, COLORS[u.kind])
    for m in g.mines:
        _mine(c, m.x, m.y, m.radius, min(1, (g.tick - m.start) / (m.end - m.start)), m.active)
        label = "BLAST" if m.active else "MINE  " + countdown(m.end - g.tick)
        top = m.y - m.radius - 18
        c.box(m.x - 68, top - 11, 136, 23, DARK)
        c.mono(label, m.x, top, ORANGE if m.active else AMBER, 15, "center")
        if not m.active:
            for i in range(m.hp):
                c.box(m.x - 10 + i * 8, m.y + 26, 5, 4, WHITE)


def crossfire(c: Canvas, bullet: Shot) -> None:
    """Continue the flankers' pink sight line as a short tracer behind each shot."""
    x, y = bullet.x, bullet.y
    c.glow(x, y, 30, (168, 22, 67))
    c.line((x, y), (x - bullet.vx * 0.05, y - bullet.vy * 0.05), PINK, 3)
    c.disc(x, y, 11, DARK)
    c.disc(x, y, 9, PINK)
    c.diamond(x, y, 6, WHITE)


@lru_cache(maxsize=1)
def _stage() -> Canvas:
    return Canvas()


def preview(mission: int, seconds: float, width: int, height: int) -> pg.Surface:
    """Dispatch the selected flagship's complement into the foreground."""
    c, t = _stage(), seconds
    sky(c, mission, t)
    y = 184 + 12 * sin(t * 0.62)
    fleet.hull(c, mission, t, y)
    for sign, side in ((-1, "l"), (1, "r")):
        c.img(fleet.armor(mission, "door_" + side), 640 + sign * 26, y)
        c.glow(640 + sign * 417, y + 39, 75, (165, 52, 21))
    c.glow(640, y, 92, (142, 37, 11))
    c.img(fleet.armor(mission, "turret"), 640, y + 90)
    c.shade(64)
    spec = SQUADS[mission]
    roles = list(dict.fromkeys(d.kind for d in (*spec.approach, *spec.linked, *spec.breach)))
    if "interceptor" in roles:
        roles.remove("interceptor")
        roles = ["interceptor", *roles, "interceptor"]
    for index, kind in enumerate(roles):
        phase = t * 1.15 + index
        offset = (index + 0.5) / len(roles) - 0.5
        u = 640 + offset * (1120 + 115 * cos(phase)) + 30 * sin(phase)
        v = 350 + 12 * cos(phase) + 35 * abs(offset)
        if kind == "carrier":
            _shield(c, (u, v), (u - 102, v + 77))
        elif kind == "layer":
            age = (t % 3) / 3
            _mine(c, u + 40 * sin(phase), v + 36 + age * 68, 36, age, False)
        _ship(c, kind, u, v, t, 3)
    height_in_field = 1280 * height / width
    crop = pg.Rect(px(0, 278 - height_in_field / 2), px(1280, height_in_field))
    return pg.transform.smoothscale(c.screen.subsurface(crop), px(width, height))
