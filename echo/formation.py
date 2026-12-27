"""Plot independent recorded paths and firing times without running a new battle."""

from typing import TYPE_CHECKING

import pygame as pg

from . import escort_art, fleet, hangar
from .campaign import ROUTES
from .convoy import CONVOY, LANES, LIFETIME, SIDES, WAVES, route
from .graphics import DARK, DIM, ECHO, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas, Color, px, tint
from .scene import ghost
from .sim import CADENCE, CORE, HZ, LIMIT, OPEN, RELAYS, Point, Track
from .skies import sky

if TYPE_CHECKING:
    from .ui import Interface


def _map(x: float, y: float) -> Point:
    return 48 + 0.625 * x, 112 + 0.625 * y


def _chart(mission: int, survival: bool) -> pg.Surface:
    """Static field, aligned with the 800 by 450 tactical plot."""
    c = Canvas()
    if mission == CONVOY:
        c.screen.blit(escort_art.backdrop(), (0, 0))
    else:
        sky(c, mission, 0)
    if not survival and mission != CONVOY:
        fleet.hull(c, mission, 0, CORE[1])
    c.shade(158, (4, 20, 38))
    for x in range(80, 1280, 80):
        for y in range(80, 720, 80):
            c.line((x - 3, y), (x + 3, y), LINE)
            c.line((x, y - 3), (x, y + 3), LINE)
    if mission == CONVOY:
        for x in LANES:
            for y in range(90, 700, 25):
                c.line((x, y), (x, y + 12), (76, 113, 135), 2)
        for tick in range(0, LIMIT, HZ):
            c.line(route(tick), route(tick + HZ // 2), escort_art.MINT, 2)
    elif not survival:
        for (x, y), name in zip((*RELAYS, CORE), ("LEFT", "RIGHT", "CORE"), strict=True):
            for at in range(y + 46, 700, 25):
                c.line((x, at), (x, at + 12), (76, 113, 135), 2)
            c.box(x - 62, 12, 124, 36, DARK)
            c.mono(name, x, 30, DIM, 22, "center", 2)
            c.disc(x, y, 32, DARK)
            c.disc(x, y, 32, DIM, 2)
            c.diamond(x, y, 11, DIM, 3)
    return pg.transform.smoothscale(c.screen, px(800, 450))


def _escort(c: Canvas, tick: int, difficulty: int) -> None:
    """Plot the scheduled raids over Kestrel's route."""
    lifetime = LIFETIME[difficulty]
    for i, lane in enumerate(LANES):
        x, y = _map(lane, 50)
        arrival = next((at for at, lanes in WAVES if i in lanes and tick < at + lifetime), None)
        color, label = DIM, "CLEAR"
        if arrival is not None:
            if tick < arrival:
                label = "IN  " + escort_art.countdown(arrival - tick)
            else:
                color = GOLD
                label = "RAID  " + escort_art.countdown(arrival + lifetime - tick)
        c.box(x - 69, y - 26, 138, 52, DARK)
        c.mono(SIDES[i].upper(), x, y - 10, color, 14, "center", 2)
        c.mono(label, x, y + 10, WHITE, 15, "center")
    x, y = _map(*route(tick))
    c.disc(x, y, 13, DARK)
    c.disc(x, y, 12, escort_art.MINT, 2)
    c.poly([(x - 4, y - 6), (x + 7, y), (x - 4, y + 6)], escort_art.MINT)


def _tracers(c: Canvas, track: Track, tick: int, color: Color) -> None:
    # The live simulator moves shots on the launch tick. Ignore collisions
    # here as a different pilot could clear any intervening escort.
    for fired in range(max(1, tick - HZ), tick + 1):
        age = (tick + 1 - fired) / HZ
        for shot in track.volleys.get(fired, ()):
            x, y = shot.x + age * shot.vx, shot.y + age * shot.vy
            if 0 <= x <= 1280 and y >= 85:
                c.line(_map(x, y), _map(x - shot.vx * 0.023, y + 22), color, 2)


class Formation:
    def __init__(
        self,
        echoes: tuple[Track, ...],
        mission: int,
        *,
        pilot: Track | None = None,
        choice: str = "",
        difficulty: int = 1,
        survival: bool = False,
        relay_hits: dict[int, list[tuple[int, str]]] | None = None,
    ):
        self.mission = mission
        self.choice = choice
        self.survival = survival
        self.difficulty = difficulty
        self.has_relays = not survival and mission != CONVOY
        self.tracks = {i: tr for i, tr in enumerate((pilot, *echoes)) if tr is not None}
        self.slots = (-1, *self.tracks)
        self.duration = LIMIT if mission == CONVOY else 1
        self.windows: dict[int, list[tuple[int, int, str]]] = {}
        self.paths: dict[int, list[tuple[int, int]]] = {}
        self.chart: pg.Surface | None = None
        for slot, tr in self.tracks.items():
            # For a completed battle use accepted impacts from that battle,
            # including those from echoes that faded before a shot arrived.
            # A future launch only has the recorded and projected windows.
            windows = tr.relay_windows
            if not self.has_relays:
                windows = []
            elif relay_hits is not None:
                windows = Track(hits=relay_hits.get(slot, [])).relay_windows
            elif mission == 1:
                side = "left" if slot else "right"
                windows = [w for w in windows if w[2] == side]
            elif mission == 2 and not slot:
                windows = []
            self.windows[slot] = windows
            self.duration = max(self.duration, tr.duration, *(b - 1 for _, b, _ in windows))
            self.paths[slot] = [px(*_map(p.x, p.y)) for p in tr.poses]
        self.duration = min(self.duration, LIMIT)

    def draw(self, ui: "Interface", tick: int, solo: int) -> None:
        c = ui.c
        tick = max(0, min(tick, self.duration))
        mission = "SURVIVAL" if self.survival else ROUTES[self.mission].name.upper()
        title = self.choice.upper() or "RECORDED FLIGHT"
        ui.a.scene.background(0, mission=self.mission)
        c.shade(210)
        c.stripes(49, 33, ORANGE, h=12)
        c.mono(f"{mission}   /   {title}", 81, 33, TEAL, 14, tracking=2)
        c.text("SQUADRON PATHS", 46, 76, 39, WHITE, "display")
        name = "All ships" if solo < 0 else "Pilot" if not solo else f"Echo {solo}"
        c.mono(name.upper(), 1232, 33, ECHO[max(0, solo)], 15, "right", 2)
        clock = (
            f"{tick / HZ:06.3f}  /  {self.duration / HZ:06.3f} s"
            if self.tracks or self.mission == CONVOY
            else "NO ECHOES"
        )
        c.mono(clock, 1232, 76, WHITE, 24, "right")
        if self.chart is None:
            self.chart = _chart(self.mission, self.survival)
        c.img(self.chart, 448, 337)
        c.box(48, 112, 800, 450, LINE, 1)
        visible = [slot for slot, tr in self.tracks.items() if tr.duration and solo in (-1, slot)]
        for i, slot in enumerate(visible):
            # Nest the strokes so repeated routes retain all their slot colors.
            points = self.paths[slot]
            color = ECHO[slot]
            width = (len(visible) - i) * 3
            if len(points) > 1:
                pg.draw.lines(c.screen, tint(color, 0.42), False, points, width)
                if tick > 1:
                    pg.draw.lines(c.screen, color, False, points[:tick], width)
            end = self.tracks[slot].poses[-1]
            x, y = _map(end.x, end.y)
            c.diamond(x, y, 11, DARK)
            c.diamond(x, y, 9, color, 2)
            _tracers(c, self.tracks[slot], tick, color)
            for a, b, side in self.windows[slot]:
                if a <= tick < b:
                    x, y = _map(*RELAYS[int(side == "right")])
                    c.glow(x, y, 42, (124, 65, 12))
                    c.disc(x, y, 20, GOLD, 2)
                    c.diamond(x, y, 7, GOLD)
        markers: list[Point] = []
        if self.mission == CONVOY:
            _escort(c, tick, self.difficulty)
        for slot in reversed(visible):
            self._marker(ui, slot, tick, markers)
        if not self.tracks and self.mission != CONVOY:
            c.text("No recorded paths", 448, 364, 26, WHITE, "display", "center")
            c.text("This selection keeps no echoes.", 448, 403, 20, DIM, align="center")
        c.mono("SHIP", 881, 122, TEAL, 14)
        c.mono("PATH END", 1232, 122, TEAL, 14, "right")
        for slot in range(4):
            self._row(c, slot, tick, solo)
        c.diamond(57, 599, 8, DIM, 2)
        c.text("Path end", 77, 599, 17, DIM)
        c.box(186, 595, 22, 8, TEAL)
        c.text("Fire", 218, 599, 17, DIM)
        if self.mission == CONVOY:
            c.disc(292, 599, 8, escort_art.MINT, 2)
            c.text("Kestrel", 313, 599, 17, DIM)
        elif self.has_relays:
            c.box(281, 595, 22, 8, GOLD)
            c.text("Relay hold of 0.5 s or more", 313, 599, 17, DIM)
        c.text(
            "Raid windows show time to impact if no one intercepts."
            if self.mission == CONVOY
            else "Shot paths ignore collisions. Hits can change on the next flight.",
            1232,
            599,
            18,
            DIM,
            align="right",
        )

    def _marker(self, ui: "Interface", slot: int, tick: int, markers: list[Point]) -> None:
        c = ui.c
        tr = self.tracks[slot]
        p = tr.poses[max(0, min(tick, tr.duration) - 1)]
        x, y = _map(p.x, p.y)
        color = ECHO[slot]
        ended = tick >= tr.duration
        if not ended:
            bank = round(3 * p.bank) + 3
            ship = ghost(bank, slot) if slot else hangar.hull(ui.a.scene.livery, bank)
            c.img(pg.transform.smoothscale_by(ship, 0.62), x, y)
        # Start in each slot's own quadrant. If paths are converging, use
        # a neighboring quadrant before moving the label farther away.
        for j in range(8):
            quadrant = (slot + j) % 4
            dx = 24 if quadrant % 2 else -24
            dy = -33 if quadrant < 2 else 33
            a = max(67.0, min(x + dx, 829.0))
            b = y + dy if j < 4 else y - 60 - (j - 4) // 2 * 24
            if all(abs(a - u) >= 33 or abs(b - v) >= 24 for u, v in markers):
                break
        markers.append((a, b))
        c.line((x, y), (a, b), color)
        c.box(a - 15, b - 11, 30, 22, DARK if ended else color)
        c.box(a - 15, b - 11, 30, 22, color, 1)
        c.mono(f"E{slot}" if slot else "P", a, b, color if ended else DARK, 14, "center", 0)

    def _row(self, c: Canvas, slot: int, tick: int, solo: int) -> None:
        y = 165 + slot * 106
        tr = self.tracks.get(slot)
        c.line((881, y - 24), (1232, y - 24), LINE)
        color = ECHO[slot] if tr and solo in (-1, slot) else DIM
        name = "PILOT" if not slot else f"ECHO {slot}"
        c.text(name, 881, y, 20, color, "display")
        if not tr:
            live = not slot and self.choice not in ("End sortie", "End practice")
            c.mono("LIVE" if live else "EMPTY", 1232, y, DIM, 14, "right")
            if live:
                c.text("You choose your route on launch.", 881, y + 42, 18, WHITE)
            return
        c.mono(f"{tr.duration / HZ:.2f} s", 1232, y, color, 16, "right")
        firing = any(t in tr.volleys for t in range(tick - CADENCE + 1, tick + 1))
        state = "FIRING" if firing else "COAST"
        if tick >= tr.duration:
            state = "FADED" if slot else "ENDED"
        c.mono(state, 1000, y, DIM, 13)
        scale = 350 / self.duration
        c.box(882, y + 26, 350, 10, (14, 28, 43))
        c.box(882, y + 26, scale * tr.duration, 10, LINE)
        for t in tr.volleys:
            width = max(1.0, min(CADENCE, tr.duration + 1 - t) * scale)
            c.box(882 + (t - 1) * scale, y + 26, width, 10, color)
        windows = self.windows[slot]
        for a, b, _ in windows:
            c.box(882 + a * scale, y + 38, max(1, (b - 1 - a) * scale), 5, GOLD)
        if self.has_relays and OPEN <= self.duration:
            c.box(882 + OPEN * scale, y + 22, 1, 19, GOLD)
        c.box(879 + tick * scale, y + 20, 6, 23, DARK)
        c.box(881 + tick * scale, y + 20, 2, 23, WHITE)
        c.diamond(882 + tick * scale, y + 20, 4, WHITE)
        if windows:
            a, b, side = next((w for w in windows if w[1] > tick), windows[-1])
            detail = f"{side.capitalize()} relay    {a / HZ:.2f}–{b / HZ:.2f} s"
            c.text(detail, 881, y + 60, 18, GOLD if a <= tick < b else DIM)
            if slot and b - 1 > tr.duration:
                c.mono("AFTER FADE", 1232, y + 60, GOLD, 13, "right")
        else:
            count = len(tr.volleys)
            detail = f"{count} volleys" if count != 1 else "1 volley"
            if self.has_relays:
                detail += "    /    No relay hold"
            c.text(detail, 881, y + 60, 18, DIM)
