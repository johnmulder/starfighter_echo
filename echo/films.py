"""Render campaign scenes at the story time or a selected still frame."""

from functools import lru_cache
from math import cos, pi, sin, tau

import pygame as pg

from . import cockpit
from .cinema import Cinema, art, blockade_seal, capital_ship, resized
from .escort_art import MINT, backdrop, kestrel
from .fleet import ease
from .graphics import (
    DARK,
    DIM,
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
from .scene import ghost, mark, node, reflection
from .sim import (
    COPY_LENGTH,
    CROSS_START,
    CROSS_X,
    HUNTER_STRIKE,
    HUNTER_WINDUP,
    HZ,
    NODE,
    NODE_LOCK,
    SPEED,
    Track,
)
from .skies import sky
from .story import SIGNALS, TIMES

STILLS = {
    "convoy": (2.3, 6.6, 12.6, 16.5),
    "docking": (1.5, 6.9, 9.4, 13.8),
    "blackout": (2.4, 5.9, 11.6, 12.8),
    "graveyard": (2.5, 5.8, 10.7, 14.9),
    "recorder": (2.8, 6.7, 10.8),
    "fracture": (2.1, 5.9, 10.8, 13.8),
    "nine": (2.9, 6.7, 10.1),
    "lastlight": (2.8, 6.7, 10.2, 13.1),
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
    """Show the Blackout crossing or the three-ship link in The Graveyard."""
    c = camera.c
    c.shade(130)
    for u in range(0, 1280, 64):
        for row in range(96, 521, 64):
            c.disc(u, row, 1, (45, 68, 85))
    sync = ease((t - 14.0) / 0.5)
    camera.carrier(t, 165, sync=sync, turret=not center, mission=2 if center else 1)
    launch, length = SIGNALS["blackout"][-1]
    if not center:
        # In the projection, the long flash begins at flight second fourteen.
        opened = launch <= t < launch + length
        if t < launch + length:
            for line_y in range(272, 447, 16):
                if not opened or line_y < 304 or line_y > 400:
                    c.box(CROSS_X - 1, line_y, 3, 10, TEAL if opened else ORANGE)
        camera.ferry(457, 419, 0.32, t)
        camera.signal(544, 392, t, "blackout")
        for i, (at, _) in enumerate(SIGNALS["blackout"]):
            c.box(382 + i * 34, 481, 64 if i == 2 else 24, 6, GOLD if t >= at else DIM)
        if opened:
            text = "LONG FLASH   /   CROSS RIGHT"
        elif t < launch:
            text = "TWO SHORT   /   HOLD CENTER"
        else:
            text = "KIT   /   RIGHT SWITCH"
        c.mono(text, 1210, 103, GOLD, 15, "right")
    for side in (-1, 1, 0) if center else (-1, 1):
        slot = 1 if side < 0 else 2 if center and side > 0 else 0
        col = ECHO[slot]
        move = ease((t - (8.1 if slot else 12)) / 1.77)
        target = 640 + 417 * side
        start = 640 + 90 * side
        if not center:
            start = 640
            move = 1.0 if slot else min(1.0, max(0.0, (t - launch) * SPEED / (target - start)))
        x = start + (target - start) * move
        y = 361 if not center and not slot else 458 - 97 * move
        if center and not slot and t < 12:
            continue
        c.glow(x, y + 28, 62, (24, 118, 195))
        c.img(ghost(3, slot) if slot else sprite("pilot3"), x, y)
        for i in range(4):
            v = y - 33 - ((t * 420 + i * 30) % 120)
            c.line((x, v), (x, v - 17), col, 3)
        if move == 1 or move == 0:
            label = f"ECHO {slot}" if slot else "KIT"
            c.box(x - 52, y + 55, 104, 27, DARK)
            c.mono(label, x, y + 68, col, 16, "center", 2)
    if center:
        c.mono("FLIGHT PLAN   /   16 s", 58, 103, TEAL, 15)
        c.mono("TURRET DOWN", 1222, 103, GOLD, 15, "right")
    else:
        c.mono(f"FLIGHT PLAN   /   {CROSS_START / HZ + t - launch:05.2f} s", 58, 103, TEAL, 15)


@lru_cache(maxsize=1)
def _ion_front() -> pg.Surface:
    """Cache the ion front with gaps that reveal the ferry."""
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
                c.box(55, 100, 331, 42, DARK)
                blockade_seal(c, 78, 121)
                c.mono("JAMMER   /   INTERFERENCE", 110, 121, GOLD, 15)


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
        # The Vault reels the recorder in as Kit closes the distance.
        haul = ease((t - 9.64) / (plan - 9.64))
        vx, vy = 1058 - 8 * u, 185 + 4 * u
        x, y = 746 + (vx - 746) * haul, 298 - (298 - vy) * haul**2
        _trail(c, (x, y), (vx, vy), 33 * (1 - haul), ORANGE, u)
        c.img(pg.transform.rotozoom(_recorder(), -63 - u * 16, S * (0.66 - 0.47 * haul)), x, y)
        _beacon(c, x, y, u, GOLD)
        c.img(pg.transform.rotozoom(capital_ship(2), 8, 0.33), vx, vy)
        camera.dart(175 + 98 * u, 387 - 14 * u, 0.86, 4 + 3 * cos(u), t)
        blockade_seal(c, 791, 445)
        c.mono("VAULT   /   E-07 RECORDER", 823, 445, GOLD, 17, tracking=2)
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


def _trace(
    c: Canvas,
    tr: Track,
    slot: int,
    tick: int,
    duration: int,
    color: Color,
) -> Point:
    """Project a flight onto the scope using elapsed time for depth."""

    def point(i: int) -> Point:
        p = tr.poses[i]
        depth = (i + 1) / duration
        return 400 + (p.x - 640) * (0.5 - 0.14 * depth), 384 - 182 * depth + (p.y - 478) * 0.24

    tick = max(1, min(tick, tr.duration))
    x, y = point(tick - 1)
    # Sample long paths for drawing, but always land on the exact recorded endpoint.
    points = [px(*point(i)) for i in range(0, tick, 5)]
    points.append(px(x, y))
    pg.draw.lines(c.screen, tint(color, 0.26), False, points, 8)
    pg.draw.aalines(c.screen, color, False, points)
    c.glow(x, y, 47, tint(color, 0.46))
    if tick == tr.duration:
        c.diamond(x, y, 8, color, 2)
        c.disc(x, y, 2.5, color)
    else:
        bank = round(3 + tr.poses[tick - 1].bank * 3)
        c.img(ghost(bank, slot) if slot else sprite(f"pilot{bank}"), x, y)
    return x, y


def _scope(c: Canvas) -> None:
    c.shade(226, DARK, 52, 89, 696, 399)
    for i in range(-4, 5):
        c.line((400 + i * 80, 428), (400 + i * 54, 147), (35, 63, 83))
    for i in range(9):
        d = i / 8
        r = 320 - 104 * d
        y = 428 - 281 * d
        c.line((400 - r, y), (400 + r, y), (35, 63, 83))


def _endpoint(tr: Track) -> str:
    if tr.cause == "rewind":
        return "MANUAL REWIND"
    if tr.cause in ("beam", "hit", "strike"):
        return "PILOT LOST"
    if tr.cause == "timeout":
        return "TIME EXPIRED"
    return "END OF TRACK"


def _recovered(
    camera: Cinema, t: float, tracks: tuple[Track, ...], sample: pg.mixer.Sound | None
) -> None:
    c = camera.c
    camera.wreckage(t)
    _scope(c)
    _, breach, reveal = TIMES["recorder"][:3]
    c.mono("E–07   /   RECOVERED FLIGHT", 84, 118, TEAL, 16, tracking=2)
    endpoint = (400.0, 292.0)
    if len(tracks) > 1 and tracks[1].duration:
        tr = tracks[1]
        tick = round(tr.duration * min(1.0, t / (breach - 0.8)))
        endpoint = _trace(c, tr, 1, tick, tr.duration, TEAL)
        c.mono(f"{tick / HZ:05.2f} s", 712, 118, WHITE, 19, "right")
        status = _endpoint(tr) if tick == tr.duration else "PLAYBACK"
        c.mono(status, 84, 459, WHITE, 16)
        p = tr.poses[max(0, tick - 1)]
        c.mono(f"X {p.x:06.1f}    Y {p.y:06.1f}", 712, 459, DIM, 16, "right")
    else:
        c.mono("E–07   /   FLIGHT RECORDER", *endpoint, TEAL, 15, "center")
    # Cut away before Mara's earliest possible reply on older recordings.
    if t < 2.96:
        cockpit.playback(camera, t, sample)
        return
    # The recorder is still transmitting. The shape behind the interference resolves
    # into a hostile fighter and locks its reticle on the very same coordinates.
    steal = ease((t - breach) / (reveal - breach))
    box_x, box_y = 985 + 21 * sin(t) - 128 * steal, 266 + 14 * cos(t) + 152 * steal
    target = (1020 + 42 * sin(t * 0.6), 213 + 24 * sin(t))
    if t >= breach:
        _trail(c, endpoint, (box_x, box_y), 62, ORANGE, 2 * t)
        _trail(c, (box_x, box_y), target, -91, ORANGE, t)
        c.img(resized(reflection(3), (0.6 + 2.6 * steal) / S), *target)
        mark(c, *endpoint, steal, False, r=42)
    c.img(pg.transform.rotozoom(_recorder(), 28 - 14 * t, S * (2.1 - 1.44 * steal)), box_x, box_y)
    _beacon(c, box_x, box_y, t, ORANGE if t >= breach else TEAL)
    if t >= breach:
        label = (
            "HUNTER   /   ROUTE COPIED"
            if t >= reveal
            else f"UNAUTHORIZED COPY   {int(100 * steal)}%"
        )
        c.box(889, 442, 356, 42, DARK)
        blockade_seal(c, 912, 463)
        c.mono(label, 1092, 463, GOLD, 16, "center")


def _nine(camera: Cinema, t: float) -> None:
    c = camera.c
    if t < TIMES["nine"][2]:
        # Kit's answer leaves his ship before the question travels back.
        x, y = 318 + t * 52, 282 - t * 13
        fx, fy = 766 + t * 28, 395 - t * 7
        camera.ferry(fx, fy, 0.85, t)
        camera.dart(x, y, 0.93 - 0.064 * t, 4 + 2 * sin(0.8 * t), t)
        if t < TIMES["nine"][1]:
            _beacon(c, x - 70, y, t, TEAL)
        else:
            _beacon(c, fx + 205, fy - 45, t, GOLD)
        return
    u = t - TIMES["nine"][2]
    f = ease(u / 2)
    camera.dart(417 + u * 99 - f * 215, 294 - 96 * f, 0.75 - f * 0.17, 3 - 3 * f, t, 1)
    camera.dart(417 + u * 99, 294 + 56 * f, 0.75, 3 + 5 * f, t)
    camera.ripple(ease(u / 2.4))


def _fracture(camera: Cinema, t: float, sample: pg.mixer.Sound | None) -> None:
    c = camera.c
    if t < TIMES["fracture"][2]:
        # The hunter siphons a charge, pulling light out of both annuli.
        f = ease((t - 2.0) / 4.3)
        charge = 1 - 0.72 * f
        dx, dy = 387 + 45 * sin(t * 0.7), 294 + 18 * cos(t * 0.8)
        hx, hy = 1000 - 86 * f, 268 + 38 * sin(t)
        # Catch the Hunter in the canopy as Kit realizes how few tries remain.
        if TIMES["fracture"][1] <= t < 4.03:
            c.img(pg.transform.rotozoom(capital_ship(3), -18 + 13 * f, 0.39 + f * 0.13), hx, hy)
            cockpit.pilot(camera, "fracture", t, t - TIMES["fracture"][1], sample, charge=charge)
            return
        _trail(c, (dx, dy), (hx, hy), -85, ORANGE, 2 * t)
        _trail(c, (dx, dy), (hx, hy), 85, GOLD, 2 * t)
        _drive(c, dx, dy, t, 105 - 38 * f)
        c.arc(dx, dy, 132, 0, 1, DARK, 10)
        c.arc(dx, dy, 132, 0, charge, TEAL, 6)
        c.img(pg.transform.rotozoom(capital_ship(3), -18 + 13 * f, 0.39 + f * 0.13), hx, hy)
        c.glow(hx, hy, 137, tint(ORANGE, 0.7 * f))
        c.mono("ECHO DRIVE   /   CHARGE DRAIN", dx, 470, TEAL, 16, "center")
        blockade_seal(c, hx - 68, 470)
        c.mono("HUNTER", hx, 470, GOLD, 16, "center")
        return
    # The same target radius, lock position, and warning duration as the playable strike.
    u = t - 10
    impact = HUNTER_WINDUP / HZ
    x, y = NODE[0], NODE[1] - 193
    aim = max(0.0, min(1.0, u / impact))
    hx, hy = 487 + 67 * sin(u * 0.54), 155 + 19 * cos(u)
    ex = x + 340 * (1 - ease((u + 2) / 1.88))
    avoid = ease((u - 0.12) / 2.8)
    kx, ky = x + 72 + 734 * avoid, y + 34 * sin(u * 1.12)
    c.img(pg.transform.rotozoom(capital_ship(3), -11, 0.32), hx, hy)
    c.glow(hx, hy + 9, 44, (222, 58, 23))
    node(c, x, y, u >= impact)
    c.mono(f"FLIGHT PLAN   /   {NODE_LOCK / HZ + u:05.2f} s", 58, 103, TEAL, 15)
    if 0 <= u < impact + HUNTER_STRIKE / HZ:
        c.line((hx, hy), (x, y), ORANGE, 2)
        mark(c, x, y, aim, u >= impact)
        if u >= impact:
            c.line((hx, hy), (x, y), ORANGE, 15)
            c.line((hx, hy), (x, y), WHITE, 5)
    c.mono("NODE OFFLINE" if u >= impact else "TRACKING NODE", x, y - 132, GOLD, 16, "center")
    if u < impact:
        c.mono("ECHO 1   /   BAIT", 1222, 103, GOLD, 16, "right")
    else:
        c.mono("TRACKER WAVE   /   CANCELLED", 1222, 103, TEAL, 16, "right")
        age = u - impact
        f = max(0.0, 1 - age * 0.65)
        for i in range(32 if f else 0):
            a = i * 2.4
            r = 16 + age * (80 + (99 * i) % 140)
            c.line(
                (x + r * cos(a), y + r * sin(a)),
                (x + (r + 12) * cos(a), y + (r + 12) * sin(a)),
                tint(GOLD, f),
                2,
            )
    _trail(c, (kx - 30 - 279 * avoid, ky + 127), (kx, ky), -27, TEAL, u)
    c.img(ghost(3, 1), ex, y)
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
        if t < 1.63:
            cockpit.pilot(camera, "lastlight", t, t, None)
            return
        blockade_seal(c, 78, 112)
        c.mono("SOURCE   /   THE BEACON", 110, 112, GOLD, 16, tracking=2)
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
                for i in range(2):
                    age = t - 6.1 - i * 0.5
                    if 0 < age < 0.75:
                        c.glow(dx, dy + 47 + 280 * age, 43, (239, 43, 11))
                        c.diamond(dx, dy + 47 + 280 * age, 10, ORANGE)
                        c.diamond(dx, dy + 47 + 280 * age, 5, WHITE)
        return
    # Identical flight path, opposite trigger choices. Each shot is copied
    # across the center line in the first window. The second stays dark.
    quiet = t >= TIMES["lastlight"][3]
    u = t - (13 if quiet else 9)
    c.shade(133)
    camera.carrier(t, 148, mission=4)
    c.box(43, 88, 230, 30, DARK)
    c.mono("COPY WINDOW   /   " + ("12 s" if quiet else "4 s"), 58, 103, TEAL, 15)
    length = COPY_LENGTH / HZ
    firing = not quiet or u < -0.3 or u > length + 0.17
    x = 242 + 51 * sin(0.8 * u)
    c.img(ghost(3, 1), x, 415)
    if firing:
        for i in range(4):
            v = 378 - ((u * 491 + i * 37) % 153)
            c.line((x, v), (x, v - 22), TEAL, 3)
    label = "CEASE FIRE DURING SCAN" if quiet else "FIRING"
    c.mono(label, x, 478, TEAL, 16, "center")
    rx = 1280 - x
    c.img(reflection(3), rx, 259)
    if not quiet:
        c.glow(rx, 270, 83, (134, 38, 27))
        for k in (0, 0.5):
            age = u - k
            if 0 <= age < 1.35:
                ox = 1280 - (242 + 51 * sin(0.8 * k))
                for j in (-1, 0, 1):
                    bx, by = ox + j * (13 + 44 * age), 279 + 314 * age
                    c.glow(bx, by, 38, (159, 28, 14))
                    c.diamond(bx, by, 7, ORANGE)
                    c.diamond(bx, by, 3, WHITE)
    c.mono("SILENT" if quiet else "RETURN FIRE", rx, 478, GOLD, 16, "center")
    # Keep the interval marker legible with flashes disabled.
    c.mono("BEACON SCAN", 640, 357, WHITE, 16, "center", 2)
    c.box(503, 386, 274, 6, (40, 66, 89))
    c.box(503, 386, 274 * min(1, max(0, u / length)), 6, TEAL if quiet else ORANGE)
    c.mono("12.00 – 12.75 s" if quiet else "04.00 – 04.75 s", 640, 423, WHITE, 17, "center")


def _drive(c: Canvas, x: float, y: float, t: float, size: float) -> None:
    """Draw the Echo drive's two rings around its lit core."""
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


def _memories(
    c: Canvas, u: float, tracks: tuple[Track, ...], deaths: int, rewinds: int, *, sharing: bool
) -> None:
    """Replay the final formation, ending each trail at its last recorded pose."""
    _scope(c)
    c.mono(
        "MARIGOLD   /   MEMORY LINK" if sharing else "E–07   /   FINAL FLIGHT", 84, 118, TEAL, 16
    )
    duration = max((tr.duration for tr in tracks), default=0)
    tick = round(duration * min(1.0, u / (3.1 if sharing else 1.65)))
    c.mono(f"{tick / HZ:05.2f} s", 712, 118, WHITE, 18, "right")
    for i, tr in enumerate(tracks):
        if not tr.duration:
            continue
        fade = 1.0 if sharing else 1 - ease((u - 1.7 - 0.3 * (len(tracks) - 1 - i)) / 0.84)
        if fade <= 0:
            continue
        color = tint(ECHO[i], fade)
        _trace(c, tr, i, tick, duration, color)
        if i:
            x = 93 + (i - 1) * 209
            c.stripes(x, 457, color, i)
            c.mono(f"{_endpoint(tr)} {tr.duration / HZ:.2f}s", x + 25, 457, color, 13)
    c.mono(f"REWINDS   {rewinds:02}     LIVES LOST   {deaths:02}", 1005, 459, WHITE, 16, "center")


def _burn(camera: Cinema, t: float, tracks: tuple[Track, ...], deaths: int, rewinds: int) -> None:
    c = camera.c
    if t < TIMES["burn"][1]:
        camera.wreckage(t)
        x, y = 490 + 98 * t, 329 - 25 * t
        u = max(0, t - 1.5)
        _drive(c, x - 53 - 136 * u, y + 22 + 89 * u, t, 32)
        camera.dart(x, y, 1.18, 4 - 3 * sin(t), t, power=0.56)
    elif t < TIMES["burn"][2]:
        u = t - TIMES["burn"][1]
        x, y = 918 + 35 * u, 203 + 25 * u
        f = ease((u - 1) / 1.8)
        c.glow(x, y, 170, (130, 51, 9))
        if u < 2.6:
            _drive(c, x, y, u * 1.8, 66 - 16 * u)
            for i in range(45):
                d = 293 * ((i / 45 + u * 1.1) % 1)
                dy = d * (0.48 + 0.13 * sin(i * 13))
                c.line((x + d, y - dy), (x + d + 45, y - dy - 22), tint(GOLD, (1 - d / 300) * f), 2)
        else:
            camera.breakup(u - 2.6, 268, 1009)
        _memories(c, u, tracks, deaths, rewinds, sharing=False)
    else:
        u = t - TIMES["burn"][2]
        camera.background(u, True)
        x, y = 299 + 84 * u, 381 - 13 * u
        k = 0.83 - 0.045 * u
        camera.ferry(x, y, k, t)
        camera.signal(x + 272 * k, y - 84 * k, t, "burn")
        camera.dart(190 + 71 * u, 235 - 8 * u, k * 0.74, 4 + 3 * sin(u * 0.82), t)


def _keep(camera: Cinema, t: float, tracks: tuple[Track, ...], deaths: int, rewinds: int) -> None:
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
    if t < TIMES["keep"][3]:
        u = t - TIMES["keep"][2]
        x, y = 976 - 38 * u, 257 + 16 * sin(u)
        camera.ferry(x, y, 0.99 - 0.066 * u, t)
        _trail(c, (661, 301), (x + 86, y - 4), 91, GOLD, t)
        _beacon(c, x + 86, y - 4, t, GOLD)
        _memories(c, u, tracks, deaths, rewinds, sharing=True)
        return
    u = t - TIMES["keep"][3] + 4
    sky(c, 1, u)
    c.glow(981, 207, 250, (105, 63, 47))
    x, y = 395 + 75 * u, 376 - 4 * u
    fx, fy = 574 + 51 * u, 191 - 2 * u
    _trail(c, (0, 375 - 64 * sin(u)), (x, y), -124 * cos(u * 0.7), TEAL, u * 2)
    _trail(c, (0, 194 + 61 * sin(u)), (fx, fy), 117 * cos(u * 0.7), GOLD, u * 2)
    camera.dart(x, y, 0.56, 4 + 3 * sin(u), t)
    camera.ferry(fx, fy, 0.64, t)


def _crossing(camera: Cinema, t: float, sample: pg.mixer.Sound | None) -> None:
    """Cut from the siblings at dawn to Kestrel breaking free in the wrecks."""
    c = camera.c
    _, close, flashback, run, _ = TIMES["convoy"]
    if t < flashback:
        camera.background(t, True)
        if t < close:
            camera.ferry(382 + 73 * t, 325 - 13 * t, 1.2, t)
            camera.dart(130 + 182 * t, 484 - 45 * t, 0.64, 6 - 4 * ease(t / close), t)
        else:
            u = t - close
            camera.ferry(859 + 28 * u, 239 + 6 * u, 0.67 - 0.03 * u, t)
            cockpit.pilot(camera, "convoy", t, u, sample)
            c.shade(round(245 * ease((t - flashback + 0.6) / 0.6)))
        return
    c.screen.blit(backdrop(), (0, 0))
    if t < run:
        u = t - flashback
        camera.ferry(728 + 97 * u, 249 - 22 * u, 1.25 - 0.10 * u, t)
        f = ease((u - 0.22) / 3.9)
        kestrel(c, 686 - 403 * f, 309 + 96 * f, 1.5 + 0.9 * f, t)
        for angle, speed, delay in camera.fragments:
            age = u - 0.21 - delay * 0.36
            if 0 < age < 2.4:
                x = 693 + age * (speed * cos(angle) - 62)
                y = 296 + age * speed * sin(angle)
                c.line(
                    (x, y), (x + 8 * cos(angle), y + 8 * sin(angle)), tint(GOLD, 1 - age / 2.4), 2
                )
        if camera.settings.flashes:
            c.glow(
                696,
                296,
                270,
                tint(ORANGE, max(0, 1 - abs(u - 0.32)) * camera.settings.flashes / 10),
            )
        c.mono("AFTER THE GRAVEYARD   /   RESCUE LAUNCH DETACHED", 63, 102, WHITE, 15, tracking=2)
    else:
        u = t - run
        kestrel(c, 396 + 107 * u, 319 - 14 * u, 3.4 - 0.38 * u, t)
        for d in (1, -1):
            camera.dart(
                -227 + 315 * u,
                325 - 10 * u + d * 124 * ease(u / 2.1),
                0.46,
                4 + d * 3 * sin(u),
                t,
                slot=1 if d < 0 else 0,
            )


def _docking(camera: Cinema, t: float, tracks: tuple[Track, ...]) -> None:
    """Follow the launch through the bay doors, then show the winning formation."""
    c = camera.c
    _, formation, answer, dawn, _ = TIMES["docking"]
    if t < formation:
        c.screen.blit(backdrop(), (0, 0))
        # An inset hangar with two rows of approach lights and sliding shutters.
        camera.ferry(1164, 203, 2.5, t)
        c.poly([(586, 219), (1280, 119), (1280, 454), (586, 515)], (26, 42, 58))
        c.poly([(605, 241), (1280, 145), (1280, 430), (605, 494)], DARK)
        for i in range(12):
            x = 635.0 + i * 49
            for y in (254.0 - 7 * i, 471.0 - 5 * i):
                col = MINT if t >= 0.21 * i else DIM
                c.line((x, y), (x + 23, y - 3), col, 4)
                c.glow(x + 11, y, 27, tint(col, 0.38))
        u = ease(t / 3.4)
        kestrel(c, 240 + 728 * u, 403 - 92 * u, 3.3 - 1.6 * u, t)
        close = ease((t - 2.8) / 2.15)
        for side in (-1, 1):
            y = 360 + side * (104 * (1 - close))
            c.poly(
                [(607, y), (1280, y - 81), (1280, y - 81 + side * 135), (607, y + side * 135)],
                (39, 56, 69),
            )
            # Beveled plates slide inside fixed rails on Marigold's flank.
            for j in range(9):
                edge = y + side * (9 + 15 * j)
                c.line((607, edge), (1280, edge - 81), tint((97, 119, 139), 0.8 - j * 0.066), 15)
            c.line((607, y), (1280, y - 81), MINT, 3)
            for i in range(8):
                x = 624 + 84 * i
                h = y - 10 * i
                c.line((x, h + side * 9), (x, h + side * 130), (15, 27, 38), 4)
                c.line((x + 2, h + side * 9), (x + 2, h + side * 130), DIM, 1)
                for j in range(4):
                    u = x + 13 + j * 16
                    v = h + side * 15 - 2 * j
                    c.line((u, v), (u + 8, v + 16 * side), GOLD if i % 3 == 0 else DARK, 7)
                c.line((x + 16, h + side * 71), (x + 69, h + side * 71 - 6), DARK, 6)
        for i in range(3):
            c.box(582 + i * 9, 202 - i * 3, 10, 321, (DARK, DIM, (68, 88, 105))[i])
        for i in range(12):
            y = 224 + i * 24
            col = MINT if t >= 0.21 * i else GOLD
            c.box(589, y, 11, 6, col)
            c.glow(593, y + 3, 23, tint(col, 0.5))
        c.mono("MARIGOLD   /   BAY 02", 63, 102, WHITE, 15, tracking=2)
    elif t < dawn:
        camera.background(t - formation)
        u = t - formation
        # The child remembers even the escorts that faded before docking.
        count = len(tracks) - 1 if tracks else 3
        for slot in range(count, -1, -1):
            k = ease((t - answer + 0.8) / 1.1)
            x = 250 + 130 * u - slot * 129 * k
            y = 359 - 22 * u + (0, -81, 115, 12)[slot] * k
            if slot and k < 0.02:
                continue
            camera.dart(x, y, 0.71 - 0.065 * slot, 4 + 2.7 * sin(u + slot), t, slot)
    else:
        u = t - dawn
        camera.background(u, True)
        camera.ferry(505 + 89 * u, 320 - 15 * u, 0.86 - 0.075 * u, u)
        camera.dart(242 + 108 * u, 370 - 33 * u, 0.44 - 0.041 * u, 4 + 2 * sin(u), u)
        camera.signal(242 + 108 * u, 370 - 33 * u, t, "docking")


def draw_film(
    camera: Cinema,
    clip: str,
    t: float,
    tracks: tuple[Track, ...],
    deaths: int,
    rewinds: int,
    sample: pg.mixer.Sound | None = None,
) -> None:
    if clip == "convoy":
        _crossing(camera, t, sample)
        return
    if clip in ("burn", "keep", "docking"):
        line = 2 if clip == "burn" else 3
        start = TIMES[clip][line]
        end = {"burn": TIMES["burn"][3], "keep": 14.0, "docking": SIGNALS["docking"][0][0]}[clip]
        if start <= t < end:
            u = t - start
            if clip == "keep":
                sky(camera.c, 1, u + 4)
                _trail(camera.c, (480, 356), (928, 255), 75, GOLD, u)
            else:
                camera.background(u, True)
            camera.ferry(923 + 21 * u, 250 - 8 * u, 0.6, t)
            cockpit.pilot(camera, clip, t, u, sample)
            return
    if clip == "docking":
        _docking(camera, t, tracks)
        return
    mission = {"blackout": 1, "graveyard": 2, "recorder": 2, "fracture": 3, "nine": 3}
    if (clip != "burn" or t < TIMES["burn"][2]) and (clip != "keep" or t < TIMES["keep"][3]):
        sky(camera.c, mission.get(clip, 4), 0 if camera.settings.reduced else t)
    if clip == "recorder":
        _recovered(camera, t, tracks, sample)
    elif clip == "fracture":
        _fracture(camera, t, sample)
    elif clip == "graveyard" and TIMES[clip][2] <= t < 9.64:
        u = t - TIMES[clip][2]
        camera.wreckage(u)
        camera.c.img(pg.transform.rotozoom(_wreck(), -22 + u * 2, 1.3), 974 - 17 * u, 273)
        cockpit.pilot(camera, clip, t, u, sample)
    elif clip == "nine" and TIMES[clip][2] <= t < 9.12:
        u = t - TIMES[clip][2]
        camera.ferry(958 - 34 * u, 253 + 6 * u, 0.64, t)
        cockpit.pilot(camera, clip, t, u, sample)
    elif clip == "burn":
        _burn(camera, t, tracks, deaths, rewinds)
    elif clip == "keep":
        _keep(camera, t, tracks, deaths, rewinds)
    else:
        render = {
            "blackout": _blackout,
            "graveyard": _graveyard,
            "nine": _nine,
            "lastlight": _lastlight,
        }
        render[clip](camera, t)
