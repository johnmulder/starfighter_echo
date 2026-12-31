"""Marigold's bridge, passenger deck and Kit's cockpit during the same blackout."""

from bisect import bisect_right
from math import sin

import pygame as pg

from . import bridge, cabin, cockpit, window_lights
from .acting import BLINK, REST, SMILE, WORRIED, actor
from .blackout import AFTER_LINK, AT_LAMP, REVEAL, SIGNAL, Crossing, demonstration
from .cinema import Cinema, art, hologram, resized
from .fleet import ease
from .graphics import DARK, DIM, ECHO, GOLD, LINE, TEAL, WHITE, Point, px, tint
from .sim import CROSS_START, CROSS_X, HZ, SYNC, Pose
from .skies import sky
from .throttle import draw_hand


def _mara(camera: Cinema, t: float, line: float, sample: pg.mixer.Sound | None, mood: int) -> None:
    c = camera.c
    x = 258 + 12 * sin(t / 2)
    size = 742
    c.glow(407, 212, 321, (57, 34, 13))
    actor(c, "MARA", x, -63, size, line, sample=sample, rest=mood, reduced=camera.settings.reduced)
    bridge.headset(c, x - size * 0.2, -63 + size * 0.414, size, 0)


def _switch(camera: Cinema, lit: bool, t: float, release: float) -> None:
    """Mara's orange sleeve at the manual switch, distinct from Sol's blue glove."""
    c = camera.c
    c.poly([(0, 418), (508, 386), (580, 523), (0, 523)], bridge.STEEL)
    c.line((0, 421), (508, 389), bridge.RIM, 3)
    c.box(44, 435, 377, 63, DARK)
    c.mono("BOW", 64, 467, GOLD, 16, tracking=2)
    c.box(118, 443, 142, 48, LINE)
    c.box(125, 450, 128, 34, DARK)
    y = 443 if lit else 431
    c.box(132, y, 114, 36, bridge.RIM)
    c.box(132, y + 6, 114, 30, bridge.STEEL)
    c.box(137, y + 26, 104, 5, GOLD if lit else LINE)
    if lit and camera.settings.flashes:
        c.glow(170, 448, 106, (153, 61, 9))
    hold = ease((t - 10.3) / 1.82) * (1 - ease(release / 0.47))
    draw_hand(c, 226 + 34 * (1 - hold), y + 7 + 212 * (1 - hold), 0.37 + 0.08 * hold)


def _project(p: Pose) -> Point:
    return 592 + p.x * 0.49, 292 + (p.y - 305) * 0.41


def _flight(camera: Cinema, film: Crossing, t: float, tick: int) -> None:
    """Keep the bow and pilot in view together. Only the recorded paths move across the line."""
    c = camera.c
    active = film.lit(tick)
    crossed = tick >= film.crossed
    linked = tick >= film.opened
    x, y = 845 + 13 * (t - 12), 178 - 1.2 * (t - 12)
    s = 0.33
    for jet_x, jet_y in ((23, 238), (40, 271)):
        camera.plume(x + (jet_x - 320) * s * 2, y + (jet_y - 160) * s * 2, 85, t, (36, 108, 162))
    c.img(resized(window_lights.unpowered(), s), x, y)
    bx, by = x + 544 * s, y - 168 * s
    c.disc(bx, by, 5, GOLD)
    if active and camera.settings.flashes:
        c.glow(bx, by, 154, (251, 132, 38))
        c.glow(bx, by, 59, (251, 194, 113))
        c.line((bx - 94, by), (bx + 94, by), GOLD, 2)
        c.disc(bx, by, 9, WHITE)
    c.shade(161, DARK, 560, 253, 720, 270)
    c.line((586, 452), (1232, 452), LINE)
    # The last uninterrupted half-second of simultaneous hits restores radio.
    link = min(1.0, max(0.0, 1 - (film.opened - tick) / SYNC))
    if link:
        c.box(909 - 323 * link, 451, 646 * link, 3, TEAL)
    for i in range(33):
        xx = 592 + i * 19.6
        c.line((xx, 452), (xx, 443 if i % 4 == 0 else 448), DIM)
    gate = _project(Pose(CROSS_X))[0]
    color = TEAL if crossed else GOLD if tick >= CROSS_START else DIM
    for j in range(12):
        c.box(gate - 1, 263 + 15 * j, 2, 8, color)
    for slot in reversed(range(len(film.paths))):
        path = film.paths[slot]
        if tick > len(path):
            continue
        p = path[tick - 1]
        x, y = _project(p)
        # Keep a one-second trail so the crossing remains legible after the turn.
        for age in range(0, HZ, 5):
            a, b = path[tick - 1 - age], path[tick - 6 - age]
            c.line(_project(a), _project(b), tint(ECHO[slot], 1 - age / HZ), 3 if not slot else 2)
        bank = round(4 + p.bank * 4)
        ship = hologram(bank, slot) if slot else art(f"dart{bank}")
        c.glow(x - 23, y, 25, tint(ECHO[slot] if slot else TEAL, 0.65))
        icon = resized(ship, 0.16 if slot else 0.19)
        c.img(icon, x, y)
        if slot:
            # Strengthen the fine scan lines at laptop scale.
            c.img(icon, x, y, add=True)
        if not slot:
            c.mono("KIT", x, y - 42, WHITE, 14, "center", 2)
        elif len(film.paths) == 2 and abs(p.x - film.paths[0][tick - 1].x) > 154:
            c.mono("ECHO", x, y - 42, TEAL, 14, "center", 2)
    c.mono(f"{tick / HZ:05.2f} s", 594, 484, WHITE, 15)
    c.mono("CROSSED" if crossed else "RIGHT LANE", gate, 484, color, 14, "center", 2)
    c.mono("RADIO LIVE" if linked else "JAMMED", 1232, 484, TEAL if linked else GOLD, 15, "right")


