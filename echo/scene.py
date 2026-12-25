"""The battlefield. All secondary motion is cosmetic and follows the mission clock."""

from functools import lru_cache
from math import cos, hypot, pi, sin
from random import Random

import pygame as pg

from .controls import Settings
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
from .sim import (
    CORE,
    CORE_HP,
    HZ,
    OPEN,
    RELAYS,
    REWIND,
    SYNC,
    TURRET,
    TURRET_HP,
    Beam,
    Game,
    Pose,
    Track,
)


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


def relay_route(track: Track, start: int = 0) -> tuple[int, str] | None:
    return next(
        ((tick, kind) for tick, kind in track.hits if tick >= start and kind in ("left", "right")),
        None,
    )


class Scene:
    def __init__(self, canvas: Canvas, settings: Settings) -> None:
        self.c = canvas
        self.prefs = settings
        self.rng = Random(1910)
        self.dust = [
            (self.rng.randrange(1280), self.rng.randrange(720), self.rng.uniform(0.2, 1))
            for _ in range(60)
        ]
        self.sparks: list[tuple[int, float, float, float, float, Color, int]] = []
        self.impact = -100
        self.flash = -100

    def reset(self) -> None:
        self.sparks.clear()
        self.impact = self.flash = -100

    def update(self, g: Game) -> None:
        for e in g.events:
            count = {
                "kill": 25,
                "destroy": 56,
                "death": 56,
                "unlock": 65,
                "won": 150,
                "core": 4,
                "turret": 3,
                "left": 2,
                "right": 2,
                "fade": 22,
                "hit": 2,
            }.get(e.kind, 0)
            if count >= 25:
                self.impact = g.tick
            if count >= 56:
                self.flash = g.tick
            for i in range(count):
                angle = self.rng.random() * 2 * pi
                v = self.rng.uniform(0.25, 3 if count >= 20 else 1.8)
                col = TEAL if e.kind in ("left", "right", "fade", "unlock") else GOLD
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

    def background(self, seconds: float, cover: bool = False) -> None:
        self.c.screen.blit(sprite("cover" if cover else "orbit"), (0, 0))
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
        fold = 0 if self.prefs.reduced else (1 - min(1, t / 2.1)) ** 2
        opened = g.opened is not None
        slide = min(1, (g.tick - (g.opened or 0)) / 55) if opened else 0
        if self.prefs.reduced and opened:
            slide = 1
        for i, (name, sign) in enumerate((("l", -1), ("r", 1))):
            dx, dy = -sign * fold * 226, -fold * 83
            c.img(sprite("wing_" + name), 640 + 293 * sign + dx, 165 + dy)
            x, y = RELAYS[i][0] + dx, RELAYS[i][1] + dy
            if opened:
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
                c.diamond(x, y, 13 + 2 * sin(t * 7), col, 0 if locked else 2)
                for j in range(4):
                    c.arc(x, y, 32, t / 5 + j / 4, 0.18, col, 3)
            elif t >= 2:
                for j in range(4):
                    c.arc(x, y, 42, 0.06 + j / 4, 0.13, (123, 164, 187), 1)
                c.arc(x, y, 32, 0, g.tick / OPEN, TEAL, 2)
            if t >= 2:
                if abs(g.pilot.x - x) < 30 and not locked:
                    for angle in (0.25, 0.75):
                        c.arc(x, y, 48, angle - 0.06, 0.12, WHITE, 2)
                side = "LEFT" if i == 0 else "RIGHT"
                tag = ("LINKED" if locked else "FIRE") if online else "16s"
                col = (TEAL if locked else GOLD) if online else WHITE
                c.box(x - 65, y - 99, 130, 23, DARK)
                c.mono(f"{side}  /  {tag}", x, y - 88, col, 13, "center", 0)
        c.img(sprite("body"), 640, 168)
        if not opened:
            for active, (x, y) in zip(g.lit, RELAYS):
                if active:
                    edge = x + (33 if x < 640 else -33)
                    c.line((edge, y), CORE, TEAL, 3)
                    c.line((edge, y), CORE, WHITE)
                    f = (t * 1.7) % 1
                    c.glow(edge + (640 - edge) * f, y + (159 - y) * f, 35, (29, 143, 157))
        if opened:
            c.glow(*CORE, 112, (195, 48, 11))
            c.disc(*CORE, 41, (165, 40, 18))
            for j in range(8):
                c.arc(*CORE, 37, j / 8 + t * 0.3, 0.075, GOLD, 4)
                c.arc(*CORE, 26, j / 8 - t * 0.5, 0.105, (255, 103, 27), 5)
            c.glow(*CORE, 66, (255, 144, 37))
            c.disc(*CORE, 16 + 2 * sin(t * 8), WHITE)
        for sign, name in ((-1, "l"), (1, "r")):
            x = 640 + sign * (26 + 49 * (1 - (1 - slide) ** 3))
            # Moving occlusion under each armored door.
            c.shade(95, (0, 4, 12), round(x - 25), 114, 50, 99)
            c.img(sprite("door_" + name), x, 159)
        if not opened:
            c.disc(*CORE, 14, DARK)
            c.disc(640, 156, 5, DIM, 2)
            c.box(634, 156, 12, 9, DIM)
            c.disc(640, 160, 1.6, DARK)
            if g.sync:
                c.arc(*CORE, 52, 0, g.sync / SYNC, TEAL, 4)
        else:
            c.box(567, 76, 146, 9, DARK)
            c.box(570, 78, 140 * g.core_hp / CORE_HP, 5, GOLD)
            c.mono("CORE", 640, 98, WHITE, 12, "center")
        if g.turret_hp:
            c.img(sprite("turret"), *TURRET)
            c.glow(*TURRET, 37, (131, 44, 2))
            if g.turret_hp < TURRET_HP or t > 1:
                c.box(606, 284, 68, 6, DARK)
                c.box(608, 285, 64 * g.turret_hp / TURRET_HP, 4, ORANGE)
        else:
            c.disc(*TURRET, 12, DARK)
            c.glow(*TURRET, 27, (103, 38, 8))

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
            h = (15 if slot else 26) + 4 * sin(tick * 0.26)
            c.poly([(a - 3, b), (a, b + h), (a + 3, b)], ECHO[slot] if slot else TEAL)
            c.line((a, b), (a, b + h * 0.65), WHITE, 2)
        if slot:
            c.img(ghost(bank, slot), x, y)
            c.stripes(x - 3 * slot, y + 10, ECHO[slot], slot, 8)
        else:
            c.img(sprite(f"pilot{bank}"), x, y)
            if p.focus:
                for n in range(4):
                    c.arc(x, y, 13, n * 0.25 + 0.04, 0.17, TEAL, 1.5)
            c.diamond(x, y, 7, DARK)
            c.diamond(x, y, 4, WHITE)

    def _dashes(self, a: Point, b: Point, color: Color) -> None:
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = max(1, int(hypot(dx, dy) / 14))
        for i in range(n):
            self.c.line(
                (a[0] + i * dx / n, a[1] + i * dy / n),
                (a[0] + (i + 0.57) * dx / n, a[1] + (i + 0.57) * dy / n),
                color,
                1.4,
            )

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

    def _effects(self, tick: int) -> None:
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
        if 0 <= tick - self.flash < 7 and self.prefs.flashes:
            self.c.shade((7 - (tick - self.flash)) * self.prefs.flashes, WHITE)

    def flight(self, g: Game, solo: int = -1, ending: float = 0, rewind: bool = False) -> None:
        c = self.c
        self.background(g.tick / HZ)
        self._carrier(g)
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
        for f in g.fighters:
            if f.lock:
                self._dashes((f.x, f.y), f.lock, (205, 90, 56))
                c.diamond(*f.lock, 11, GOLD, 1)
                c.arc(f.x, f.y, 24, 0, f.charge, GOLD)
            c.glow(f.x, f.y - 13, 27, (159, 58, 4))
            c.img(sprite("fighter"), f.x, f.y)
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
        for slot, track in enumerate(g.echoes, 1):
            if 0 < g.tick < track.duration and solo in (-1, slot):
                self._trail(track, g.tick, slot)
                self._ship(track.poses[g.tick - 1], slot, g.tick)
        if solo in (-1, 0) and g.outcome in ("flying", "rewind", "won"):
            self._trail(g.track, g.tick, 0)
            self._ship(g.pilot, 0, g.tick)
            if g.rewind:
                c.arc(g.pilot.x, g.pilot.y, 37, 0, g.rewind / REWIND, TEAL, 3)
        if g.beam:
            self._beam(g.beam)
        self._effects(g.tick + int(ending * HZ))
        if g.outcome == "won" and ending:
            c.glow(*CORE, 250, (246, 129, 57))
            c.arc(*CORE, 40 + ending * 330, 0, 1, tint(GOLD, max(0, 1 - ending)), 2)
        if g.outcome == "timeout" and rewind:
            y = 160 + min(1, ending * 3.2) * 575
            c.glow(*CORE, 180, (229, 77, 6))
            c.line(CORE, (640, y), ORANGE, 28)
            c.line(CORE, (640, y), WHITE, 9)
            c.line((0, y), (1280, y), GOLD, 5)
        for bullet in g.bullets:
            x, y = bullet.x, bullet.y
            c.glow(x, y, 24, (178, 42, 5))
            for w, h, col in ((8, 11, DARK), (6, 9, ORANGE), (3, 6, (255, 221, 126))):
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
        strength = max(0, 1 - (g.tick + ending * HZ - self.impact) / 24) * self.prefs.shake
        if strength and not self.prefs.reduced:
            c.screen.scroll(round(strength * sin(g.tick * 2)), round(strength * cos(g.tick * 2)))
