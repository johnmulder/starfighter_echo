"""Witness the same safe passage through the glass from both ends of a call."""

from math import sin

import pygame as pg

from . import bridge, window_lights
from .acting import SMILE, WORRIED, actor
from .cinema import Cinema, art, resized
from .convoy import Convoy
from .escort_art import MINT, backdrop
from .fleet import ease
from .graphics import DARK, DIM, GOLD, LINE, TEAL, WHITE, Canvas, px
from .sim import HZ, Game
from .story import TIMES
from .watch import COMMS, WATCHES


def _bay(c: Canvas, flight: Convoy, choice: int, t: float) -> None:
    """Kestrel is already captured. Take up the line and seal the berth."""
    c.screen.blit(backdrop(), (0, 0))
    close = ease(t / 3.6)
    x = 632 + 18 * close
    y = 215 - 9 * close
    for side in (-1, 1):
        rail = 217 + side * 115
        c.line((0, rail + 42), (1280, rail - 42), DARK, 50)
        c.line((0, rail + 42), (1280, rail - 42), bridge.STEEL, 36)
        c.line((0, rail + 34), (1280, rail - 50), bridge.RIM, 3)
        for i in range(6):
            a = 476 + i * 63
            b = rail + (640 - a) * 0.066
            lit = t >= (i + 6 * (side > 0)) / 4
            c.line((a, b), (a + 28, b - 2), MINT if lit else LINE, 5)
            if lit:
                c.glow(a + 14, b, 35, (12, 72, 53))
    for width, color in ((58, DARK), (38, bridge.STEEL), (9, LINE)):
        c.line((995, 64), (941, 356), color, width)
    for i in range(7):
        xx = 957 - i * 4
        c.line((xx + 3, 203 + i * 20), (xx - 8, 215 + i * 20), GOLD, 5)
    if choice == 0:
        for n in (0, 6):
            c.line((x + 94, y + n), (982, 106 + n), MINT, 2)
    c.img(resized(art("kestrel"), 0.49), x, y)
    # Two articulated jaws settle over the bow.
    for sign in (-1, 1):
        tip = y - 39 + sign * (51 - 26 * close)
        for width, color in ((22, DARK), (16, bridge.STEEL), (4, DIM)):
            c.line((973, 181), (851, tip), color, width)
            c.line((851, tip), (782, tip), color, width)
        c.disc(851, tip, 9, DARK)
        c.disc(851, tip, 5, MINT)
        c.line((782, tip), (794, tip), GOLD, 10)
    c.shade(222, DARK, 519, 303, 242, 35)
    c.mono("HULL", 538, 320, WHITE, 15, tracking=2)
    for i in range(flight.max_hull):
        c.box(
            598 + i * 24,
            314,
            19,
            12,
            MINT if i < flight.hull else DIM,
            0 if i < flight.hull else 1.5,
        )


def _passage(camera: Cinema, flight: Game, choice: int, t: float) -> None:
    c = camera.c
    if isinstance(flight, Convoy):
        _bay(c, flight, choice, t)
        return
    if flight.mission == 1:
        window_lights.draw(camera, min(t, 5.0))
        c.screen.scroll(*px(0, -91))
        assert flight.opened is not None
        detail = f"RADIO LIVE   /   {flight.opened / HZ:.2f} s"
    else:
        # Reprise the moment the ferry follows Kit through the ring in Porch light.
        camera.home(TIMES["home"][4] + 1.1 + 1.5 * ease(t / 7), ())
        c.screen.scroll(*px(0, -31))
        escort = "1 ECHO" if len(flight.echoes) == 1 else f"{len(flight.echoes)} ECHOES"
        detail = f"{escort}   /   {flight.tick / HZ:.2f} s"
    c.shade(222, DARK, 492, 303, 296, 35)
    c.mono(detail, 640, 320, WHITE, 15, "center", 2)


def _panel(c: Canvas, side: int, channel: bool, t: float) -> None:
    """Show waveforms for Comms and amber power strips for Emergency."""
    edge = 640 + side * 257
    for offset, width, color in ((0, 46, DARK), (0, 24, bridge.STEEL), (9, 3, DIM), (-16, 2, LINE)):
        x = edge + side * offset
        c.line((x, 72), (x + side * 60, 367), color, width)
    if channel:
        for i in range(23):
            a = edge + side * (5 + i * 2)
            b = 105 + 10 * i
            amplitude = 2 + 5.5 * sin(t * 2 + i * 0.35) ** 2
            c.line((a - amplitude, b), (a + amplitude, b), TEAL, 3)
    else:
        for i in range(8):
            a = edge + side * (9 + i * 5)
            b = 125 + 25 * i
            c.line((a - side * 6, b + 6), (a + side * 6, b - 6), GOLD, 5)


def draw(
    camera: Cinema,
    flight: Game,
    choice: int,
    elapsed: float,
    speaker: str | None,
    line_time: float,
    sample: pg.mixer.Sound | None,
) -> None:
    """Follow the voices, then leave the central picture on the result screen."""
    c = camera.c
    still = camera.settings.reduced
    t = 6.0 if still else min(elapsed, 15.0)
    _passage(camera, flight, choice, t)
    if speaker is None:
        return
    # The radio exchange ends after 4.6–5.9 seconds, depending on Mara's signal.
    # Cut to Sol on the next line, never in the middle of Kit's reply.
    start = elapsed - line_time
    watch = 2 if isinstance(flight, Convoy) else flight.mission
    left = "SOL" if watch == 2 or start >= 4.5 else "KIT"
    channel = WATCHES[watch].paths[choice].order.circuit == COMMS
    waiting = isinstance(flight, Convoy) and flight.missed and start < 5
    panel = c.screen.subsurface(pg.Rect(px(0, 80), px(380, 274)))
    for side, who in ((-1, left), (1, "MARA")):
        x = 640 + side * (443 + 6 * sin(t / 2))
        size = 486
        y = -8 if who == "KIT" else 10
        c.poly(
            [(640 + side * u, v) for u, v in ((640, 80), (254, 80), (313, 354), (640, 354))], DARK
        )
        c.glow(x - side * 142, 168, 254, (44, 21, 8) if side > 0 else (9, 32, 42))
        # Turn Sol toward Mara without flipping anything beyond her side of the glass.
        if who == "SOL":
            panel.blit(pg.transform.flip(panel, True, False), (0, 0))
        actor(
            c,
            "PILOT" if who == "KIT" else who,
            x,
            y,
            size,
            line_time,
            sample=sample if speaker == who else None,
            rest=WORRIED if waiting else SMILE,
            reduced=still,
        )
        if who == "MARA":
            bridge.headset(c, x - size * 0.2, y + size * 0.414, size, 0)
        if who == "SOL":
            panel.blit(pg.transform.flip(panel, True, False), (0, 0))
        _panel(c, side, channel, t)
        c.glow(x - 134 * side, 267, 212, (45, 26, 11) if side > 0 else (8, 31, 44))
