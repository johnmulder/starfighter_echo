"""Elite rematches. New formations share the carrier, escort and relay simulation."""

from dataclasses import dataclass
from math import ceil, hypot
from typing import NamedTuple

from .sim import COCKPIT, HZ, SEED, Event, Game, Point, Shot, Track

UNIT_R = 22
COVER_W, COVER_H = 152, 14
MINE_R = 17
BLAST_TIME = HZ // 5
TRAVEL = HZ  # Both interceptors' shots reach the locked position together.


class Deployment(NamedTuple):
    at: int  # ticks since launch, link or breach
    kind: str
    x: int = 640


class Squad(NamedTuple):
    name: str
    counter: str
    approach: tuple[Deployment, ...]
    linked: tuple[Deployment, ...]
    breach: tuple[Deployment, ...]


SQUADS = (
    Squad(
        "Bulwark",
        "Hit the offset generator to drop the shield over the center.",
        (Deployment(2 * HZ, "carrier"), Deployment(8 * HZ, "interceptor")),
        (Deployment(HZ, "layer"),),
        (Deployment(HZ // 4, "carrier"),),
    ),
    Squad(
        "Minefield",
        "Clear the mine on your route or cross late in the long flash.",
        (
            Deployment(HZ, "interceptor"),
            Deployment(5 * HZ, "carrier"),
            Deployment(10 * HZ, "layer", 880),
        ),
        (Deployment(HZ, "layer"),),
        (Deployment(HZ // 2, "carrier"), Deployment(HZ, "layer", 752)),
    ),
    Squad(
        "Pincer",
        "Stay clear of the marked echo. Dodge if the lock shifts to you.",
        (
            Deployment(HZ, "layer"),
            Deployment(4 * HZ, "carrier"),
            Deployment(9 * HZ, "interceptor"),
            Deployment(12 * HZ, "layer", 1057),
        ),
        (Deployment(HZ, "interceptor"),),
        (Deployment(HZ // 2, "layer"),),
    ),
    Squad(
        "Pursuit",
        "Watch where the pair leads your echo. Leave the mark after lock.",
        (
            Deployment(HZ // 4, "interceptor"),
            Deployment(5 * HZ, "layer", 1057),
            Deployment(9 * HZ, "carrier"),
            Deployment(12 * HZ, "layer", 1057),
        ),
        (Deployment(HZ // 2, "carrier"),),
        (Deployment(HZ // 4, "interceptor"), Deployment(HZ, "layer")),
    ),
    Squad(
        "Crossfire",
        "Dodge the first pincer, then break the shield before the next.",
        (
            Deployment(HZ, "carrier"),
            Deployment(4 * HZ, "layer"),
            Deployment(7 * HZ, "interceptor"),
            Deployment(11 * HZ, "layer", 1057),
        ),
        (Deployment(HZ, "interceptor"),),
        (Deployment(HZ // 4, "carrier"), Deployment(HZ // 2, "interceptor")),
    ),
)


@dataclass(slots=True)
class Unit:
    kind: str
    start: Point
    end: Point
    spawn: int
    arrive: int
    fire: int
    max_hp: int
    hp: int
    x: float
    y: float
    aim: Point | None = None
    owner: int = -1
    cover: Point | None = None


@dataclass(slots=True)
class Mine:
    x: float
    y: float
    start: int
    end: int
    hp: int = 3
    radius: int = 86
    active: bool = False


class Elite(Game):
    def __init__(
        self,
        echoes: tuple[Track, ...] = (),
        seed: int = SEED,
        *,
        mission: int = 0,
        difficulty: int = 1,
    ):
        super().__init__(echoes, seed, mission=mission, difficulty=difficulty)
        self.squad = SQUADS[mission]
        self.units: list[Unit] = []
        self.mines: list[Mine] = []
        self._locks = 0

    @property
    def phase(self) -> str:
        return "Breach" if self.breached else "Linked" if self.opened else "Approach"

    @property
    def threat(self) -> str:
        def countdown(end: int) -> str:
            return f"{ceil((end - self.tick) * 10 / HZ) / 10:.1f} s"

        if any(m.active for m in self.mines):
            return "BLAST  /  STAY CLEAR"
        for u in self.units:
            if u.aim:
                target = f"E{u.owner}" if u.owner else "PILOT"
                return f"{target} LOCK  /  {countdown(u.fire)}"
        for mine in self.mines:
            return f"SHOOT MINE  /  {countdown(mine.end)}"
        for u in self.units:
            if u.cover:
                side = "RIGHT" if u.x > u.cover[0] else "LEFT"
                return f"GENERATOR  /  {side}"
            if u.kind == "layer":
                return "SHOOT THE MINE LAYER"
        return ""

    @property
    def advice(self) -> str:
        if self.fatal_source == "mine":
            return "Shoot the mine layer early or leave the ring before the blast."
        if self.fatal_source == "flanker":
            return "Dodge vertically after lock to keep firing down the center."
        if self.outcome in ("timeout", "beam") and any(u.cover for u in self.units):
            return "Take out the generator beside the shield to open your lane."
        return ""

    def _deploy(self, order: Deployment) -> None:
        pair = order.kind == "interceptor"
        for side in (-1, 1) if pair else (1,):
            if pair:
                start: Point = (640 + side * 602, 155)
                end: Point = (640 + side * 295, 262)
                wait = (150, 120, 105)[self.difficulty]
                hp = 6 + self.difficulty
            elif order.kind == "layer":
                start, end = (order.x - 180, 160), (order.x, 510)
                wait = HZ
                hp = 9 + 2 * self.difficulty
            else:
                start, end = (order.x + 325, 160), (order.x + 112, 276)
                wait = 3 * HZ
                hp = 9 + 3 * self.difficulty
            arrive = self.tick + HZ
            self.units.append(
                Unit(order.kind, start, end, self.tick, arrive, arrive + wait, hp, hp, *start)
            )
        self.events.append(Event("interceptors" if pair else order.kind, order.x, 160))

    def _lock(self, fire: int) -> tuple[Point, int]:
        """Aim ahead of a recording or lock onto the pilot's current position."""
        active = [(i, t) for i, t in enumerate(self.echoes, 1) if t.duration >= self.tick]
        if active:
            owner, track = active[self._locks % len(active)]
            # Game advances a round once on the firing tick itself.
            impact = fire + TRAVEL - 1
            pose = track.poses[min(track.duration, impact) - 1]
        else:
            owner, pose = 0, self.pilot
        self._locks += 1
        aim = pose.x, pose.y
        self.events.append(Event("lead", *aim, owner))
        return aim, owner

    def _formation(self) -> None:
        super()._formation()
        if self.breached:
            start, orders = self.breached, self.squad.breach
        elif self.opened:
            start, orders = self.opened, self.squad.linked
        else:
            start, orders = 0, self.squad.approach
        for order in orders:
            if order.at == self.tick - start:
                self._deploy(order)
        lock = None
        for unit in self.units:
            if self.tick > unit.arrive:
                continue
            fraction = (self.tick - unit.spawn) / HZ
            unit.x = unit.start[0] + fraction * (unit.end[0] - unit.start[0])
            unit.y = unit.start[1] + fraction * (unit.end[1] - unit.start[1])
            if self.tick == unit.arrive:
                if unit.kind == "carrier":
                    unit.cover = unit.x - 112, 285
                    self.events.append(Event("cover", *unit.cover))
                elif unit.kind == "interceptor":
                    if not lock:
                        lock = self._lock(unit.fire)
                    unit.aim, unit.owner = lock

    def _impact(self, shot: Shot) -> str:
        for mine in self.mines:
            if not mine.active and shot.inside(mine.x, mine.y, MINE_R):
                mine.hp -= 1
                if mine.hp == 0:
                    self.mines.remove(mine)
                    self.events.append(Event("defuse", mine.x, mine.y, shot.owner))
                    return "kill"
                return "hit"
        for unit in self.units:
            if unit.cover:
                x, y = unit.cover
                # Catch shots launched from the pilot's upper movement limit too.
                if (
                    abs(shot.x - x) <= COVER_W / 2
                    and shot.y <= y + COVER_H / 2
                    and shot.y - shot.vy / HZ >= y - COVER_H / 2
                ):
                    return "hit"
            if shot.inside(unit.x, unit.y, UNIT_R):
                unit.hp -= 1
                if not unit.hp:
                    self.units.remove(unit)
                    self.stats[shot.owner].kills += 1
                    if unit.kind == "carrier":
                        self.events.append(Event("generator", unit.x, unit.y, shot.owner))
                    return "kill"
                return "hit"
        return super()._impact(shot)

    def _tracers(self) -> None:
        # Pilots get the full countdown. The last shot may cancel a drop or volley.
        super()._tracers()
        fired = False
        for unit in self.units:
            if self.tick != unit.fire or not self.core_hp:
                continue
            if unit.kind == "layer":
                delay = (3 * HZ, 5 * HZ // 2, 2 * HZ)[self.difficulty]
                self.mines.append(Mine(unit.x, unit.y, self.tick, self.tick + delay))
                self.events.append(Event("mine", unit.x, unit.y))
            elif unit.aim:
                x, y = unit.aim
                scale = HZ / TRAVEL
                self.bullets.append(
                    Shot(
                        unit.x, unit.y, (x - unit.x) * scale, (y - unit.y) * scale, -1, flanker=True
                    )
                )
                if not fired:
                    self.events.append(Event("crossfire", x, y, unit.owner))
                    fired = True
        self.units = [u for u in self.units if u.fire > self.tick]

    def _hazards(self) -> None:
        super()._hazards()
        if self.outcome == "flying" and any(
            hypot(self.pilot.x - u.x, self.pilot.y - u.y) <= UNIT_R + COCKPIT for u in self.units
        ):
            self._damage("hit", "collision")
        self.mines = [m for m in self.mines if self.tick < m.end + BLAST_TIME]
        for mine in self.mines:
            if self.tick == mine.end:
                mine.active = True
                self.events.append(Event("blast", mine.x, mine.y))
            if (
                mine.active
                and self.outcome == "flying"
                and hypot(self.pilot.x - mine.x, self.pilot.y - mine.y) <= mine.radius + COCKPIT
            ):
                self._damage("hit", "mine")
