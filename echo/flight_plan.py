"""Tactical diagrams on the flight plans. The preview clock never advances a sortie."""

from functools import lru_cache

import pygame as pg

from .convoy import CONVOY, LANES, SIDES, WAVES, route
from .escort_art import backdrop, kestrel
from .fleet import ease, hull
from .graphics import DARK, DIM, ECHO, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas, px, sprite
from .scene import ghost
from .sim import (
    BLACKOUT_PULSES,
    COPY_LENGTH,
    CORE,
    CROSS_START,
    CROSS_X,
    HUNTER_WINDUP,
    HZ,
    NODE_LOCK,
    OPEN,
    RELAYS,
    SPEED,
    SYNC,
)


@lru_cache(maxsize=6)
def _carrier(width: int, mission: int = 0) -> pg.Surface:
    c = Canvas()
    c.screen.fill((8, 21, 34))
    for x in range(0, 1280, 64):
        c.line((x, 0), (x, 256), (16, 36, 52))
    for y in range(0, 256, 64):
        c.line((0, y), (1280, y), (16, 36, 52))
    hull(c, mission, 0, 128)
    area = c.screen.subsurface(pg.Rect((0, 0), px(1280, 256)))
    return pg.transform.smoothscale(area, px(width, width / 5))


def _lock(c: Canvas, x: int, y: int, sync: float) -> None:
    opened = sync >= 1
    color = TEAL if opened else GOLD
    c.disc(x, y, 20, DARK)
    c.disc(x, y, 19, color, 2)
    if 0 < sync < 1:
        c.arc(x, y, 23, 0, sync, TEAL, 3)
    # Swing the shackle to the right once both wings have held.
    shackle = x + 6 if opened else x - 6
    top = y - 6 if opened else y - 3
    c.arc(shackle + 6, top, 6, -0.25, 0.5, color, 2)
    c.line((shackle, top), (shackle, y), color, 2)
    if not opened:
        c.line((x + 6, top), (x + 6, y), color, 2)
    c.box(x - 8, y, 16, 10, color)
    c.disc(x, y + 4, 2, DARK)


def _relay(c: Canvas, x: int, y: int, center: int, lit: bool) -> None:
    color = TEAL if lit else GOLD
    if lit:
        c.line((x, y + 10), (center, y), DARK, 5)
        c.line((x, y + 10), (center, y), color, 3)
        c.glow(x, y + 10, 26, (6, 120, 143))
    c.disc(x, y + 10, 15, DARK)
    c.disc(x, y + 10, 14, color, 2)
    c.diamond(x, y + 10, 8, color, 0 if lit else 2)


def _fighter(c: Canvas, x: int, t: float, label: str, *, slot: int = 0, fire_from: int = 0) -> None:
    beam = ECHO[slot]
    image = ghost(3, slot) if slot else sprite("pilot3")
    fighter = pg.transform.smoothscale(image, px(38, 38))
    if fire_from:
        c.line((x, fire_from), (x, 318), (68, 128, 150), 2)
        for offset in (0, 13):
            start = 318 - ((t * 72 + offset) % 26)
            c.line((x, max(fire_from, start - 6)), (x, max(fire_from, start)), beam, 3)
    c.glow(x, 337, 22, (10, 85, 114) if slot else (139, 53, 6))
    c.img(fighter, x, 332)
    c.text(label, x, 361, 17, beam, "display", "center")


def _flight(c: Canvas, x: int, t: float, *, still: bool) -> None:
    width = 235 if still else 470
    second = t >= 4
    rewind = 2.5 <= t < 4
    # Show the important seconds in real time. Condense the rewind and return flight.
    opening = OPEN / HZ
    if rewind:
        clock = (opening + 2) * (1 - ease((t - 2.5) / 1.5))
    elif second:
        clock = opening * ease((t - 4) / 1.5) + max(0.0, t - 5.5)
    else:
        clock = opening + t - 0.5
    sync = min(1.0, max(0.0, (clock - opening) * HZ / SYNC)) if second else 0.0
    y = 254 if still else 269
    c.img(_carrier(width), x, y)
    for i, (wing, _) in enumerate(RELAYS):
        relay = x + round(width * (wing - CORE[0]) / 1280)
        firing = i == 0 or second
        lit = firing and not rewind and clock >= opening
        _relay(c, relay, y, x, lit)
        if not firing:
            continue
        echo = second and i == 0
        fire = y + 25 if not rewind and clock >= opening - 0.5 else 0
        _fighter(c, relay, t, "ECHO" if echo else "YOU", slot=int(echo), fire_from=fire)
    _lock(c, x, y, sync)
    if still:
        label = "2   FIRE TOGETHER" if second else "1   REWIND & SAVE"
        c.mono(label, x, 204, TEAL if second else GOLD, 15, "center")
    else:
        if second:
            label = "FLIGHT 2   /   FIRE TOGETHER"
        elif rewind:
            label = "REWIND & SAVE"
        else:
            label = "FLIGHT 1   /   RECORD LEFT"
        c.mono(label, 724, 204, TEAL if second else GOLD, 15)
        c.mono(f"{int(clock * 10) / 10:04.1f} s", 1194, 204, WHITE, 16, "right")
    status = "ARMOR OPEN" if sync == 1 else "ARMOR LOCKED"
    if second and sync < 1:
        status = f"HOLD BOTH FOR {SYNC / HZ} s"
    c.text(
        status,
        x,
        295 if still else 333,
        15 if still else 17,
        TEAL if sync == 1 else WHITE,
        "display",
        "center",
    )
    if rewind:
        for offset in (-10, 10):
            c.poly([(x + offset - 8, 309), (x + offset + 6, 301), (x + offset + 6, 317)], ORANGE)


