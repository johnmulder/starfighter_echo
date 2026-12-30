"""Render battles, tactical warnings and post-flight effects."""

from functools import lru_cache
from math import cos, hypot, pi, sin
from random import Random

import pygame as pg

from . import elite_art, escort_art, fleet, trial_art
from .campaign import MISSIONS, TIMEOUTS, coverage
from .controls import Settings
from .convoy import CONVOY, Convoy
from .elite import Elite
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
    px,
    sprite,
    tint,
)
from .hangar import hull
from .sim import (
    BLACKOUT_PULSES,
    COPY_LENGTH,
    CORE,
    CORE_HP,
    CROSS_START,
    CROSS_X,
    HUNTER_WINDUP,
    HZ,
    NODE,
    NODE_LOCK,
    OPEN,
    RELAYS,
    REWIND,
    SHIELD_GRACE,
    SYNC,
    TURRET,
    TURRET_HP,
    Beam,
    Game,
    Pose,
    Track,
    sustained_relay,
)
from .skies import sky
from .survival import Survival
from .trials import TRIAL_BASE, TRIALS, Trial

CRIMSON = (255, 71, 92)
_ROUND = ((8, 11, DARK), (6, 9, ORANGE), (3, 6, (255, 221, 126)))
_OUTLINED_ROUND = ((14, 17, DARK), (11, 14, WHITE), *_ROUND)


@lru_cache(maxsize=21)
def ghost(bank: int, slot: int) -> pg.Surface:
    hull = sprite(f"pilot{bank}")
    outline = pg.mask.from_surface(hull).outline()
    im = pg.Surface(hull.get_size(), pg.SRCALPHA)
    color = ECHO[slot]
    pg.draw.polygon(im, (*color, 34), outline)
    pg.draw.lines(im, (*color, 200), True, outline, 2)
    pg.draw.aalines(im, (*color, 240), True, outline)
    cx = im.get_width() // 2
    for sign in (-1, 1):
        pg.draw.aalines(im, color, False, [(cx, 7), (cx + sign * 12, 59), (cx + sign * 21, 83)])
    return im


@lru_cache(maxsize=7)
def _best_outline(bank: int) -> pg.Surface:
    """Broken amber contour, distinct from the solid outlines of armed echoes."""
    source = sprite(f"pilot{bank}")
    points = pg.mask.from_surface(source).outline()
    shape = pg.Surface(source.get_size(), pg.SRCALPHA)
    pg.draw.polygon(shape, (*GOLD, 24), points)
    for i in range(0, len(points) - 1, 15):
        pg.draw.lines(shape, (*GOLD, 242), False, points[i : i + 10], 3)
    return shape


@lru_cache(maxsize=7)
def reflection(bank: int) -> pg.Surface:
    """Hostile replay of a ship's bank, seen from the opposing side."""
    hull = pg.transform.rotate(sprite(f"pilot{bank}"), 180)
    outline = pg.mask.from_surface(hull).outline()
    hull.fill((225, 39, 74), special_flags=pg.BLEND_RGB_MULT)
    for y in range(2, hull.get_height(), 6):
        hull.fill((100, 60, 90), (0, y, hull.get_width(), 3), pg.BLEND_RGB_MULT)
    pg.draw.aalines(hull, CRIMSON, True, outline)
    return hull


def mark(c: Canvas, x: float, y: float, charge: float, active: bool, r: int = 88) -> None:
    """Draw the Hunter's fixed strike radius and countdown."""
    if active:
        c.glow(x, y, 144, (227, 58, 18))
        c.arc(x, y, r, 0, 1, WHITE, 3)
        c.arc(x, y, r - 5, 0, 1, ORANGE, 5)
    else:
        c.glow(x, y, r, (86, 16, 11))
        c.arc(x, y, r, 0, 1, DARK, 5)
        c.arc(x, y, r, 0, 1, ORANGE, 2)
        c.arc(x, y, r, 0, charge, GOLD, 4)
    for i in range(4):
        dx, dy = cos(i * pi / 2), sin(i * pi / 2)
        a = r + (1 - charge) * 32
        c.line((x + a * dx, y + a * dy), (x + (a - 13) * dx, y + (a - 13) * dy), GOLD, 2)
        c.line((x + 7 * dx, y + 7 * dy), (x + 23 * dx, y + 23 * dy), ORANGE, 2)


