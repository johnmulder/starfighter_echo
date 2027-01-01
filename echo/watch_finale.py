"""Witness the same safe passage through the glass from both ends of a call."""

from math import cos, radians, sin, tau

import pygame as pg

from . import bridge, window_lights
from .acting import REST, SMILE, WORRIED, actor
from .cinema import Cinema, art, resized
from .convoy import Convoy
from .escort_art import MINT, backdrop
from .films import _trail
from .fleet import ease, fragment
from .graphics import DARK, DIM, GOLD, LINE, TEAL, WHITE, Canvas, px, sprite, tint
from .sim import HZ, Game
from .skies import sky
from .story import TIMES
from .watch import COMMS, FRACTURE, WATCHES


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


def _fracture(camera: Cinema, choice: int, t: float) -> None:
    """One pilot outside. Hold on him as the ferry pulls alongside in the rift."""
    c = camera.c
    sky(c, 3, t)
    c.screen.scroll(*px(0, -185))
    # The two halves of the Hunter's empty core tumble on different axes.
    body = sprite("boss3_body")
    half = body.width // 2
    for side, suffix in ((-1, "l"), (1, "r")):
        wing = sprite("boss3_wing_" + suffix)
        c.img(pg.transform.rotozoom(wing, 27 - side * t, 0.52), 640 + side * 480 - 3 * t, 197)
        piece = body.subsurface(0 if side < 0 else half, 0, half, body.height)
        x = 640 + side * (158 + 2 * t) - t
        y = 210 + side * (35 + t)
        angle = 24 - side * (35 + 2 * t)
        c.img(pg.transform.rotozoom(piece, angle, 0.64), x, y)
        # Hot metal trails from each torn edge as it turns away.
        a = radians(angle)
        cx, cy = x - side * 58 * cos(a), y + side * 58 * sin(a)
        c.glow(cx, cy, 62, (178, 46, 9))
        for i in range(12):
            r = 12 + (i * 19) % 52 + 2 * t
            phase = side * i * 2.4 - a
            fragment(c, cx + r * cos(phase), cy + r * sin(phase), phase + t, 3 + i % 6, 0.86)
    c.shade(89, DARK, 0, 80, 1280, 274)
    camera.wreckage(t * 0.28)
    u = ease(t / 15)
    camera.dart(604 + 110 * u, 193 - 25 * u, 0.41 - 0.04 * u, 4 + 3 * sin(t * 0.42), t)
    fx, fy, scale = 345 + 151 * u, 307 - 34 * u, 0.49
    camera.ferry(fx, fy, scale, t)
    if choice >= 0:
        # Echo the selected circuit on the bow. No extra flash or coded reply.
        color = TEAL if choice == 0 else GOLD
        x, y = fx + 272 * scale, fy - 84 * scale
        c.glow(x, y, 56, tint(color, 0.60))
        c.disc(x, y, 4, color)


def _release(c: Canvas, t: float) -> None:
    """The two rings have broken. Each pair of shards has its own spin."""
    x, y = 644 - 15 * t, 248 + 8 * t
    heat = 1 - ease(t / 4)
    # Dissolve even the dark silhouettes into the sunlit clouds.
    horizon = c.screen.subsurface(pg.Rect(px(378, 80), px(516, 274))).copy()
    c.glow(x, y, 118, tint((234, 107, 24), heat))
    for i in range(8):
        a = i * tau / 8 + 1
        d = 6 + (24 + i % 3 * 9) * t
        u, v = x + d * cos(a), y + d * sin(a) * 0.68
        spin = a + t * (1 if i % 2 else -1)
        for r, shade in ((25, WHITE), (16, TEAL)):
            c.arc(u, v, r, spin / tau + 0.19, 0.12, shade, 2)
        fragment(c, u, v, spin, 7, heat)
    horizon.set_alpha(round(255 * (1 - heat)))
    c.screen.blit(horizon, px(378, 80))


