"""Echo Trials range, board previews and in-flight timing cues."""

from functools import lru_cache
from math import cos, sin, tau
from typing import TYPE_CHECKING

import pygame as pg

from .escort_art import MINT, countdown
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
    px,
    sprite,
    tint,
)
from .sim import HZ
from .trials import BLOCK_H, BLOCK_Y, CENTER, FUSE_R, LEFT, RIGHT, TARGET_R, TARGET_Y, Trial

if TYPE_CHECKING:
    from .ui import Interface


@lru_cache(maxsize=4)
def backdrop(group: int) -> pg.Surface:
    """Each set of three trials looks out from a different orbital quadrant."""
    c = Canvas()
    color = (TEAL, (184, 150, 255), MINT, (255, 148, 96))[group]
    c.screen.blit(pg.transform.flip(sprite("orbit"), bool(group % 2), group >= 2), (0, 0))
    c.screen.fill(tint(color, 0.76), special_flags=pg.BLEND_RGB_MULT)
    x, y = (140 if group % 2 else 1140), (410 if group >= 2 else 330)
    c.glow(x, y, 360, tint(color, 0.55))
    c.disc(x, y, 73, tint(color, 0.75))
    c.disc(x, y, 72, (5, 10, 20))
    c.glow(x - 58, y + 43, 120, tint(color, 0.46))
    c.glow(x - 58, y + 43, 28, tint(color, 0.64))
    # Range-finding marks are faint enough to sit behind the shot paths.
    for u in range(40, 1280, 80):
        for v in range(92, 701, 80):
            c.line((u - 3, v), (u + 3, v), LINE)
            c.line((u, v - 3), (u, v + 3), LINE)
    for v in range(85, 663, 12):
        for u, sign in ((12, 1), (1268, -1)):
            length = 13 if (v - 85) % 60 == 0 else 5
            c.line((u, v), (u + sign * length, v), LINE)
    return c.screen


def _target(c: Canvas, g: Trial, x: int, lit: bool, motion: float, labels: bool) -> None:
    y, r = TARGET_Y, TARGET_R
    wave = g.wave
    if g.sync == wave.hold:
        color, name = MINT, "SYNCED"
    elif g.outcome == "timeout":
        color, name = ORANGE, "CLOSED"
    elif not g.powered:
        color, name = ORANGE, "LOCKED"
    elif labels and g.tick < wave.start:
        color, name = DIM, "WAIT  " + countdown(wave.start - g.tick)
    else:
        color = MINT if lit else GOLD
        name = ("ENDS  " if lit else "OPEN  ") + countdown(max(1, wave.end - g.tick))
    # The solid ring marks the exact hit radius. The four outer shoes rotate
    # independently of the clock so reduced motion retains the full timing cue.
    c.glow(x, y, 118, tint(color, 0.65 if lit else 0.32))
    c.disc(x, y, r + 10, DARK)
    c.disc(x, y, r + 10, LINE, 2)
    for i in range(4):
        start = i / 4 + motion * 0.055
        c.arc(x, y, r + 10, start + 0.03, 0.19, tint(color, 0.42), 6)
        c.arc(x, y, r + 13, start + 0.03, 0.19, color, 1.5)
        a = tau * start
        c.disc(x + (r + 10) * sin(a), y - (r + 10) * cos(a), 2, WHITE)
    c.disc(x, y, r, tint(color, 0.45 if lit else 0.16))
    c.disc(x, y, r, color, 3)
    if lit:
        c.line((x - 13, y), (x - 4, y + 10), WHITE, 4)
        c.line((x - 4, y + 10), (x + 15, y - 10), WHITE, 4)
    elif not g.powered:
        c.disc(x, y - 6, 8, color, 3)
        c.box(x - 11, y - 4, 22, 16, color)
        c.disc(x, y + 3, 3, DARK)
    elif not labels or (g.tick >= wave.start and g.outcome != "timeout"):
        c.diamond(x, y, 17, GOLD, 2)
        c.diamond(x, y, 6, WHITE)
    else:
        for d in (-10, 10):
            c.line((x + d, y - 10), (x - d, y + 10), color, 3)
    if labels:
        c.box(x - 71, 86, 142, 26, DARK)
        c.mono(name, x, 99, color, 15, "center")
        c.poly([(x - 6, 114), (x + 6, 114), (x, 120)], color)