def node(c: Canvas, x: float, y: float, down: bool = False) -> None:
    """Show the Fracture tracking node and its disabled state."""
    color = TEAL if down else GOLD
    c.glow(x, y, 70, tint(color, 0.35))
    for i in range(6):
        a = i * pi / 3
        b = a + pi / 3
        edges = [(x + 42 * cos(t), y + 42 * sin(t)) for t in (a, b)]
        c.line(edges[0], edges[1], DARK, 5)
        c.line(edges[0], edges[1], color, 2)
        c.diamond(*edges[0], 4, color)
    if down:
        c.line((x - 14, y + 14), (x + 14, y - 14), TEAL, 3)
    else:
        for a in (0.06, 0.31, 0.56, 0.81):
            c.arc(x, y, 25, a, 0.13, GOLD)
        c.diamond(x, y, 8, GOLD, 2)


class Scene:
    def __init__(self, canvas: Canvas, settings: Settings) -> None:
        self.c = canvas
        self.prefs = settings
        self.livery = 0
        self.rng = Random(1910)
        self.dust = [
            (self.rng.randrange(1280), self.rng.randrange(720), self.rng.uniform(0.2, 1))
            for _ in range(60)
        ]
        self.sparks: list[tuple[int, float, float, float, float, Color, int]] = []
        self.rings: list[tuple[int, float, float, Color, int]] = []
        self.debris: list[tuple[int, float, float, float, float, float]] = []
        self.impact = -100
        self.flash = -100

    def reset(self) -> None:
        self.sparks.clear()
        self.rings.clear()
        self.debris.clear()
        self.impact = self.flash = -100

    def update(self, g: Game) -> None:
        for e in g.events:
            if e.kind == "won" and isinstance(g, (Convoy, Trial)):
                # Only a boss victory erupts in debris.
                continue
            chips = {"kill": 4, "destroy": 15, "unlock": 9, "node": 6, "breach": 20}.get(e.kind, 0)
            if e.kind in ("turret", "core") and g.tick % 3 == 0:
                chips = 1
            if not self.prefs.reduced and chips and not isinstance(g, Trial):
                for _ in range(chips):
                    self.debris.append(
                        (
                            g.tick,
                            e.x,
                            e.y,
                            self.rng.random() * 2 * pi,
                            self.rng.uniform(60, 220),
                            self.rng.uniform(2, 8) if chips > 1 else 2.0,
                        )
                    )
            count = {
                "kill": 25,
                "destroy": 56,
                "death": 56,
                "unlock": 65,
                "breach": 49,
                "won": 150,
                "core": 4,
                "turret": 3,
                "left": 2,
                "right": 2,
                "fade": 22,
                "hit": 2,
                "hull": 30,
                "shield": 28,
                "node": 44,
                "cross": 25,
            }.get(e.kind, 0)
            col = TEAL if e.kind in ("left", "right", "fade", "unlock", "shield") else GOLD
            if isinstance(g, Trial) and e.kind in ("relay", "unlock", "cross"):
                # A clean signal pulse keeps the range steady while aiming.
                count, col = 14, TEAL
                self.rings.append((g.tick, e.x, e.y, col, 66))
            if count >= 25:
                self.rings.append((g.tick, e.x, e.y, col, 44 if e.kind == "kill" else 82))
                self.impact = g.tick
            if count >= 56:
                self.flash = g.tick
            for i in range(count // 3 if self.prefs.reduced else count):
                angle = self.rng.random() * 2 * pi
                v = self.rng.uniform(0.25, 3 if count >= 20 else 1.8)
                life = self.rng.randint(12, 58 if count >= 20 else 24)
                self.sparks.append(
                    (
                        g.tick,
                        e.x,
                        e.y,
                        cos(angle) * v,
                        sin(angle) * v,
                        WHITE if i % 4 == 0 else col,
                        life,
                    )
                )

    def background(self, seconds: float, cover: bool = False, mission: int = 0) -> None:
        if cover:
            self.c.screen.blit(sprite("cover"), (0, 0))
        elif mission == CONVOY:
            self.c.screen.blit(escort_art.backdrop(), (0, 0))
        elif TRIAL_BASE <= mission < TRIAL_BASE + len(TRIALS):
            self.c.screen.blit(trial_art.backdrop((mission - TRIAL_BASE) // 3), (0, 0))
        else:
            sky(self.c, mission, 0 if self.prefs.reduced else seconds)
        if not self.prefs.reduced:
            for x0, y0, z in self.dust:
                x = (x0 - 3 * seconds * z) % 1280
                y = (y0 + 9 * seconds * z) % 720
                self.c.line(
                    (x, y),
                    (x - 2 * z, y + z),
                    tint((141, 181, 207), z * 0.85),
                    1.4 if z > 0.89 else 1,
                )

    def _carrier(self, g: Game) -> None:
        c = self.c
        t = g.tick / HZ
        motion = 0.0 if self.prefs.reduced else t
        fold = 0 if self.prefs.reduced else (1 - min(1, t / 2.1)) ** 2
        opened = g.opened is not None
        slide = min(1, (g.tick - (g.opened or 0)) / 55) if opened else 0
        if self.prefs.reduced and opened:
            slide = 1
        fleet.hull(
            c,
            g.mission,
            motion,
            CORE[1],
            fold=fold,
            link=fleet.ease(slide),
            damage=1 - g.core_hp / CORE_HP,
        )
        for i, sign in enumerate((-1, 1)):
            dx, dy = -sign * fold * 226, -fold * 83
            x, y = RELAYS[i][0] + dx, RELAYS[i][1] + dy
            if g.jammed:
                for j in range(3):
                    c.arc(x, y, 50 + j * 10, sign * 0.25 - 0.13, 0.26, (64, 207, 157))
            if opened:
                if g.opened and g.tick - g.opened >= HZ:
                    c.disc(x, y, 23, DARK)
                    c.disc(x, y, 17, (43, 90, 104), 2)
                    continue
                c.glow(x, y, 67, (14, 107, 130))
                c.disc(x, y, 27, (6, 26, 39))
                c.arc(x, y, 23, 0, 1, TEAL)
                c.line((x - 9, y), (x - 2, y + 8), TEAL, 2)
                c.line((x - 2, y + 8), (x + 11, y - 9), TEAL, 2)
                continue
            online = g.tick >= OPEN
            locked = g.lit[i]
            if online:
                col = TEAL if locked else GOLD
                c.disc(x, y, 34, (6, 21, 31))
                c.glow(x, y, 86, tint(col, 0.72 if locked else 0.45))
                c.disc(x, y, 25, col, 2)
                c.diamond(x, y, 13 + 2 * sin(motion * 7), col, 0 if locked else 2)
                for j in range(4):
                    c.arc(x, y, 32, motion / 5 + j / 4, 0.18, col, 3)
            elif t >= 2:
                for j in range(4):
                    c.arc(x, y, 42, 0.06 + j / 4, 0.13, (123, 164, 187), 1)
                c.arc(x, y, 32, 0, g.tick / OPEN, TEAL, 2)
            if t >= 2:
                if abs(g.pilot.x - x) < 30 and not locked:
                    for angle in (0.25, 0.75):
                        c.arc(x, y, 48, angle - 0.06, 0.12, WHITE, 2)
                side = "LEFT" if i == 0 else "RIGHT"
                if g.mission in (1, 2):
                    side = "KIT" if g.mission == 1 and i == 1 else "ECHO"
                tag = "FIRE" if online else "16s"
                if locked:
                    tag = "LIT" if not g.mission else "LINKED"
                if g.mission == 1 and i == 1 and not g.legacy and not g.crossed:
                    tag = "LOCKED" if g.tick >= g.cross_end else "14s"
                if online and side == "ECHO" and not locked:
                    route = sustained_relay(g.track)
                    if route and route[1] == ("left" if i == 0 else "right"):
                        tag = "READY"
                    else:
                        tag = "RECORD"
                col = (TEAL if locked else GOLD) if online else WHITE
                label_x = x
                if g.mission == 4:
                    # Leave the space above the relay for its mirrored fighter.
                    label_x -= 124 * sign
                    c.line((label_x, y - 88), (x - 40 * sign, y - 30), col)
                c.box(label_x - 65, y - 99, 130, 23, DARK)
                c.mono(f"{side}  /  {tag}", label_x, y - 88, col, 13, "center", 0)
        if not opened:
            for active, (x, y) in zip(g.lit, RELAYS):
                if active:
                    edge = x + (33 if x < 640 else -33)
                    c.line((edge, y), CORE, TEAL, 3)
                    c.line((edge, y), CORE, WHITE)
                    f = (motion * 1.7) % 1
                    c.glow(edge + (640 - edge) * f, y + (159 - y) * f, 35, (29, 143, 157))
        if opened:
            c.glow(*CORE, 112, (195, 48, 11))
            c.disc(*CORE, 41, (165, 40, 18))
            for j in range(8):
                c.arc(*CORE, 37, j / 8 + motion * 0.3, 0.075, GOLD, 4)
                c.arc(*CORE, 26, j / 8 - motion * 0.5, 0.105, (255, 103, 27), 5)
            c.glow(*CORE, 66, (255, 144, 37))
            c.disc(*CORE, 16 + 2 * sin(motion * 8), WHITE)
        for sign, name in ((-1, "l"), (1, "r")):
            x = 640 + sign * (26 + 49 * (1 - (1 - slide) ** 3))
            door = fleet.armor(g.mission, "door_" + name)
            if g.breached is not None:
                age = (g.tick - g.breached) / HZ
                if not self.prefs.reduced and age < 0.57:
                    panel = pg.transform.rotozoom(door, sign * age * 240, 1 - age)
                    c.img(panel, x + sign * age * 399, 159 - 238 * age)
                continue
            # Moving occlusion under each armored door.
            c.shade(95, (0, 4, 12), round(x - 25), 114, 50, 99)
            c.img(door, x, 159)
        if not opened:
            c.disc(*CORE, 17, DARK)
            if g.mission == 2 and not g.turret_hp and g.tick >= OPEN:
                c.diamond(*CORE, 12, TEAL if g.center_lit else GOLD, 0 if g.center_lit else 2)
            else:
                c.disc(640, 156, 5, DIM, 2)
                c.box(634, 156, 12, 9, DIM)
            c.disc(640, 160, 1.6, DARK)
            if g.sync:
                c.arc(*CORE, 52, 0, g.sync / SYNC, TEAL, 4)
                c.box(577, 77, 126, 24, DARK)
                c.mono(f"SYNC  {g.sync * 100 // SYNC:02}%", 640, 89, TEAL, 14, "center")
            elif g.mission == 2:
                c.box(572, 77, 136, 24, DARK)
                target = "TURRET" if g.turret_hp else ("LINKED" if g.center_lit else "CORE")
                c.mono(f"KIT  /  {target}", 640, 89, TEAL if g.center_lit else WHITE, 13, "center")
        else:
            c.box(567, 76, 146, 9, DARK)
            c.box(570, 78, 140 * g.core_hp / CORE_HP, 5, GOLD)
            c.box(582, 88, 116, 20, DARK)
            c.mono("BREACHED" if g.breached else "CORE OPEN", 640, 98, GOLD, 13, "center")
        if g.turret_hp:
            c.img(fleet.armor(g.mission, "turret"), *TURRET)
            c.glow(*TURRET, 37, (131, 44, 2))
            if g.turret_hp < TURRET_HP or t > 1:
                c.box(606, 284, 68, 6, DARK)
                c.box(608, 285, 64 * g.turret_hp / TURRET_HP, 4, ORANGE)
        fleet.damage(c, g, motion)
        fleet.warnings(c, g)
        if self.prefs.contrast:
            # Reinforce the arrow where each wing gun crosses the pilot's altitude.
            for lane in g.barrage:
                y = g.pilot.y - 30
                x = lane.x_at(y)
                for color, width in ((DARK, 7), (WHITE, 3)):
                    for sign in (-1, 1):
                        c.line((x + sign * 10, y - 10), (x, y), color, width)

    def _trail(self, track: Track, tick: int, owner: int) -> None:
        power = self.prefs.trails / 10
        if not power:
            return
        poses = track.poses
        for n in range(0, min(100, tick - 5), 4):
            if owner and n % 16 == 12:
                continue
            a, b = poses[tick - 1 - n], poses[tick - 5 - n]
            col = ECHO[owner] if owner else (82, 210, 255)
            f = (0.75 if owner else 0.53) * power * (1 - n / 100)
            for dx in (-10, 10):
                self.c.line(
                    (a.x + dx, a.y + 25 + n * 0.9),
                    (b.x + dx, b.y + 25 + (n + 4) * 0.9),
                    tint(col, f),
                    1.4,
                )

    def _ship(self, p: Pose, slot: int, tick: int) -> None:
        c = self.c
        x, y = p.x, p.y
        bank = round(3 * p.bank) + 3
        for sign in (-1, 1):
            a = x + sign * 10 * cos(0.63 * p.bank)
            b = y + 25
            c.glow(a, b, 29, (15, 98, 151))
            h = (15 if slot else 26) + (0 if self.prefs.reduced else 4 * sin(tick * 0.26))
            c.poly([(a - 3, b), (a, b + h), (a + 3, b)], ECHO[slot] if slot else TEAL)
            c.line((a, b), (a, b + h * 0.65), WHITE, 2)
        if slot:
            c.img(ghost(bank, slot), x, y)
            c.stripes(x - 3 * slot, y + 10, ECHO[slot], slot, 8)
        else:
            c.img(hull(self.livery, bank), x, y)
            # Outboard points keep the live ship readable over the brighter echoes.
            for sign in (-1, 1):
                d = sign * (31 if p.focus else 38)
                c.poly([(x + d, y), (x + d + sign * 6, y - 5), (x + d + sign * 6, y + 5)], WHITE)
            if p.focus:
                for n in range(4):
                    c.arc(x, y, 14, n * 0.25 + 0.04, 0.17, TEAL, 1.5)
            c.diamond(x, y, 9, DARK)
            c.diamond(x, y, 8, TEAL, 1)
            c.diamond(x, y, 4, WHITE)

    def _reference(self, tr: Track, tick: int, live: Pose) -> None:
        """Draw the personal-best path and hide its outline near the live ship."""
        if not 0 < tick <= tr.duration:
            return
        p = tr.poses[tick - 1]
        if self.prefs.trails and not self.prefs.reduced:
            for ago in range(0, min(HZ, tick - 5), 10):
                a, b = tr.poses[tick - 1 - ago], tr.poses[tick - 6 - ago]
                strength = (1 - ago / HZ) * self.prefs.trails / 10
                self.c.line((a.x, a.y), (b.x, b.y), tint(GOLD, strength), 1.5)
        # Keep a shared route readable when both pilots take the same lane.
        if hypot(p.x - live.x, p.y - live.y) > 50:
            self.c.img(_best_outline(round(3 * p.bank) + 3), p.x, p.y)
        x, y = p.x + (-62 if p.x <= live.x else 62), p.y
        if not 20 <= x <= 1260:
            x, y = p.x, p.y - 56
        self.c.box(x - 16, y - 10, 32, 20, DARK)
        self.c.mono("PB", x, y, GOLD, 14, "center")

    def _dashes(self, a: Point, b: Point, color: Color, *, danger: bool = True) -> None:
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = max(1, int(hypot(dx, dy) / 14))
        for i in range(n):
            start = a[0] + i * dx / n, a[1] + i * dy / n
            end = a[0] + (i + 0.57) * dx / n, a[1] + (i + 0.57) * dy / n
            if danger and self.prefs.contrast:
                self.c.line(start, end, DARK, 7)
                self.c.line(start, end, WHITE, 4)
            self.c.line(start, end, color, 1.4)

    def _beam(self, beam: Beam) -> None:
        c = self.c
        if beam.active:
            for w, col in ((26, (93, 24, 17)), (20, ORANGE), (11, GOLD), (5, WHITE)):
                c.line(TURRET, beam.target, col, w)
        else:
            self._dashes(TURRET, beam.target, ORANGE)
            self._dashes(TURRET, beam.end, (150, 67, 44))
            c.arc(*TURRET, 39, 0, beam.charge, GOLD, 3)
        c.glow(*TURRET, 76, (229, 76, 11))

    def _signal(self, g: Game) -> None:
        """Show Mara's three signal bars even when flashes are off."""
        c = self.c
        has_left = coverage(g.echoes, wing="left") is not None
        ready = CROSS_START <= g.tick < g.cross_end
        if not has_left:
            color, label = TEAL, "RECORD LEFT"
        elif g.crossed:
            color, label = TEAL, "CHANNEL OPEN"
        elif ready:
            color, label = GOLD, "CROSS  RIGHT"
        elif g.tick >= g.cross_end:
            color, label = ORANGE, "GATE CLOSED"
        else:
            color, label = WHITE, f"LIGHT IN {(CROSS_START - g.tick) / HZ:.1f} s"
        c.box(487, 74, 306, 36, DARK)
        c.mono(label, 625, 92, color, 15)
        for i, (start, duration) in enumerate(BLACKOUT_PULSES):
            lit = ready if i == 2 else start <= g.tick < start + duration
            x, width = 501 + i * 30, 52 if i == 2 else 20
            if lit and self.prefs.flashes and not self.prefs.reduced:
                c.glow(x + width / 2, 92, 37, tint(GOLD, self.prefs.flashes / 10))
            c.box(x, 87, width, 10, GOLD if g.tick >= start else DIM, 0 if g.tick >= start else 1)
        if has_left and not g.crossed and g.tick < g.cross_end:
            self._dashes((CROSS_X, 285), (CROSS_X, 650), GOLD if ready else DIM, danger=False)
            if ready:
                for x in (CROSS_X - 28, CROSS_X, CROSS_X + 28):
                    c.line((x - 9, 462), (x, 471), GOLD, 3)
                    c.line((x - 9, 480), (x, 471), GOLD, 3)

    def _node(self, g: Game) -> None:
        if g.tick > NODE_LOCK + HUNTER_WINDUP + 2 * HZ:
            return
        c = self.c
        node(c, *NODE, g.node_down)
        if g.node_down:
            label = "NODE OFFLINE"
        elif g.tick < NODE_LOCK:
            label = f"NODE  /  {(NODE_LOCK - g.tick) / HZ:.1f} s"
        else:
            label = "NODE"
        x, y = NODE
        c.box(x + 108, y - 13, 149, 26, DARK)
        c.mono(label, x + 182, y, TEAL if g.node_down else GOLD, 13, "center")

    def _copies(self, g: Game) -> None:
        c = self.c
        if not g.opened and not coverage(g.echoes) and -3 * HZ <= g.copy_age < COPY_LENGTH:
            active = g.copy_age >= 0
            remain = (COPY_LENGTH if active else 0) - g.copy_age
            label = "COPYING" if active else "SCAN IN"
            c.box(535, 77, 210, 28, DARK)
            c.mono(
                f"{label}  {remain / HZ:.1f} s", 640, 90, GOLD if active else WHITE, 15, "center"
            )
            if active:
                c.box(535, 105, 210 * remain / COPY_LENGTH, 3, GOLD)
        # Merge near-identical lanes from converging shots without hiding wide fans.
        last = -100.0
        for x in sorted(g.mirror_lanes):
            if x - last < 14:
                continue
            last = x
            self._dashes((x, 215), (x, 647), CRIMSON)
            c.poly([(x - 7, 640), (x + 7, 640), (x, 652)], CRIMSON)

    def _timeout(self, mission: int, elapsed: float) -> None:
        c = self.c
        t = min(1, elapsed / 0.42)
        if mission == 0:
            y = 160 + min(1, elapsed * 3.2) * 575
            c.glow(*CORE, 180, (229, 77, 6))
            c.line(CORE, (640, y), ORANGE, 28)
            c.line(CORE, (640, y), WHITE, 9)
            c.line((0, y), (1280, y), GOLD, 5)
            return
        if mission == 1:
            for i in range(64):
                y = (i * 53 + int(840 * t)) % 720
                c.line((0, y), (1280, y), (46, 92, 88), 3 if i % 5 else 12)
        elif mission == 2:
            for i in range(20):
                c.box(480 + i * 16, 281, 12, 31, DARK if i < t * 20 else GOLD)
        elif mission == 3:
            mark(c, 640, 370, t, t == 1, 190 - int(132 * t))
        else:
            for i in range(3):
                c.arc(*CORE, 86 + 145 * i + 180 * t, 0.29, 0.42, CRIMSON, 5)
        c.box(427, 342, 426, 56, DARK)
        c.mono(TIMEOUTS[mission], 640, 370, ORANGE, 23, "center", 3)

    def _effects(self, tick: int) -> None:
        self.debris = [d for d in self.debris if 0 <= tick - d[0] < HZ]
        if not self.prefs.reduced:
            for start, x, y, angle, speed, size in self.debris:
                age = (tick - start) / HZ
                fleet.fragment(
                    self.c,
                    x + speed * age * cos(angle),
                    y + speed * age * sin(angle),
                    angle + age * speed / 15,
                    size * (1 - age),
                    1 - age,
                )
        self.rings = [ring for ring in self.rings if 0 <= tick - ring[0] < 40]
        if not self.prefs.reduced:
            for start, x, y, col, radius in self.rings:
                frac = (tick - start) / 40
                r = radius * (1 - (1 - frac) ** 3)
                if self.prefs.flashes:
                    c = tint(col, self.prefs.flashes / 10)
                    self.c.glow(x, y, max(1, round(2 * radius * (1 - frac))), c)
                for i in range(5):
                    self.c.arc(x, y, r, i / 5, 0.19 - 0.1 * frac, tint(col, 1 - frac), 1.5)
        self.sparks = [s for s in self.sparks if 0 <= tick - s[0] < s[-1]]
        for start, x, y, vx, vy, col, life in self.sparks:
            a = tick - start
            f = 1 - a / life
            self.c.line(
                (x + vx * a, y + vy * a),
                (x + vx * (a + 4 * f), y + vy * (a + 4 * f)),
                tint(col, f),
                1.4,
            )
        if 0 <= tick - self.flash < 7 and self.prefs.flashes and not self.prefs.reduced:
            self.c.shade((7 - (tick - self.flash)) * self.prefs.flashes, WHITE)

    def aftermath(self, g: Game, seconds: float) -> None:
        """Show the final ship behind the controls after the clock stops."""
        self.background(g.tick / HZ + seconds, mission=g.mission)
        if isinstance(g, Trial):
            trial_art.field(self.c, g, self.prefs.reduced)
        elif isinstance(g, Convoy):
            escort_art.kestrel(self.c, *g.ship, 1, 0 if self.prefs.reduced else seconds)
        elif g.outcome == "won" and not self.prefs.reduced and seconds < 2.5:
            fleet.breakup(self.c, g.mission, seconds, self.prefs.flashes)

    def _escape(self, g: Game, seconds: float) -> None:
        self.aftermath(g, seconds)
        c = self.c
        tick = g.tick + int(seconds * HZ)
        self._effects(tick)
        # The camera follows the winning pilot through the breach after time stops.
        for f in g.fighters:
            side = -1 if f.x < 640 else 1
            c.img(sprite(f.kind), f.x + side * seconds * 365, f.y + seconds * 121)
        coast = fleet.ease(seconds / 0.75)
        y = g.pilot.y - (g.pilot.y + 80) * seconds**2 * 1.72
        x = g.pilot.x + (640 - g.pilot.x) * coast
        if self.prefs.trails:
            for side in (-1, 1):
                end = min(660.0, y + 48 + 340 * seconds)
                c.line(
                    (x + 10 * side, y + 24),
                    (x + 10 * side, end),
                    tint(TEAL, self.prefs.trails / 10),
                    2,
                )
        self._ship(Pose(x, y, g.pilot.bank * (1 - coast)), 0, tick)
        c.box(0, 0, 1280, 43, DARK)
        c.box(0, 661, 1280, 59, DARK)
        c.mono(f"{MISSIONS[g.mission].target.upper()} DESTROYED", 55, 691, GOLD, 16, tracking=2)
        c.mono(
            f"{g.tick / HZ:.2f} s   /   {MISSIONS[g.mission].result.upper()}",
            1225,
            691,
            WHITE,
            16,
            "right",
        )

    def flight(
        self,
        g: Game,
        solo: int = -1,
        ending: float = 0,
        rewind: bool = False,
        reference: Track | None = None,
    ) -> None:
        c = self.c
        if (
            g.outcome == "won"
            and ending > 0
            and not self.prefs.reduced
            and not isinstance(g, (Convoy, Trial))
        ):
            self._escape(g, ending)
            return
        self.background(g.tick / HZ, mission=g.mission)
        if isinstance(g, Trial):
            trial_art.field(c, g, self.prefs.reduced)
        elif isinstance(g, Convoy):
            escort_art.crossing(c, g, self.prefs.reduced)
        elif not isinstance(g, Survival):
            self._carrier(g)
        if reference and solo in (-1, 0):
            self._reference(reference, g.tick, g.pilot)
        if g.tick < 3 * HZ and self.prefs.trails:
            for slot, tr in enumerate(g.echoes, 1):
                if solo not in (-1, slot):
                    continue
                points = [px(p.x, p.y) for p in tr.poses[::10]]
                if len(points) > 1:
                    pg.draw.aalines(
                        c.screen,
                        tint(TEAL, self.prefs.trails / 20 * (1 - g.tick / (3 * HZ))),
                        False,
                        points,
                    )
        if g.beam and not g.beam.active:
            sector = pg.Surface(px(1280, 472), pg.SRCALPHA)
            pg.draw.polygon(
                sector,
                (*ORANGE, 12 + int(g.beam.charge * 35)),
                [px(x, y - 248) for x, y in (TURRET, g.beam.target, g.beam.end)],
            )
            c.screen.blit(sector, px(0, 248))
        if not g.legacy and not isinstance(g, Survival):
            if g.mission == 1 and g.jammed and g.tick < OPEN:
                self._signal(g)
            elif g.mission == 3:
                self._node(g)
            elif g.mission == 4:
                self._copies(g)
        for f in g.fighters:
            if f.lock:
                self._dashes((f.x, f.y), f.lock, (205, 90, 56))
                c.diamond(*f.lock, 11, GOLD, 1)
                c.arc(f.x, f.y, 24, 0, f.charge, GOLD)
            c.glow(f.x, f.y - 13, 27, (159, 58, 4))
            c.img(sprite(f.kind), f.x, f.y)
        for enemy in g.reflections:
            x, y = enemy.x, enemy.y
            if enemy.charge:
                c.glow(x, y, 80, (126, 17, 38))
                c.arc(x, y, 35, 0, enemy.charge, CRIMSON, 3)
                if enemy.active:
                    c.line((x - 19, y + 36), (x + 19, y + 36), GOLD, 2)
            c.img(reflection(3 - round(3 * enemy.bank)), x, y)
            c.stripes(x - 3 * enemy.owner, y - 11, CRIMSON, enemy.owner, 8)
        if rewind:
            # Sample the exact launches in the last second, then collapse toward the cockpit.
            k = min(1, ending / 0.46)
            for i in range(max(1, g.tick - HZ), g.tick + 1):
                for launch in g.track.volleys.get(i, ()):
                    age = (g.tick - i) / HZ
                    x = g.pilot.x * k + (launch.x + launch.vx * age) * (1 - k)
                    y = g.pilot.y * k + (launch.y + launch.vy * age) * (1 - k)
                    c.line((x, y), (x, y + 22 * (1 - k)), TEAL, 2)
        else:
            for shot in g.shots:
                if solo not in (-1, shot.owner):
                    continue
                color = ECHO[shot.owner]
                tail = (shot.x - shot.vx * 0.017, shot.y + 16)
                c.glow(shot.x, shot.y + 5, 14, (26, 82, 106))
                c.line((shot.x, shot.y), tail, (24, 84, 115) if shot.owner else (29, 161, 213), 3.5)
                c.line((shot.x, shot.y), tail, color, 1.5)
        # Keep the strike warning, cockpit and incoming fire readable through explosions.
        self._effects(g.tick + int(ending * HZ))
        if isinstance(g, Elite):
            elite_art.squad(c, g, self.prefs.reduced)
        if isinstance(g, Trial):
            trial_art.instruments(c, g)
        if isinstance(g, Convoy):
            escort_art.warnings(c, g)
            if g.outcome == "won" and ending > 0:
                c.box(0, 0, 1280, 55, DARK)
                c.mono("KESTREL DOCKED", 30, 28, escort_art.MINT, 19, tracking=3)
                c.mono(f"HULL   {g.hull} / {g.max_hull}", 1250, 28, WHITE, 16, "right")
        if g.hunter:
            target = g.hunter
            mark(c, target.x, target.y, target.charge, target.active, target.radius)
            y = target.y - target.radius - 23 if target.y >= 530 else target.y + target.radius + 23
            x = min(1215, max(65, target.x))
            c.box(x - 60, y - 11, 120, 22, DARK)
            c.mono(f"E{target.owner}  /  STRIKE", x, y, GOLD, 13, "center", 0)
        for slot, track in enumerate(g.echoes, 1):
            if 0 < g.tick < track.duration and solo in (-1, slot):
                self._trail(track, g.tick, slot)
                self._ship(track.poses[g.tick - 1], slot, g.tick)
        show_pilot = solo in (-1, 0) and (
            g.outcome in ("flying", "rewind", "won", "convoy")
            or (isinstance(g, Trial) and g.outcome == "timeout")
        )
        if show_pilot:
            self._trail(g.track, g.tick, 0)
            self._ship(g.pilot, 0, g.tick)
            if g.invulnerable:
                c.arc(g.pilot.x, g.pilot.y, 46, 0, g.invulnerable / SHIELD_GRACE, TEAL, 3)
            for i in range(g.shields):
                c.diamond(g.pilot.x + (i * 2 - 1) * 19, g.pilot.y + 30, 4, TEAL)
            if g.rewind:
                c.arc(g.pilot.x, g.pilot.y, 37, 0, g.rewind / REWIND, TEAL, 3)
        if g.beam:
            self._beam(g.beam)
        if g.outcome == "timeout" and rewind and not isinstance(g, Trial):
            self._timeout(g.mission, ending)
        for bullet in g.bullets:
            x, y = bullet.x, bullet.y
            crossfire = isinstance(g, Elite) and bullet.flanker
            if self.prefs.contrast and (crossfire or bullet.owner <= -2):
                c.disc(x, y, 16, DARK)
                c.disc(x, y, 14, WHITE)
            if crossfire:
                elite_art.crossfire(c, bullet)
                continue
            if bullet.barrage:
                # The long twin tail distinguishes a wing gun from an escort.
                for offset in (-3, 3):
                    c.line(
                        (x + offset, y),
                        (x + offset - bullet.vx * 0.08, y - bullet.vy * 0.08),
                        ORANGE,
                        2,
                    )
                c.glow(x, y, 36, (220, 68, 10))
                if self.prefs.contrast:
                    c.diamond(x, y, 19, DARK)
                    c.diamond(x, y, 16, WHITE)
                c.diamond(x, y, 12, DARK)
                c.diamond(x, y, 9, ORANGE)
                c.diamond(x, y, 5, WHITE)
                continue
            if bullet.owner <= -2:
                c.glow(x, y, 25, (162, 24, 45))
                c.disc(x, y, 10, DARK)
                c.disc(x, y, 7, CRIMSON)
                c.disc(x, y, 3, WHITE)
                continue
            c.glow(x, y, 24, (178, 42, 5))
            for w, h, col in _OUTLINED_ROUND if self.prefs.contrast else _ROUND:
                c.poly(
                    [
                        (x, y - h),
                        (x + w, y - 2),
                        (x + w, y + 2),
                        (x, y + h),
                        (x - w, y + 2),
                        (x - w, y - 2),
                    ],
                    col,
                )
        if self.prefs.contrast and show_pilot and g.bullets:
            # An outline on a near miss must never cover the cockpit hit point.
            c.diamond(g.pilot.x, g.pilot.y, 6, DARK)
            c.diamond(g.pilot.x, g.pilot.y, 4, WHITE)
        strength = max(0, 1 - (g.tick + ending * HZ - self.impact) / 24) * self.prefs.shake
        if strength and not self.prefs.reduced:
            c.screen.scroll(round(strength * sin(g.tick * 2)), round(strength * cos(g.tick * 2)))
