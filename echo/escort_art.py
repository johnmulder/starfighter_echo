"""The Kestrel rescue launch, raider approach warnings and escort HUD."""

from functools import lru_cache
from math import atan2, ceil, degrees, hypot, sin
from random import Random
from typing import TYPE_CHECKING

import pygame as pg

from .convoy import DIVE, LANES, SIDES, STAGING_Y, Convoy, route
from .graphics import (
    DARK,
    DIM,
    ECHO,
    GOLD,
    LINE,
    ORANGE,
    TEAL,
    WHITE,
    Canvas,
    sprite,
    tint,
)
from .sim import HZ, LIMIT

if TYPE_CHECKING:
    from .ui import Interface

MINT = (110, 255, 195)


@lru_cache(maxsize=1)
def backdrop() -> pg.Surface:
    """The edge of the debris belt, looking back toward Lumen."""
    c = Canvas()
    c.screen.blit(pg.transform.flip(sprite("orbit"), True, False), (0, 0))
    c.screen.fill((171, 136, 202), special_flags=pg.BLEND_RGB_MULT)
    c.glow(825, 222, 392, (89, 49, 74))
    c.glow(779, 147, 172, (92, 76, 86))
    c.disc(840, 193, 87, (119, 88, 94))
    c.disc(840, 193, 86, (17, 18, 37))
    c.glow(776, 135, 83, (93, 54, 39))
    # An inclined trail of wrecks passes in front of the moon.
    rng = Random(523)
    for i in range(1040):
        x = rng.uniform(0, 1280)
        y = rng.gauss(390 - 0.23 * x, 17 if i < 940 else 55)
        r = rng.uniform(0.6, 2.6)
        c.line((x, y), (x + 2 * r, y - 0.5 * r), (5, 9, 16), r)
        c.line((x, y), (x + r, y - r * 0.4), tint((170, 143, 124), rng.random()))
    for i in range(23):
        x = rng.uniform(0, 1280)
        y = rng.gauss(390 - 0.23 * x, 24)
        hull = sprite(rng.choice(("wing_l", "wing_r", "door_r", "pilot3")))
        piece = pg.transform.rotozoom(hull, rng.randrange(360), 0.055 + 0.21 * rng.random() ** 3)
        piece.fill((51, 44, 60), special_flags=pg.BLEND_RGB_MULT)
        c.img(piece, x, y)
    return c.screen


def kestrel(c: Canvas, x: float, y: float, scale: float, t: float) -> None:
    """Draw the launch heading right, 120 field units long at unit scale."""
    # Cinema itself draws the gameplay ghosts from Scene.
    from .cinema import art, exhaust, resized

    plume = resized(exhaust((38, 194, 151)), scale * (0.245 + 0.012 * sin(27 * t)))
    for dx, dy in ((-57, 31.5), (-48, -5)):
        a, b = x + dx * scale, y + dy * scale
        c.img(plume, a - 23 * scale, b + 6 * scale, True)
        c.glow(a, b, 39, (22, 139, 103))
    c.img(resized(art("kestrel"), scale / 6.4), x, y)
    c.glow(x + 45 * scale, y - 20 * scale, 22, (40, 135, 96))