def _block(c: Canvas, center: float, width: int) -> None:
    left, top = center - width / 2, BLOCK_Y - BLOCK_H / 2
    c.box(left, top, width, BLOCK_H, DARK)
    c.box(left, top, width, BLOCK_H, DIM, 1.5)
    c.stripes(left + 6, BLOCK_Y, LINE, int((width - 12) // 6), 10)
    for x in (left, left + width - 4):
        c.box(x, top, 4, BLOCK_H, WHITE)
        c.glow(x, BLOCK_Y, 26, (50, 79, 106))


def _hazards(c: Canvas, g: Trial, labels: bool) -> None:
    for field in g.spec.fields:
        if g.tick > field.end:
            continue
        x, r = field.x, field.radius
        active = field.start <= g.tick
        color = ORANGE if active else GOLD
        if active:
            c.shade(96, (167, 28, 14), x - r, 298, r * 2, 373)
            for y in range(315, 671, 24):
                c.line((x - r, y), (x + r, y - 16), (124, 55, 34), 1.4)
        for edge in (x - r, x + r):
            if active:
                c.line((edge, 298), (edge, 671), color, 2)
            else:
                for y in range(298, 671, 22):
                    c.line((edge, y), (edge, y + 10), color, 1.5)
        if labels:
            name = (
                "LETHAL  " + countdown(max(1, field.end - g.tick))
                if active
                else "LIVE IN  " + countdown(field.start - g.tick)
            )
            c.box(x - 78, 274, 156, 24, DARK)
            c.mono(name, x, 286, color, 15, "center")
    if g.spec.fuse:
        x, y = g.spec.fuse
        c.glow(x, y, 104, (147, 35, 11))
        c.disc(x, y, FUSE_R, DARK)
        c.disc(x, y, FUSE_R, ORANGE, 3)
        for i in range(12):
            c.arc(x, y, FUSE_R - 7, i / 12, 0.055, ORANGE, 3)
        c.poly(
            [
                (x + 5, y - 22),
                (x - 14, y + 3),
                (x - 2, y + 3),
                (x - 6, y + 22),
                (x + 15, y - 4),
                (x + 2, y - 4),
            ],
            GOLD,
        )
        if labels:
            # Leave the shot path clear when a target sits above the fuse.
            aside = x - 142 if x == LEFT else x + 142
            c.box(aside - 84, y - 13, 168, 26, DARK)
            c.mono("FUSE  /  LETHAL", aside, y, ORANGE, 15, "center")


def field(c: Canvas, g: Trial, reduced: bool, *, labels: bool = True) -> None:
    """All geometry and countdowns follow simulation ticks, including replay seeks."""
    _hazards(c, g, labels)
    for x, lit in zip(g.wave.targets, g.lights, strict=True):
        _target(c, g, x, lit, 0 if reduced else g.tick / HZ, labels)
    for center, width in g.blocks:
        _block(c, center, width)


def instruments(c: Canvas, g: Trial) -> None:
    """Keep wave and ammo readouts above the outermost shot paths."""
    c.shade(174, DARK, 29, 131, 138, 82)
    c.mono(f"WAVE  {g.phase + 1}/{len(g.spec.waves)}", 38, 151, TEAL, 15)
    c.mono(f"SYNC  {g.wave.hold / HZ:g} s", 38, 177, WHITE, 15)
    c.box(38, 197, 119, 5, LINE)
    c.box(38, 197, 119 * g.sync / g.wave.hold, 5, MINT)
    if g.spec.ammo:
        c.shade(174, DARK, 1111, 131, 138, 82)
        c.mono("VOLLEYS", 1240, 151, GOLD, 15, "right")
        c.mono(f"{g.ammo} / {g.spec.ammo}", 1240, 177, WHITE if g.ammo else ORANGE, 16, "right")
        c.box(1121, 197, 119, 5, LINE)
        c.box(1121, 197, 119 * g.ammo / g.spec.ammo, 5, GOLD)


@lru_cache(maxsize=12)
def preview(index: int, width: int, height: int) -> pg.Surface:
    """First wave in the board's viewport, in field units."""
    c = Canvas()
    g = Trial(index)
    c.screen.blit(backdrop(index // 3), (0, 0))
    field(c, g, True, labels=False)
    c.img(sprite("pilot3"), g.pilot.x, g.pilot.y)
    # Render a central strip with the same aspect ratio as the destination.
    w, h = min(1280, 720 * width / height), min(720, 1280 * height / width)
    area = pg.Rect((0, 0), px(w, h))
    area.center = c.screen.get_rect().center
    return pg.transform.smoothscale(c.screen.subsurface(area), px(width, height))


def draw_trial(ui: "Interface", g: Trial) -> None:
    """Show the active trial, remaining recording lifetimes and bound controls."""
    c, a = ui.c, ui.a
    c.box(0, 0, 1280, 70, DARK)
    c.box(0, 68, 1280, 2, LINE)
    c.box(0, 68, 1280 * g.tick / g.spec.limit, 2, TEAL)
    c.text(f"{g.tick / HZ:05.2f}", 23, 33, 30, WHITE, "display")
    c.mono(f"/ {g.spec.limit / HZ:g}s", 136, 37, DIM, 15)
    c.box(214, 14, 1, 40, LINE)
    status = "TAKEOVER  /  UNSCORED" if a.tactics else f"FLIGHT {a.flight_no:02}"
    goal = g.spec.goal
    if g.missed:
        if a.tactics:
            goal = "Missed wave. Retry from takeover to clear."
        elif g.spec.slots:
            status = "MISSED WAVE  /  RECORDING"
            goal = "Keep flying or rewind to save this route."
        else:
            goal = "Missed wave. Rewind to retry."
    c.text(
        f"{g.index + 1:02}  /  {g.spec.name.upper()}  /  {status}",
        238,
        21,
        14,
        GOLD if g.missed else TEAL,
        "mono",
        tracking=1,
        max_w=460,
    )
    c.text(goal, 238, 46, 18, WHITE, max_w=460)
    for i in range(g.spec.slots):
        x = 1092 - (g.spec.slots - 1 - i) * 182
        track = g.echoes[i] if i < len(g.echoes) else None
        color = ECHO[i + 1] if track and g.tick < track.duration else DIM
        c.stripes(x, 23, color, i + 1, 8)
        c.mono(f"E{i + 1}", x + 22, 23, color, 14)
        c.box(x, 43, 160, 4, LINE)
        label = "EMPTY"
        if track:
            label = countdown(track.duration - g.tick) if g.tick < track.duration else "FADED"
            c.box(x, 43, 160 * track.duration / g.spec.limit, 4, color)
            c.box(x + 160 * g.tick / g.spec.limit, 38, 1, 14, WHITE)
        c.mono(label, x + 160, 23, color, 14, "right")
    c.shade(220, DARK, 0, 671, 1280, 49)
    x_end = c.key(ui.key("fire"), 23, 695, "Hold to stop" if a.settings.auto_fire else "Fire")
    x_end = c.key(ui.key("focus"), x_end, 695, "Focus")
    rewind = "Retry from takeover" if a.tactics else "Hold to rewind"
    x_end = c.key(ui.key("rewind"), x_end, 695, rewind)
    x_end = c.key(ui.key("pause"), x_end, 695, "Pause / leave" if a.tactics else "Pause")
    if g.phase + 1 < len(g.spec.waves):
        upcoming = g.spec.waves[g.phase + 1]
        lanes = {LEFT: "LEFT", CENTER: "CENTER", RIGHT: "RIGHT"}
        names = " + ".join(lanes[x] for x in upcoming.targets)
        hint = f"NEXT  /  {names}  AT  {upcoming.start / HZ:g} s"
        color = TEAL
    elif not a.tactics:
        hint = (
            f"MEDAL GOALS  /  {g.spec.par_seconds} s    "
            f"SQUAD VOLLEYS  {g.volleys} / {g.spec.par_volleys}"
        )
        color = DIM if g.missed else GOLD
    else:
        return
    c.text(hint, 1254, 695, 15, color, "mono", "right", tracking=1, max_w=1254 - x_end)