def _column(x: float) -> int:
    return 724 + round(470 * x / 1280)


_LEFT, _RIGHT = (_column(x) for x, _ in RELAYS)
_CENTER = _column(CORE[0])


def _cue(c: Canvas, instruction: str, tick: int) -> None:
    c.box(724, 222, 470, 28, DARK)
    c.mono(instruction, 735, 236, WHITE, 15)
    c.mono(f"{tick / HZ:05.2f} s", 1183, 236, GOLD, 16, "right")


def _blackout(c: Canvas, tick: int, still: bool) -> None:
    tick = CROSS_START if still else 12 * HZ + tick % (11 * HZ // 2)
    elapsed = max(0, tick - CROSS_START)
    pilot = min(_RIGHT, _column(CORE[0] + elapsed * SPEED / HZ))
    for x in (_LEFT, _RIGHT):
        _relay(c, x, 274, _CENTER, tick >= OPEN)
    _lock(c, _CENTER, 274, min(1, max(0, (tick - OPEN) / SYNC)))
    if tick < CROSS_START:
        action = "HOLD CENTER"
    elif pilot < _RIGHT:
        action = "CROSS RIGHT"
        gate = _column(CROSS_X)
        for y in range(298, 346, 9):
            c.line((gate, y), (gate, y + 5), GOLD, 2)
        c.line((_CENTER, 332), (_RIGHT - 14, 332), GOLD, 2)
        c.poly([(_RIGHT - 24, 324), (_RIGHT - 12, 332), (_RIGHT - 24, 340)], GOLD)
    else:
        action = "ARMOR OPEN" if tick >= OPEN + SYNC else "KEEP FIRING"
    _fighter(c, _LEFT, tick / HZ, "ECHO", slot=1, fire_from=299)
    _fighter(c, pilot, tick / HZ, "YOU", fire_from=299)
    _cue(c, "PASS 2  /  " + action, tick)
    for i, (start, _) in enumerate(BLACKOUT_PULSES):
        c.box(986 + i * 25, 232, 44 if i == 2 else 16, 9, GOLD if tick >= start else LINE)


def _graveyard(c: Canvas, tick: int, still: bool) -> None:
    # Revisit the same two and a half seconds on each successive pass.
    duration = 5 * HZ // 2
    stage = 2 if still else tick // duration % 3
    tick = OPEN + SYNC if still else OPEN - HZ // 2 + tick % duration
    _relay(c, _LEFT, 274, _CENTER, stage >= 1 and tick >= OPEN)
    _relay(c, _RIGHT, 274, _CENTER, stage == 2 and tick >= OPEN)
    sync = min(1.0, max(0.0, (tick - OPEN) / SYNC)) if stage == 2 else 0.0
    _lock(c, _CENTER, 274, sync)
    for i, x in enumerate((_LEFT, _RIGHT, _CENTER)[: stage + 1]):
        slot = i + 1 if i < stage else 0
        _fighter(c, x, tick / HZ, f"ECHO {slot}" if slot else "YOU", slot=slot, fire_from=299)
    action = ("RECORD LEFT", "RECORD RIGHT", "FIRE CENTER")[stage]
    if sync == 1:
        action = "ALL THREE LINKED"
    _cue(c, f"PASS {stage + 1}  /  {action}", tick)


def _fracture(c: Canvas, tick: int, still: bool) -> None:
    tick %= 7 * HZ
    second = still or tick >= 3 * HZ
    tick = NODE_LOCK if still else NODE_LOCK - HZ + tick - (3 * HZ if second else 0)
    age = tick - NODE_LOCK
    down = second and age >= HUNTER_WINDUP
    action = "PASS 1  /  FLY OVER THE NODE"
    if second:
        _fighter(c, _RIGHT, tick / HZ, "YOU", fire_from=299)
        action = "PASS 2  /  STAY CLEAR"
        if down:
            action = "PASS 2  /  NODE OFFLINE"
        elif age >= 0:
            remaining = (HUNTER_WINDUP - age + HZ // 10 - 1) // (HZ // 10)
            action = f"PASS 2  /  STRIKE IN {remaining / 10:.1f} s"
    _cue(c, action, tick)
    _fighter(c, _LEFT, tick / HZ, "ECHO" if second else "YOU", slot=int(second), fire_from=299)
    c.disc(_LEFT, 330, 21, DARK, 4)
    c.disc(_LEFT, 330, 21, TEAL if down else GOLD, 2)
    if second and 0 <= age < HUNTER_WINDUP:
        c.arc(_LEFT, 330, 24, 0, age / HUNTER_WINDUP, ORANGE, 4)
    c.line((_LEFT + 26, 330), (_LEFT + 48, 330), LINE, 2)
    c.text("OFFLINE" if down else "NODE", _LEFT + 56, 330, 16, TEAL if down else GOLD, "display")


def _last_light(c: Canvas, tick: int, still: bool) -> None:
    # Show the gaps in the saved volleys at both scans on the first flight.
    duration = 3 * HZ
    scan = (4, 12)[tick // duration % 2]
    age = 0 if still else tick % duration - HZ
    tick = scan * HZ + age
    scanning = 0 <= age < COPY_LENGTH
    action = "STOP FIRING" if scanning else "FIRE" if age < 0 else "RESUME FIRE"
    _cue(c, "PASS 1  /  " + action, tick)
    _fighter(c, _LEFT, tick / HZ, "YOU", fire_from=0 if scanning else 299)
    width = 288 * COPY_LENGTH / duration
    c.box(871, 323, 288, 19, TEAL)
    c.box(967, 323, width, 19, GOLD)
    for x, label in ((919, "FIRE"), (967 + width / 2, "STOP"), (1099, "FIRE")):
        c.mono(label, x, 332, DARK, 14, "center")
    cursor = 967 + 288 * age / duration
    c.poly([(cursor - 6, 314), (cursor + 6, 314), (cursor, 322)], WHITE)
    c.text(
        f"Stop for {COPY_LENGTH / HZ:g} s at 4 s and 12 s.", 1015, 359, 18, WHITE, align="center"
    )


@lru_cache(maxsize=1)
def _escort_sky() -> pg.Surface:
    return pg.transform.smoothscale(backdrop(), px(470, 155))


def _convoy(c: Canvas, tick: int, still: bool) -> None:
    c.img(_escort_sky(), 959, 300)
    # Show the three introductions, the first pair and the first triple attack.
    stages = (0, 1, 2, 3, 7)
    wave = stages[-1] if still else stages[tick // (2 * HZ) % len(stages)]
    arrival, lanes = WAVES[wave]
    elapsed = 0 if still else tick % (2 * HZ)
    if len(lanes) == 1:
        action = "INTERCEPT " + SIDES[lanes[0]].upper()
    else:
        action = "COVER BOTH FLANKS" if len(lanes) == 2 else "COVER ALL THREE"
    _cue(c, action, arrival)
    # The pilot takes the free lane. At the triple attack, echoes cover both flanks.
    slots = ((0, 0, 0), (1, 0, 0), (1, 0, 2))[len(lanes) - 1]
    for lane, field_x in enumerate(LANES):
        x = _column(field_x)
        if lane not in lanes:
            c.text(SIDES[lane].upper(), x, 361, 16, DIM, "display", "center")
            continue
        slot = slots[lane]
        _fighter(c, x, tick / HZ, "ECHO" if slot else "YOU", slot=slot, fire_from=287)
        c.img(pg.transform.smoothscale(sprite("salvager"), px(27, 27)), x, 269)
        c.disc(x, 269, 16, ORANGE, 2)
    ship_x, _ = route(arrival + elapsed)
    kestrel(c, _column(ship_x), 300, 0.46, tick / HZ)


def draw_preview(c: Canvas, elapsed: float, reduced: bool, mission: int = 0) -> None:
    """Loop the key mechanic or hold an annotated frame with reduced motion."""
    c.box(724, 222, 470, 155, DARK)
    if mission:
        if mission != CONVOY:
            c.img(_carrier(470, mission), 959, 274)
        diagram = (_blackout, _graveyard, _fracture, _last_light, _convoy)[mission - 1]
        diagram(c, 0 if reduced else int(elapsed * HZ), reduced)
    elif reduced:
        _flight(c, 842, 1, still=True)
        _flight(c, 1076, 7, still=True)
        c.line((959, 222), (959, 376), LINE)
    else:
        _flight(c, 959, elapsed % 8, still=False)
    c.box(724, 222, 470, 155, LINE, 1)