def _last_light(camera: Cinema, choice: int, ending: str, t: float) -> None:
    """Listen in eclipse, then cut to the siblings on the sunlit side."""
    c = camera.c
    if ending:
        camera.background(0.31 * t, dawn=True)
        c.screen.scroll(*px(0, -142))
        c.shade(95, DARK, 0, 80, 1280, 274)
    else:
        sky(c, 4, t)
        c.screen.scroll(*px(0, -173))
        camera.wreckage(t * 0.18)
    # Let the fighter settle into formation while Mara gives Sol the helm.
    u = 1.0 if ending else ease(t / 15)
    x, y = 457 + 33 * u + 9 * sin(t * 0.36), 199 + 22 * u + 6 * sin(t * 0.41)
    fx, fy = 750 - 12 * u, 175 - 17 * u + 4 * cos(t * 0.45)
    if ending == "burn" and t < 4:
        _release(c, t)
    camera.ferry(fx, fy, 0.44, t)
    camera.dart(x, y, 0.35, 5 + 2 * sin(t * 0.6), t, power=0.65)
    if ending == "keep":
        # A flight travels out along Kit's thread. A second one comes back.
        a = x + 29, y - 15
        b = fx + 19, fy - 4
        _trail(c, a, b, 59, TEAL, 2 * t)
        _trail(c, b, a, -59, GOLD, 2 * t)
        for point, color in ((a, TEAL), (b, GOLD)):
            c.glow(*point, 54, color)
            c.disc(*point, 4, WHITE)
    elif choice >= 0 and not ending:
        c.glow(fx + 120, fy - 37, 39, TEAL if choice == 0 else GOLD)


def _passage(camera: Cinema, flight: Game, choice: int, t: float, ending: str) -> None:
    c = camera.c
    if isinstance(flight, Convoy):
        _bay(c, flight, choice, t)
        return
    if flight.mission == 4:
        _last_light(camera, choice, ending, t)
        detail = {"burn": "DRIVE DESTROYED", "keep": "DRIVE SHARED"}.get(
            ending, f"BEACON DOWN   /   {flight.tick / HZ:.2f} s"
        )
    elif flight.mission == 3:
        _fracture(camera, choice, t)
        node = "HIT" if flight.node_down else "INTACT"
        detail = f"NODE {node}  /  CLEAR {flight.tick / HZ:.2f} s"
    elif flight.mission == 1:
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
    half = 182 if flight.mission == 3 else 148
    c.shade(222, DARK, 640 - half, 303, 2 * half, 35)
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
    *,
    nine: bool = False,
    ending: str = "",
) -> None:
    """Reset elapsed at the cut from Sol to Kit. Hold the wide shot after the last line."""
    c = camera.c
    still = camera.settings.reduced
    fracture = flight.mission == 3
    last = flight.mission == 4
    duration = 22.0 if fracture or (last and not ending) else 15.0
    t = min(elapsed, duration)
    if still:
        t = 0.7 if ending == "burn" else 6.0
    _passage(camera, flight, choice, t, ending)
    if speaker is None:
        return
    # The radio exchange ends after 4.6–5.9 seconds, depending on Mara's signal.
    # Cut to Sol on the next line, never in the middle of Kit's reply.
    start = elapsed - line_time
    watch = 2 if isinstance(flight, Convoy) else flight.mission
    if last:
        left = "KIT" if ending else "SOL"
        channel = choice == 0 if not ending else ending == "keep"
    else:
        left = "SOL" if watch in (2, FRACTURE) or start >= 4.5 else "KIT"
        channel = WATCHES[watch].paths[choice].order.circuit == COMMS
    waiting = isinstance(flight, Convoy) and flight.missed and start < 5
    panel = c.screen.subsurface(pg.Rect(px(0, 80), px(380, 274)))
    for side, who in ((-1, left), (1, "MARA")):
        x = 640 + side * (443 + 6 * sin(t / 2))
        close = ((fracture and nine) or last) and who == "MARA"
        size = 526 if close else 486
        y = -8 if who == "KIT" or close else 10
        mood = WORRIED if waiting else SMILE
        if fracture:
            # Hold Mara's unease through the question. Let Sol soften first.
            mood = WORRIED if close else REST
            if not still and start >= (12 if nine else 10):
                mood = SMILE if choice == 1 or who == "SOL" else REST
        elif last:
            # Hold a reaction through the speaker's line. Let Mara relax on the answer.
            mood = REST
            if not still:
                if (ending and start < 6) or (who == "MARA" and start < 8):
                    mood = WORRIED
                elif (ending == "keep" and start >= 9 and who == "MARA") or (
                    who == "SOL" and start >= 15
                ):
                    mood = SMILE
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
            rest=mood,
            reduced=still,
        )
        if who == "MARA":
            lift = float(last and not ending and choice == 1)
            bridge.headset(c, x - size * 0.2, y + size * 0.414, size, lift)
        if who == "SOL":
            panel.blit(pg.transform.flip(panel, True, False), (0, 0))
        _panel(c, side, channel, t)
        c.glow(x - 134 * side, 267, 212, (45, 26, 11) if side > 0 else (8, 31, 44))