def crossing(c: Canvas, g: Convoy, reduced: bool) -> None:
    """Trace Kestrel's course and each raider's dive to the actual impact point."""
    for tick in range(0, LIMIT, HZ):
        col = (41, 83, 88) if tick < g.tick else (81, 153, 135)
        c.line(route(tick), route(tick + HZ // 2), col, 1.4)
        if tick % (10 * HZ) == 0:
            c.diamond(*route(tick), 4, col, 1.4)
    x, y = g.ship
    if g.tick < LIMIT - 5 * HZ:
        dock_x, dock_y = route(LIMIT)
        c.diamond(dock_x, dock_y, 10, MINT, 2)
        c.mono("DOCK", dock_x, dock_y + 26, MINT, 13, "center", 2)
    for r in g.raiders:
        u, v = route(r.due)
        ax = r.x if r.due - g.tick <= DIVE else LANES[r.lane]
        dx, dy = u - ax, v - max(STAGING_Y, r.y)
        n = max(1, round(hypot(dx, dy) / 17))
        col = ORANGE if r.due - g.tick <= DIVE else (174, 78, 45)
        for i in range(n):
            c.line(
                (u - dx * i / n, v - dy * i / n),
                (u - dx * (i + 0.58) / n, v - dy * (i + 0.58) / n),
                col,
                1.5,
            )
    kestrel(c, x, y, 1, 0 if reduced else g.tick / HZ)
    hurt = g.last_hit and g.tick - g.last_hit[0] < HZ
    col = ORANGE if hurt else MINT
    for i in (-1, 1):
        for j in (-1, 1):
            a, b = x + i * 67, y + 4 + j * 38
            c.line((a, b), (a - 12 * i, b), col, 2)
            c.line((a, b), (a, b - 10 * j), col, 2)
    for r in g.raiders:
        u, v = route(r.due)
        remaining = r.due - g.tick
        angle = degrees(atan2(u - r.x, v - r.y)) if remaining <= DIVE else 0.0
        c.glow(r.x, r.y, 62, (166, 36, 5))
        c.img(pg.transform.rotozoom(sprite("salvager"), angle, 1.3), r.x, r.y)
        c.arc(r.x, r.y, 34, 0, 1, DARK, 5)
        c.arc(r.x, r.y, 34, 0, r.hp / r.max_hp, ORANGE, 3)


def countdown(ticks: int) -> str:
    """Keep one tenth on the clock until the actual event tick."""
    return f"{ceil(ticks * 10 / HZ) / 10:.1f} s"


def warnings(c: Canvas, g: Convoy) -> None:
    """Anchor clocks to the firing lanes, even while the raiders converge."""
    x, y = g.ship
    hurt = g.last_hit and g.tick - g.last_hit[0] < HZ
    c.box(x - 46, y + 43, 92, 20, DARK)
    label = "DOCKED" if g.outcome == "won" else "KESTREL" if g.hull else "LOST"
    c.mono(label, x, y + 53, ORANGE if hurt else MINT, 13, "center", 2)
    wave = g.next_wave
    for lane, x in enumerate(LANES):
        raider = next((r for r in g.raiders if r.lane == lane), None)
        if raider:
            ticks = raider.due - g.tick
            name = "DIVE" if ticks <= DIVE else SIDES[lane].upper()
            col = ORANGE if ticks <= DIVE else GOLD
        elif wave and wave[0] - g.tick <= 2 * HZ and lane in wave[1]:
            ticks = wave[0] - g.tick
            name, col = "INBOUND", DIM
        else:
            continue
        c.box(x - 81, 82, 162, 26, DARK)
        c.mono(f"{name}  {countdown(ticks)}", x, 95, col, 14, "center")
        c.poly([(x - 7, 111), (x + 7, 111), (x, 118)], col)
        # Duplicate the lane center just below the pilot's flight envelope.
        c.line((x - 22, 659), (x + 22, 659), col, 1.4)
        c.line((x, 653), (x, 663), col, 2)


def draw_convoy(ui: "Interface", g: Convoy) -> None:
    """Keep target warnings and recording lifetimes visible during radio calls."""
    c, a = ui.c, ui.a
    c.box(0, 0, 1280, 69, DARK)
    c.box(0, 67, 1280, 2, LINE)
    c.box(0, 67, 1280 * g.tick / LIMIT, 2, MINT)
    col = ORANGE if g.hull == 1 else MINT
    c.mono("KESTREL", 24, 21, col, 15, tracking=2)
    c.mono(f"{g.hull} / {g.max_hull}", 213, 21, WHITE, 15, "right")
    size = 194 / g.max_hull
    for i in range(g.max_hull):
        c.box(24 + i * size, 39, size - 5, 10, col if i < g.hull else LINE)
    c.box(235, 14, 1, 40, LINE)
    c.mono("ELAPSED", 259, 21, TEAL, 14, tracking=2)
    c.text(f"{g.tick / HZ:05.2f} s", 258, 46, 25, WHITE, "display")
    status = "TAKEOVER  /  UNSCORED" if a.tactics else f"THE CONVOY  /  FLIGHT {a.flight_no:02}"
    if a.tactics and a.tactics.moment:
        status = ui.moment_status()
    elif a.settings.assisted and not a.tactics:
        status = f"FLIGHT {a.flight_no:02}  /  ASSIST {a.flight_speed}%"
    if not g.difficulty:
        status += f"  /  SHIELD {g.shields}"
    c.text(status, 395, 21, 13, TEAL, "mono", tracking=1, max_w=313)
    if a.tactics and a.tactics.moment:
        hint = a.tactics.moment.goal
    elif g.last_hit and g.tick - g.last_hit[0] < HZ:
        hint = f"Hull hit from the {SIDES[g.last_hit[1]].lower()}."
    elif slot := next(
        (i for i, tr in enumerate(g.echoes, 1) if 0 < tr.duration - g.tick < 2 * HZ), None
    ):
        hint = f"Echo {slot} fading. Watch for a gap."
    elif g.raiders:
        hint = "Focus fire on the ringed raiders."
    elif not g.next_wave:
        hint = "Keep clear of escort fire until docking."
    else:
        hint = "Watch the marked lanes."
    c.text(hint, 395, 45, 18, WHITE, max_w=313)
    for i in range(3):
        x = 730 + i * 180
        tr = g.echoes[i] if i < len(g.echoes) else None
        color = ECHO[i + 1] if tr and g.tick < tr.duration else DIM
        c.stripes(x, 22, color, i + 1, 8)
        c.mono(f"E{i + 1}", x + 22, 22, color, 14)
        c.box(x, 42, 155, 4, LINE)
        label = "EMPTY"
        if tr:
            label = countdown(tr.duration - g.tick) if tr.duration > g.tick else "FADED"
            c.box(x, 42, 155 * tr.duration / LIMIT, 4, color)
            c.box(x + 155 * g.tick / LIMIT, 37, 1, 14, WHITE)
        c.mono(label, x + 155, 22, color, 14, "right")
    c.shade(218, DARK, 0, 671, 1280, 49)
    call = a.radio.message(g) if a.settings.story and not a.tactics else None
    if a.tactics and a.tactics.moment:
        ui.moment_controls(g)
    elif a.tactics:
        end = c.key(ui.key("rewind"), 23, 695, "Retry from takeover")
        c.key(ui.key("pause"), end, 695, "Pause / leave")
    elif call:
        speaker, text = call
        c.mono(speaker, 24, 695, GOLD if speaker == "MARA" else TEAL, 15)
        c.text(text, 88, 695, 19, WHITE, max_w=790)
    else:
        end = c.key(ui.key("fire"), 23, 695, "Hold to stop" if a.settings.auto_fire else "Fire")
        end = c.key(ui.key("focus"), end, 695, "Focus")
        end = c.key(ui.key("rewind"), end, 695, "Hold to rewind")
        c.key(ui.key("pause"), end, 695, "Pause")
    wave = g.next_wave
    if wave:
        at, lanes = wave
        label = "ALL LANES" if len(lanes) == 3 else " + ".join(SIDES[i].upper() for i in lanes)
        c.mono(f"NEXT  /  {label}  {countdown(at - g.tick)}", 1256, 695, GOLD, 15, "right")
    else:
        c.mono(f"DOCK IN   {countdown(LIMIT - g.tick)}", 1256, 695, MINT, 15, "right")