def _signal(
    camera: Cinema, film: Crossing, t: float, line: float, sample: pg.mixer.Sound | None
) -> None:
    c = camera.c
    tick = film.tick_at(t)
    lit = film.lit(tick)
    linked = tick >= film.opened
    # Cut on the first short flash, then back to the hand holding the third.
    frame = c.screen.get_clip()
    c.screen.set_clip(pg.Rect(px(0, 64), px(554, 459)))
    if SIGNAL[0][0] <= t < CROSS_START / HZ:
        cockpit.pilot(camera, "both", t, line, sample)
    else:
        mood = SMILE if linked else WORRIED
        if not camera.settings.reduced and 0.05 <= t - film.cross_end / HZ < 0.19:
            mood = BLINK
        _mara(camera, t, line, sample if linked else None, mood)
        if not linked:
            _switch(camera, lit, t, t - film.cross_end / HZ)
    if lit and camera.settings.flashes:
        c.glow(432, 244, 284, (103, 52, 13))
    c.screen.set_clip(frame)
    c.box(552, 64, 8, 459, DARK)
    c.box(554, 64, 2, 459, LINE)
    _flight(camera, film, t, tick)


def draw(
    camera: Cinema,
    t: float,
    times: tuple[float, ...],
    crossing: Crossing | None,
    sample: pg.mixer.Sound | None,
) -> None:
    beat = min(len(times) - 2, bisect_right(times, t) - 1)
    contact = times[5]
    if camera.settings.reduced:
        at_gate = (crossing or demonstration()).crossed / HZ if beat == 4 else 0
        t = (1.2, 4.2, 4.9, 8.7, at_gate, contact + 1, times[6] + 1, times[7] + 1, times[8] + 1)[
            beat
        ]
    line = t - times[beat]
    c = camera.c
    if times[2] <= t < AT_LAMP:
        cabin.draw(camera, t - times[2])
        return
    if t >= times[7] + REVEAL:
        window_lights.draw(camera, t - times[7] - REVEAL)
        return
    sky(c, 1, t)
    if beat < 2:
        bridge.power(camera, line, times[beat + 1] - times[beat], not beat, sample, intercom=True)
    elif t < contact + AFTER_LINK:
        _signal(camera, crossing or demonstration(), t, line, sample)
    elif t < times[7]:
        # The next exchange happens after the jammer is destroyed. Let Kit see
        # the glow before showing us what is reflected in the canopy.
        cockpit.pilot(camera, "both", t, t - times[6], sample)
        for i in range(13):
            x = 723 + i * 31 + (t - times[6]) * 13
            y = 304 - i * 7 + 16 * sin(1.76 * i)
            c.glow(x, y, 32 + 9 * (i % 4), (95, 42, 10))
            c.disc(x, y, 2 + i % 3, GOLD)
        c.glow(453, 260, 255, (76, 37, 8))
        c.mono("JAMMER DESTROYED", 922, 140, WHITE, 15, "center", 3)
    else:
        camera.dart(774 + line * 88, 268 - 18 * line, 0.83, 2 + line, t)
        bridge.glass(c, line / 3)
        _mara(camera, t, line, sample, REST)
