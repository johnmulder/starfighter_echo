"""Split Gate's two flights, illustrated on the carrier before launch."""

from functools import lru_cache

import pygame as pg

from .fleet import ease, hull
from .graphics import DARK, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas, px, sprite
from .scene import ghost
from .sim import CORE, HZ, OPEN, RELAYS, SYNC


@lru_cache(maxsize=2)
def _carrier(width: int) -> pg.Surface:
    c = Canvas()
    c.screen.fill((8, 21, 34))
    for x in range(0, 1280, 64):
        c.line((x, 0), (x, 256), (16, 36, 52))
    for y in range(0, 256, 64):
        c.line((0, y), (1280, y), (16, 36, 52))
    hull(c, 0, 0, 128)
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
        color = TEAL if lit else GOLD
        if lit:
            c.line((relay, y + 10), (x, y), DARK, 5)
            c.line((relay, y + 10), (x, y), color, 3)
            c.glow(relay, y + 10, 26, (6, 120, 143))
        c.disc(relay, y + 10, 15, DARK)
        c.disc(relay, y + 10, 14, color, 2)
        c.diamond(relay, y + 10, 8, color, 0 if lit else 2)
        if not firing:
            continue
        echo = second and i == 0
        beam = TEAL if echo else WHITE
        image = ghost(3, 1) if echo else sprite("pilot3")
        fighter = pg.transform.smoothscale(image, px(38, 38))
        if not rewind and clock >= opening - 0.5:
            c.line((relay, y + 25), (relay, 318), (68, 128, 150), 2)
            for offset in (0, 13):
                start = 318 - ((t * 72 + offset) % 26)
                c.line((relay, max(y + 25, start - 6)), (relay, max(y + 25, start)), beam, 3)
        c.glow(relay, 337, 22, (10, 85, 114) if echo else (139, 53, 6))
        c.img(fighter, relay, 332)
        c.text("ECHO" if echo else "YOU", relay, 361, 17, beam, "display", "center")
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


def draw_preview(c: Canvas, elapsed: float, reduced: bool) -> None:
    """Rewind the first pass, then show the same shots alongside the live pilot."""
    c.box(724, 222, 470, 155, DARK)
    if reduced:
        _flight(c, 842, 1, still=True)
        _flight(c, 1076, 7, still=True)
        c.line((959, 222), (959, 376), LINE)
    else:
        _flight(c, 959, elapsed % 8, still=False)
    c.box(724, 222, 470, 155, LINE, 1)
