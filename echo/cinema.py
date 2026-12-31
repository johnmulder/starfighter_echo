"""Animate mission flybys and the Split Gate story scenes."""

from bisect import bisect_right
from functools import lru_cache
from math import cos, pi, sin
from random import Random

import pygame as pg

from . import cockpit, fleet
from .blackout import Crossing
from .controls import Settings
from .convoy import CONVOY
from .escort_art import backdrop, kestrel
from .fleet import ease
from .graphics import (
    ASSETS,
    DARK,
    DIM,
    ECHO,
    GOLD,
    LINE,
    ORANGE,
    SIZE,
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
from .scene import ghost
from .sim import HZ, RELAYS, SYNC, Track
from .skies import sky
from .story import BRIDGE_START, PROLOGUE, SIGNALS, TIMES, UNLOCK

# Projected nozzle positions for the nine offline-rendered bank angles.
JETS = (
    ((116, 269), (93, 328)),
    ((113, 263), (95, 334)),
    ((111, 258), (98, 338)),
    ((108, 253), (101, 343)),
    ((106, 248), (103, 347)),
    ((103, 244), (106, 350)),
    ((101, 240), (108, 353)),
    ((98, 237), (111, 355)),
    ((96, 235), (113, 356)),
)
FERRY_JETS = ((23, 238), (40, 271), (66, 168), (82, 201))
STILLS = {
    "intro": (3.3, 6.18, 12.4, 16.4, 22),
    "echo": (1.6, 7.3, 10, 15, 19.8, 22.4),
    "home": (1.1, 9.7, 12.8, 17.8, 24.25),
}


def scope_point(x: float, y: float) -> Point:
    return 70 + x * 750 / 1280, 141 + (y - 110) * 0.6


@lru_cache(maxsize=24)
def art(name: str) -> pg.Surface:
    image = pg.image.load(ASSETS / "story" / (name + ".png"))
    if name == "dawn":
        return pg.transform.smoothscale(image.convert(), SIZE)
    if name in ("mara", "kit"):
        return pg.transform.smoothscale(image.convert(), px(144, 144))
    return image.convert_alpha()


@lru_cache(maxsize=27)
def hologram(bank: int, slot: int) -> pg.Surface:
    source = art(f"dart{bank}")
    image = source.copy()
    image.fill((*ECHO[slot], 132), special_flags=pg.BLEND_RGBA_MULT)
    for y in range(0, 512, 6):
        image.fill((0, 0, 0, 0), (0, y, 512, 2))
    pg.draw.lines(image, ECHO[slot], True, pg.mask.from_surface(source).outline(), 3)
    return image


@lru_cache(maxsize=5)
def exhaust(color: Color) -> pg.Surface:
    """Draw a bright jet inside a diffuse additive plume."""
    image = pg.Surface((200, 96))
    for x in range(200):
        f = x / 200
        y = 70 - (x * 0.246)
        width = 3.5 + 11.5 * sin(pi * f * 0.82)
        for offset in range(-23, 24):
            strength = (offset / width) ** 2
            glow = f * f / (1 + 8 * strength)
            core = f**5 / (1 + 50 * strength)
            rgb = tuple(min(255, int(channel * glow + 355 * core)) for channel in color)
            image.set_at((x, round(y) + offset), rgb)
    return image


def resized(image: pg.Surface, scale: float) -> pg.Surface:
    return pg.transform.smoothscale_by(image, scale * S)


def _terminal(c: Canvas, t: float) -> None:
    """Close the berths behind the last ferry. Leave only the navigation lights."""
    for i in range(12):
        x = 115 * i - 63 * t
        y = 556 - x * 0.16 + t * 12
        power = 1 - ease((t - 0.16 * i) / 0.72)
        # The far platform recedes behind the ship. Each bay has two rows of windows.
        c.poly([(x, y), (x + 115, y - 18), (x + 115, y + 30), (x, y + 48)], DARK)
        c.poly([(x, y), (x + 115, y - 18), (x + 95, y - 24), (x - 20, y - 6)], LINE)
        c.line((x, y), (x + 115, y - 18), (69, 92, 110), 3)
        c.line((x, y + 42), (x + 115, y + 24), (31, 59, 79), 6)
        for j in range(10):
            a, b = x + 11 * j, y - 1.76 * j
            for h in (10, 22):
                c.line((a, b + h), (a + 7, b + h - 1), tint(GOLD, 0.08 + power * 0.8), 4)
        c.glow(x + 45, y + 8, 71, tint((71, 30, 7), round(power * 6) / 6))
        c.line((x, y + 48), (x + 54, y + 100), LINE, 4)
        c.line((x + 54, y + 100), (x + 115, y + 30), LINE, 4)
        if i % 2:
            c.line((x, y + 75), (x, y - 86), DARK, 18)
            c.line((x + 8, y), (x + 8, y - 86), LINE, 3)
            c.line((x, y - 31), (x + 32, y - 8), LINE, 6)
            c.line((x, y - 31), (x, y - 5), (69, 92, 110), 6)
            c.line((x, y - 86), (x + 46, y - 66), LINE, 3)
            c.line((x, y - 59), (x + 46, y - 66), (69, 92, 110), 8)
            c.line((x, y - 110), (x, y - 86), DIM, 2)
            c.glow(x, y - 110, 21, (24, 114, 135))
            c.disc(x, y - 110, 2, TEAL)
    c.mono("LUMEN   /   FINAL EVACUATION", 58, 110, TEAL, 17, tracking=2)


def blockade_seal(c: Canvas, x: float, y: float) -> None:
    """Mark transmissions from the same blockade with a barred gate."""
    c.disc(x, y, 19, DARK)
    c.disc(x, y, 16, ORANGE, 2)
    c.line((x - 12, y), (x + 12, y), ORANGE, 5)
    for side in (-1, 1):
        c.line((x + 8 * side, y - 9), (x + 8 * side, y + 9), ORANGE, 3)


@lru_cache(maxsize=3)
def capital_ship(mission: int) -> pg.Surface:
    """Distant views of the Carrier, Vault and Hunter using their combat hulls."""
    c = Canvas()
    c.screen = pg.Surface(px(1280, 340), pg.SRCALPHA)
    fleet.hull(c, mission, 0, 170)
    for sign, side in ((-1, "l"), (1, "r")):
        c.img(fleet.armor(mission, "door_" + side), 640 + sign * 26, 170)
    c.img(fleet.armor(mission, "turret"), 640, 260)
    return c.screen if mission else pg.transform.smoothscale_by(c.screen, 0.5)


def _gate_arch(c: Canvas, x: float, y: float, side: int) -> None:
    """One bank of the split ring. Marigold can pass between the two banks."""

    def point(angle: float, r: float, depth: float = 0) -> Point:
        dx = side * cos(angle) * 0.46 * r + depth
        return x + dx, y + r * sin(angle) - 0.23 * dx

    for i in range(-10, 10):
        a, b = i * 0.14, (i + 1) * 0.14 - 0.004
        r = 180 if i in (-10, -6, -1, 0, 5, 9) else 172
        c.poly([point(a, r, 15), point(b, r, 15), point(b, 153), point(a, 153)], (28, 51, 70))
        c.poly([point(a, r), point(b, r), point(b, 152), point(a, 152)], (48, 71, 93))
        c.line(point(a, r), point(b, r), (174, 202, 221))
        c.line(point(a, 169), point(b, 169), (8, 19, 35), 3)
        c.line(point(a, 153), point(b, 153), TEAL, 2)
        if r == 180:
            c.glow(*point(a, 156), 54, (17, 108, 168))
            c.line(point(a, 158), point(a + 0.08, 158), WHITE, 3)


class Cinema:
    def __init__(self, c: Canvas, settings: Settings):
        self.c = c
        self.settings = settings
        rng = Random(707)
        self.stars = [
            (rng.randrange(1440), rng.randrange(860), rng.uniform(0.2, 1)) for _ in range(132)
        ]
        self.fragments = [
            (rng.random() * 2 * pi, rng.uniform(55, 480), rng.uniform(0, 0.85)) for _ in range(182)
        ]

    def background(self, t: float, dawn: bool = False, speed: float = 1) -> None:
        c = self.c
        c.screen.blit(art("dawn") if dawn else sprite("orbit"), (0, 0))
        for x0, y0, z in self.stars:
            d = (t * 42 + 8 * t * t) * z
            x, y = (x0 - d) % 1440 - 80, (y0 + 0.246 * d) % 860 - 70
            length = (1.5 + 0.33 * t) * speed * z * z
            c.line(
                (x, y),
                (x + length, y - length * 0.246),
                tint((173, 208, 240), z * 0.85),
                1.6 if z > 0.88 else 1,
            )

    def signal(self, x: float, y: float, t: float, clip: str) -> None:
        c = self.c
        c.disc(x, y, 4, ORANGE)
        if self.settings.flashes and any(at <= t < at + length for at, length in SIGNALS[clip]):
            c.glow(x, y, 110, (250, 118, 27))
            c.disc(x, y, 7, WHITE)
            r = 14 + self.settings.flashes * 10
            c.line((x - r, y), (x + r, y), GOLD, 2)
            c.line((x, y - r / 3), (x, y + r / 3), WHITE)

    def plume(self, x: float, y: float, size: float, t: float, color: Color) -> None:
        # Exhaust expands behind the nozzle and tapers into the flight path.
        c = self.c
        length = size * (1 + 0.045 * sin(t * 35 + x))
        plume = resized(exhaust(color), length / 200)
        c.img(plume, x - length / 2, y + length * 0.136, True)
        c.glow(x, y, 52, color)

    def ferry(self, x: float, y: float, scale: float, t: float, beacon: bool = False) -> None:
        c = self.c
        for i, (u, v) in enumerate(FERRY_JETS):
            self.plume(
                x + (u - 320) * scale,
                y + (v - 160) * scale,
                scale * (126 if i < 2 else 76),
                t,
                (64, 178, 249),
            )
        c.img(resized(art("ferry"), scale / 2), x, y)
        for u, v in FERRY_JETS[:2]:
            c.glow(x + (u - 320) * scale, y + (v - 160) * scale, 45, (45, 164, 187))
        if beacon:
            self.signal(x + 272 * scale, y - 84 * scale, t, "intro")

    def dart(
        self,
        x: float,
        y: float,
        scale: float,
        bank: float,
        t: float,
        slot: int = 0,
        damaged: bool = False,
        power: float = 1,
    ) -> None:
        c = self.c
        b = 4 if damaged else min(8, max(0, round(bank)))
        col = ECHO[slot] if slot else (41, 189, 253)
        jets = JETS[b][:1] if damaged else JETS[b]
        for u, v in jets:
            self.plume(x + (u - 256) * scale, y + (v - 256) * scale, scale * power * 202, t, col)
        image = hologram(b, slot) if slot else art("damaged" if damaged else f"dart{b}")
        c.img(resized(image, scale), x, y)
        for u, v in jets:
            c.glow(x + (u - 256) * scale, y + (v - 256) * scale, 64, tint(col, 0.66))
        if damaged:
            c.glow(x - 88 * scale, y + 63 * scale, 34, (100, 26, 4))
            for i in range(5):
                age = (t + 0.043 * i) % 1.41
                if age < 0.6:
                    sx = x - (88 + age * (124 + i * 43)) * scale
                    sy = y + (63 + age * (63 + 38 * sin(i * 17))) * scale
                    c.line((sx, sy), (sx + 6 * scale, sy - scale), tint(GOLD, 1 - age / 0.6), 2)

    def approach(self, mission: int, elapsed: float, width: int, height: int) -> pg.Surface:
        """Render the flyby on the shared canvas before drawing the menu."""
        c = self.c
        t = 2.0 if self.settings.reduced else elapsed
        if mission == CONVOY:
            c.screen.blit(backdrop(), (0, 0))
            self.ferry(1004 + 54 * sin(t / 3), 189, 0.60, t)
            self.dart(204 + 38 * sin(t), 370, 0.57, 4 + 2 * sin(t), t)
            kestrel(c, 644 + 68 * sin(t * 0.8), 266 + 18 * sin(t), 4.6, t)
            return self._frame(width, height)
        sky(c, mission, t)
        phase = t % 8
        y = 240 + 33 * sin(t * 0.76) - 28 * (1 - ease(t))
        spread = 0.53 + 0.47 * ease(t / 1.6)
        sync = ease((phase - 3.2) / 1.2) * (1 - ease((phase - 6) / 1.2))
        self.carrier(t, y, spread, sync=sync, mission=mission, turret=not (mission == 2 and sync))
        escort = sprite(("fighter", "jammer", "salvager", "tracker", "guard")[mission])
        for i in range(3):
            age = (t - i * 0.33) % 4
            for sign in (-1, 1):
                x = 640 + sign * (165 + 143 * age + 34 * i)
                drop = y + 46 + 88 * age
                c.glow(x, drop - 24, 38, (169, 62, 11))
                c.img(escort, x, drop)
        # Kit crosses the foreground on a separate plane from the launch deck.
        u = (t + 0.5) % 6
        if u < 3.2:
            self.dart(-218 + 556 * u, 468 - 92 * u + 62 * sin(1.5 * u), 0.68, 4 + 4 * sin(u * 2), t)
        return self._frame(width, height)

    def _frame(self, width: int, height: int) -> pg.Surface:
        c = self.c
        h = round(1280 * height / width)
        frame = c.screen.subsurface(pg.Rect(px(0, 280 - h / 2), px(1280, h)))
        return pg.transform.smoothscale(frame, px(width, height))

    def carrier(
        self,
        t: float,
        y: float,
        spread: float = 1,
        blast: float = 0,
        sync: float = 0,
        *,
        turret: bool = True,
        mission: int = 0,
    ) -> None:
        c = self.c
        fleet.hull(c, mission, t, y, fold=1 - spread, link=ease((sync - 0.75) * 4), blast=blast)
        if not blast:
            for sign in (-1, 1):
                x = 640 + sign * (417 - 226 * (1 - spread))
                c.glow(
                    x, y + 39 - 83 * (1 - spread), 78, (236, 68, 18) if not sync else (7, 177, 186)
                )
        if blast:
            self.breakup(blast, y)
            return
        if sync:
            for sign in (-1, 1):
                x = 640 + sign * 417
                c.arc(x, y + 39, 35, 0, 1, TEAL, 4)
                c.line((x, y + 39), (x - sign * 417 * sync, y + 39 - 39 * sync), TEAL, 3)
        for sign, side in ((-1, "l"), (1, "r")):
            c.img(
                fleet.armor(mission, "door_" + side),
                640 + sign * (26 + 50 * ease((sync - 0.75) * 4)),
                y,
            )
        c.glow(640, y, 100, (255, 42, 9) if sync else (148, 36, 6))
        if sync == 1:
            c.disc(640, y, 32, ORANGE)
            c.glow(640, y, 142, (255, 136, 21))
            c.disc(640, y, 18, WHITE)
        # Opening the armor doesn't disable the independently destructible sweep turret.
        if not turret:
            return
        c.img(fleet.armor(mission, "turret"), 640, y + 90)
        c.glow(640, y + 90, 105, (223, 58, 9))
        for i in range(3):
            c.arc(640, y + 90, 46, i / 3 + t * 0.16, 0.18, ORANGE)

    def breakup(self, t: float, y: float, x: float = 640) -> None:
        c = self.c
        for angle, speed, start in self.fragments:
            time = t - start
            if time < 0:
                continue
            dx, dy = cos(angle) * speed, sin(angle) * speed * 0.61
            x1, y1 = x + dx * time, y + dy * time + 20 * time**2
            if 0 < x1 < 1280 and 0 < y1 < 540:
                col = WHITE if speed > 370 else GOLD
                c.line(
                    (x1, y1), (x1 + dx * 0.065, y1 + dy * 0.065), tint(col, max(0, 1 - time / 4)), 2
                )
        for i in range(7):
            age = t - i * 0.22
            if age >= 0:
                x1, y1 = x + (-1) ** i * i * 52, y + 32 * sin(i * 11)
                f = max(0, 1 - age / 2.5)
                if f:
                    radius = int(12 * f) + 1
                    c.glow(x1, y1, radius * 17, (196, 46, 5))
                    c.glow(x1, y1, radius * 10, (251, 161, 55))
                    c.glow(x1, y1, radius * 5, (255, 204, 131))
        if t < 2.4:
            c.arc(x, y, 35 + 200 * t, 0, 1, tint(GOLD, 1 - t / 2.4))
        if t < 0.5 and self.settings.flashes:
            c.shade(int(15 * self.settings.flashes * (1 - 2 * t)), WHITE)

    def intro(self, t: float, sample: pg.mixer.Sound | None) -> None:
        _, memory, ferry, lock, promise, _ = TIMES["intro"]
        c = self.c
        if t < ferry:
            self.background(t)
            _terminal(c, t)
            self.ferry(393 + 46 * t, 341 - 11 * t, 1.16 - 0.05 * t, t, True)
            if t >= memory:
                u = (t - memory) / (ferry - memory)
                self.dart(
                    -240 + 1840 * u, 552 - 448 * u, 1.27 - 0.33 * u, 4 + 4 * sin(2 * pi * u), t
                )
        elif t < lock:
            # Pull wide to show what is blocking the ferry's route out of Lumen.
            u = t - ferry
            self.background(u * 0.4)
            blockade_seal(c, 78, 121)
            c.mono("BLOCKADE ORDER", 111, 106, ORANGE, 16, tracking=2)
            c.text("All ships return to Lumen.", 110, 138, 23)
            for side in (-1, 1):
                _gate_arch(c, 1068, 277, side)
            c.mono("SPLIT GATE", 1072, 472, TEAL, 17, "center", 3)
            x, y = 721 - 10 * u, 234 + 3 * u
            c.img(capital_ship(0), x, y)
            c.mono("CARRIER", x, y - 84, ORANGE, 17, "center", 3)
            c.glow(x, y, 68, (150, 35, 3))
            self.ferry(222 + 12 * u, 418 - 3 * u, 0.66, u)
        elif t < lock + 4.1:
            u = t - lock
            self.background(u)
            self.carrier(u, 211)
            x, y = 322 + 23 * u, 422 - 5.6 * u
            self.ferry(x, y, 0.53, u)
            aim = ease(u / 1.25)
            c.arc(640, 211, 38, 0, 1, GOLD)
            c.line((668, 182), (760, 90), GOLD)
            c.line((760, 90), (798, 90), GOLD)
            c.mono("MAIN GUN", 810, 90, GOLD, 16, tracking=2)
            tip = 640 + aim * (x - 640), 211 + aim * (y - 211)
            c.line((640, 211), tip, (122, 26, 14), 4)
            c.line((640, 211), tip, ORANGE, 2)
            c.glow(*tip, 64, (238, 55, 7))
            for i in range(4):
                c.arc(x, y, 98 - 16 * aim, i / 4 + 0.04, 0.17 * aim, ORANGE, 3)
            if aim == 1:
                c.line((x + 82, y), (706, y), ORANGE)
                c.mono("TARGET LOCK   /   MARIGOLD", 720, y, ORANGE, 18, tracking=2)
        elif t < promise:
            # Cut to the answer in the silence before Mara asks for Kit's squadron.
            u = t - (lock + 4.1)
            self.background(u, speed=2)
            x, y = 282 + 118 * u, 363 - 29 * u
            self.dart(x, y, 0.6, 4 + 2 * sin(u), u)
            c.mono("KIT   /   ECHO 07", x, y - 151, TEAL, 16, "center", 2)
        else:
            # Hold on Kit for his answer, then accelerate on the score cue.
            u = (t - promise) * 4.05 / (TIMES["intro"][-1] - promise)
            self.background(u * 1.7, speed=6)
            if u < 2.1:
                self.ferry(962 + u * 29, 258 - u * 12, 0.54, t)
                cockpit.pilot(self, "intro", t, t - promise, sample)
                return
            boost = max(u - 2.1, 0) ** 2
            self.dart(
                356 + 92 * u + 210 * boost,
                305 - 10 * u - 52 * boost,
                1.06 - 0.1 * boost,
                4 + 4 * cos(u * 1.4),
                u,
                power=1 + boost * 0.54,
            )

    def echo(
        self, t: float, tracks: tuple[Track, ...], side: str | None, sample: pg.mixer.Sound | None
    ) -> None:
        c = self.c
        _, split, _, plan, reply, _, _ = TIMES["echo"]
        if t < 0:
            # Hold on the returning pilot before the explanation.
            u = t + PROLOGUE
            self.background(u)
            cockpit.pilot(self, "echo", t, u, sample)
            self.ripple(1 - u / PROLOGUE)
        elif t < split:
            u = t if t < 2.35 else 2.35 * (split - t) / (split - 2.35)
            self.background(u, speed=7)
            self.ferry(4 + 22 * u, 467 - 5 * u, 1.35, u)
            self.dart(-250 + 700 * u, 471 - 174 * u, 0.81, 4 + 4 * cos(u * 2), u)
            if t >= 2.35:
                self.ripple((split - t) / (split - 2.35))
        elif t < plan:
            u = t - split
            f = ease((u - 0.35) / 3)
            self.background(u)
            self.ripple(min(1, u / 3.5))
            self.dart(475 - 122 * f + 39 * u, 308 - 114 * f, 0.92 - 0.22 * f, 3 - 3 * f, u, 1)
            self.dart(475 + 137 * f + 39 * u, 308 + 47 * f, 0.9 - 0.2 * f, 3 + 5 * f, u)
            if tracks:
                tr = tracks[0]
                c.mono(
                    f"RECORDING   /   {tr.duration / HZ:.2f} s   /   {len(tr.volleys)} VOLLEYS",
                    58,
                    105,
                    TEAL,
                    15,
                )
        else:
            u = t - plan
            self.background(u)
            # The gallery demonstrates the rule. A failed recording needs a new pass.
            needs_wing = bool(tracks) and side is None
            sync = ease(1 + (t - UNLOCK) / (SYNC / HZ))
            self.carrier(u, 173, sync=sync)
            if needs_wing:
                c.mono("EXAMPLE   /   NEW ECHO NEEDED", 58, 103, GOLD, 15)
            else:
                c.mono("FLIGHT PLAN   /   RELAYS AT 16 s", 58, 103, TEAL, 15)
            echo_label = "NEXT ECHO" if needs_wing else "ECHO"
            for sign in (-1, 1):
                echo = sign == (1 if side == "right" else -1)
                move = u if echo else t - reply
                x = 640 + sign * (37 + 380 * ease(move / 2.3))
                y = 490 - 90 * ease(move / 2.1)
                col = TEAL if echo else WHITE
                c.glow(x, y + 34, 77, (21, 139, 207))
                c.line((x, y + 30), (x, y + 96), TEAL, 4)
                c.img(ghost(3, 1) if echo else sprite("pilot3"), x, y)
                if move >= 1.7:
                    w = 136 if echo and needs_wing else 76
                    cx = round(x - sign * (46 + w / 2))
                    c.shade(205, x=cx - w // 2, y=round(y) - 14, w=w, h=28)
                    c.mono(echo_label if echo else "YOU", cx, y, col, 17, "center", 2)
                if move >= 2.3:
                    for i in range(4):
                        h = y - 22 - ((u * 570 + i * 43) % 170)
                        c.line((x, h), (x, h - 22), col, 3)
                        c.glow(x, h, 22, (24, 125, 184))

    def ripple(self, f: float) -> None:
        if 0 < f < 1:
            for n in range(3):
                self.c.arc(584, 297, (710 - 80 * n) * f, 0, 1, tint(TEAL, 1 - f), 1.5)

    def scope(self, u: float, tracks: tuple[Track, ...]) -> None:
        """Fit Mara's tactical replay to 4.3 seconds, ending at Kit's last pose."""
        c = self.c
        self.background(u)
        c.shade(196)
        if not tracks:
            c.mono("MARIGOLD   /   SIGNAL LOST", 640, 300, GOLD, 22, "center")
            return
        end = tracks[0].duration
        tick = min(end, round(end * u / 4.3))
        c.mono("MARIGOLD   /   TACTICAL REPLAY", 69, 108, TEAL, 16, tracking=2)
        c.mono(f"{tick / HZ:05.2f}  /  {end / HZ:05.2f} s", 824, 108, WHITE, 16, "right")
        for i in range(11):
            x = 70.0 + 75 * i
            c.line((x, 141), (x, 476), (30, 61, 80))
        for i in range(6):
            y = 141.0 + 67 * i
            c.line((70, y), (820, y), (30, 61, 80))
        c.arc(445, 310, 124, 0, 1, LINE, 1)
        c.arc(445, 310, 62, 0, 1, LINE, 1)
        # Range marks for the wing relays and gun. They stay fixed while the tracks play.
        for rx, ry in RELAYS:
            x, y = scope_point(rx, ry)
            c.line((x, y), (445, 170), LINE, 2)
            c.disc(x, y, 9, ORANGE, 1.5)
        c.diamond(445, 170, 10, ORANGE, 2)
        c.mono("CONTACTS", 875, 108, DIM, 15, tracking=2)
        for slot, track in enumerate(tracks):
            duration = min(end, track.duration)
            count = min(tick, duration)
            color = ECHO[slot]
            expired = slot > 0 and tick >= track.duration
            live = not expired and tick < end
            name = f"ECHO {slot}" if slot else "KIT"
            y = 164 + 76 * slot
            c.mono(name, 875, y, color, 17, tracking=2)
            status = "END" if expired else "LOST" if not live else "TRACK"
            c.mono(f"{status}   {count / HZ:05.2f} s", 1202, y, color if live else DIM, 15, "right")
            c.box(875, y + 19, 327, 3, LINE)
            c.box(875, y + 19, 327 * count / end, 3, color if live else tint(color, 0.45))
            if not count:
                continue
            points = [px(*scope_point(p.x, p.y)) for p in track.poses[:count:4]]
            p = track.poses[count - 1]
            x, y = scope_point(p.x, p.y)
            points.append(px(x, y))
            pg.draw.lines(c.screen, tint(color, 0.6 if live else 0.25), False, points, 3)
            if live:
                # Only trace the first few frames of each volley. Impacts can change on replay.
                for dt in range(16):
                    if shots := track.volleys.get(tick - dt):
                        shot = shots[1]
                        sx, sy = scope_point(shot.x, shot.y + dt * shot.vy / HZ)
                        c.line((sx, sy), (sx, sy - 15), tint(color, 1 - dt / 17), 2)
                c.glow(x, y, 39, tint(color, 0.68))
                c.diamond(x, y, 10, color, 2)
                c.disc(x, y, 3, WHITE)
            else:
                c.line((x - 5, y - 5), (x + 5, y + 5), color, 2)
                c.line((x + 5, y - 5), (x - 5, y + 5), color, 2)
                age = u - 4.3 * duration / end
                if age < 0.4:
                    c.arc(x, y, 12 + 92 * age, 0, 1, tint(color, 1 - age / 0.4))
        if tick == end:
            c.mono("SIGNAL LOST", 875, 473, GOLD, 20, tracking=3)

    def wreckage(self, u: float) -> None:
        c = self.c
        for angle, speed, start in self.fragments[:78]:
            x = (speed * 4 - u * (53 + start * 146)) % 1420 - 70
            y = (angle * 101 + u * 16 + 140 * start) % 660
            length = 2 + start**3 * 29
            dx, dy = length * cos(angle + u * start), length * sin(angle + u * start)
            c.poly([(x, y), (x + dx, y + dy), (x - dy * 0.48, y + dx * 0.48)], (37, 46, 59))
            c.line((x, y), (x + dx, y + dy), tint(ORANGE, 0.1 + start))

    def home(self, t: float, tracks: tuple[Track, ...]) -> None:
        _, replay, wreck, _, dawn = TIMES["home"][:5]
        if t < replay:
            self.background(t)
            self.carrier(t, 223, blast=max(0.01, t))
            if t > 3.2:
                self.wreckage(t - 3.2)
        elif t < wreck:
            self.scope(t - replay, tracks)
        elif t < dawn:
            u = t - wreck
            self.background(u * 0.65)
            if t < 12.98:
                from .bridge import reverse

                # Cut away before she releases the lever. Kit learns of it in What Mara wants.
                reverse(self.c, 0.5 * ease(u / 2.4))
                return
            self.wreckage(u)
            if t < SIGNALS["home"][0][0]:
                cockpit.pilot(self, "home", t, u, None)
                return
            zoom = ease((u - 0.4) / 5.5)
            x, y = 287 + 58 * u, 361 - 10 * u
            scale = 0.27 + 0.7 * zoom
            self.dart(x, y, scale, 4, u, damaged=True, power=0.18 + 0.3 * ease(u - 8))
            self.signal(x - 5 * scale, y - 140 * scale, t, "home")
        else:
            u = t - dawn
            self.background(u, True)
            # Match the ring from the blockade shot. Kit passes through first.
            x, y, scale = 246 + 195 * u, 400 - 42 * u, 0.74 - 0.095 * u
            _gate_arch(self.c, 640, 277, -1)
            self.ferry(x, y, scale, u)
            self.dart(300 + 204 * u, 223 - 26 * u, 0.38 - 0.05 * u, 4, u, damaged=True, power=0.65)
            _gate_arch(self.c, 640, 277, 1)
            # Wait for the stern to clear the near rim.
            clear = x - 320 * scale > 740
            self.c.shade(202, x=505, y=460, w=270, h=26)
            self.c.mono(
                "MARIGOLD THROUGH" if clear else "SPLIT GATE", 640, 472, TEAL, 17, "center", 3
            )

    def draw(
        self,
        clip: str,
        elapsed: float,
        tracks: tuple[Track, ...] = (),
        side: str | None = None,
        *,
        deaths: int = 0,
        rewinds: int = 0,
        sample: pg.mixer.Sound | None = None,
        times: tuple[float, ...] | None = None,
        crossing: Crossing | None = None,
    ) -> None:
        times = times or TIMES[clip]
        if clip == "both":
            from . import both_sides

            both_sides.draw(self, elapsed, times, crossing, sample)
            return
        if clip in BRIDGE_START and elapsed >= times[BRIDGE_START[clip]]:
            from . import bridge

            i = min(len(times) - 2, bisect_right(times, elapsed) - 1)
            bridge.draw(
                self,
                clip,
                i - BRIDGE_START[clip],
                elapsed - times[i],
                times[i + 1] - times[i],
                sample=sample,
            )
            return
        if clip not in STILLS:
            from .films import STILLS as film_stills
            from .films import draw_film

            if self.settings.reduced:
                elapsed = film_stills[clip][bisect_right(times, elapsed) - 1]
            draw_film(self, clip, elapsed, tracks, deaths, rewinds, sample)
            return
        t = elapsed
        if self.settings.reduced:
            t = -PROLOGUE / 2 if elapsed < 0 else STILLS[clip][bisect_right(times, elapsed) - 1]
        if clip == "intro":
            self.intro(t, sample)
        elif clip == "echo":
            self.echo(t, tracks, side, sample)
        else:
            self.home(t, tracks)
