"""Split Gate. All positions are in 1280x720 field coordinates, velocities in px/s."""

from collections.abc import Sequence
from copy import copy
from dataclasses import dataclass, field
from math import atan2, cos, hypot, sin, sqrt
from random import Random
from typing import NamedTuple

HZ = 120
LIMIT = 60 * HZ
OPEN = 16 * HZ
SYNC = HZ // 2
REWIND = 72
TURRET_HP = 95
CORE_HP = 210
RELAYS = ((223, 198), (1057, 198))
CORE = (640, 159)
TURRET = (640, 249)
SPEED = 400
FOCUS_SPEED = 165
COCKPIT = 4
CADENCE = 10
RELAY_HOLD = CADENCE + 4
BEAM_START = 20 * HZ + 60
BEAM_WINDUP = 2 * HZ
BEAM_SWEEP = 180
SEED = 141
Point = tuple[float, float]


class Input(NamedTuple):
    dx: int = 0
    dy: int = 0
    fire: bool = False
    focus: bool = False
    rewind: bool = False


class Pose(NamedTuple):
    x: float = 640
    y: float = 570
    bank: float = 0
    focus: bool = False


class Launch(NamedTuple):
    x: float
    y: float
    vx: float
    vy: float


@dataclass(slots=True)
class Track:
    """An independent flight. Only poses and volleys affect another run."""

    poses: list[Pose] = field(default_factory=list)
    volleys: dict[int, tuple[Launch, ...]] = field(default_factory=dict)
    hits: list[tuple[int, str]] = field(default_factory=list)
    # Advice only. Never extend the recorded flight or serialize projected hits.
    _windows: list[tuple[int, int, str]] | None = field(
        default=None, init=False, repr=False, compare=False
    )

    @property
    def duration(self) -> int:
        return len(self.poses)


def _relay_windows(hits: list[tuple[int, str]]) -> list[tuple[int, int, str]]:
    """Continuous lit intervals, with an exclusive end, independent for each wing."""
    windows = []
    for side in ("left", "right"):
        start = end = 0
        for tick, kind in hits:
            if kind != side or tick < OPEN:
                continue
            if tick > end:
                if end - start >= SYNC:
                    windows.append((start, end, side))
                start = tick
            end = min(tick + RELAY_HOLD, LIMIT + 1)
        if end - start >= SYNC:
            windows.append((start, end, side))
    return sorted(windows)


def sustained_relay(track: Track, start: int = 0) -> tuple[int, str] | None:
    """First opportunity to sync with this track at or after start."""
    windows = track._windows if track._windows is not None else _relay_windows(track.hits)
    for onset, end, side in windows:
        if max(start, onset) + SYNC <= end:
            return max(start, onset), side
    return None


@dataclass(slots=True)
class Stats:
    kills: int = 0
    turret: int = 0
    core: int = 0
    left: int = 0
    right: int = 0


class Event(NamedTuple):
    kind: str
    x: float
    y: float
    owner: int = -1


@dataclass(slots=True)
class Shot:
    x: float
    y: float
    vx: float
    vy: float
    owner: int

    def advance(self) -> None:
        self.x += self.vx / HZ
        self.y += self.vy / HZ

    def inside(self, x: float, y: float, radius: int) -> bool:
        return (self.x - x) ** 2 + (self.y - y) ** 2 <= radius**2


@dataclass(slots=True)
class Fighter:
    x: float
    y: float
    vx: float
    vy: float
    hp: int = 3
    age: int = 0
    lock: Point | None = None
    charge: float = 0


class Beam(NamedTuple):
    target: Point
    end: Point
    charge: float
    active: bool
    radius: float = 10

    def touches(self, pilot: Pose) -> bool:
        dx, dy = self.target[0] - TURRET[0], self.target[1] - TURRET[1]
        px, py = pilot.x - TURRET[0], pilot.y - TURRET[1]
        distance = abs(dx * py - dy * px) / hypot(dx, dy)
        return self.active and distance <= self.radius + COCKPIT


# Formations travel on a timetable. Each entry is a second and a set of lanes.
LANES = (223, 360, 497, 640, 783, 920, 1057)
WAVES = {
    1: (0, 1, 2, 3),
    4: (6, 5, 4, 3),
    8: (1, 2, 3, 4, 5),
    12: (0, 6, 1, 5, 2, 4, 3),
    18: (0, 6, 1, 5),
    24: (3, 2, 4, 1, 5, 0, 6),
    28: (6, 5, 4, 3, 2),
    31: (0, 1, 2, 3, 4),
    35: (3, 4, 2, 5, 1, 6, 0),
    38: (0, 1, 2, 3),
    41: (6, 5, 4, 3),
    44: (0, 1, 2, 3, 4, 5, 6),
    47: (6, 5, 4, 3, 2, 1, 0),
    50: (0, 6, 1, 5, 2, 4, 3),
    53: (2, 3, 4, 1, 5),
    56: (6, 5, 4, 3, 2, 1, 0),
}


class Game:
    """step advances exactly one tick. Inputs, poses and events belong to that tick."""

    def __init__(self, echoes: Sequence[Track] = (), seed: int = SEED):
        if len(echoes) > 3:
            raise ValueError("only three echo slots available")
        self.echoes = tuple(echoes)
        self.seed = seed
        self.tick = 0
        self.outcome = "flying"
        self.pilot = Pose()
        self.track = Track()
        self.inputs: list[Input] = []
        self.rewind = 0
        self.turret_hp = TURRET_HP
        self.core_hp = CORE_HP
        self.sync = 0
        self.opened: int | None = None
        self.lit = [False, False]
        self.stats = [Stats() for _ in range(len(echoes) + 1)]
        self.shots: list[Shot] = []
        self.bullets: list[Shot] = []
        self.fighters: list[Fighter] = []
        self.events: list[Event] = []
        self.beam: Beam | None = None
        self._next_fire = 1
        self._last_hit = [-HZ, -HZ]
        self._angle = 0.0
        rng = Random(seed)
        self._arrivals = {}
        for second, lanes in WAVES.items():
            drift = rng.choice((-160, 160))
            for rank, lane in enumerate(lanes):
                self._arrivals[second * HZ + rank * 11] = (LANES[lane], drift)

    def step(self, controls: Input) -> None:
        self.events = []
        if self.outcome != "flying":
            return
        self.tick += 1
        self.inputs.append(controls)
        self._fly(controls)
        if self.tick == OPEN:
            self.events.append(Event("relays", *CORE))
        self._formation()
        self._tracers()
        self._shields()
        self._sweep()
        self._hazards()

        # A kill counts only if the pilot survived the entire tick.
        if self.outcome != "flying":
            self.events.append(Event("death", self.pilot.x, self.pilot.y, 0))
        elif self.core_hp == 0:
            self.outcome = "won"
            self.events.append(Event("won", *CORE))
        elif self.tick == LIMIT:
            self.outcome = "timeout"
            self.events.append(Event("death", self.pilot.x, self.pilot.y, 0))
        elif self.rewind == REWIND:
            self.outcome = "rewind"
        if self.outcome != "flying":
            self.track._windows = _relay_windows(self.track.hits + self._pending_hits())

    def _pending_hits(self) -> list[tuple[int, str]]:
        """Resolve the pilot's airborne shots once, without advancing the actual flight."""
        if self.opened or self.tick < OPEN - HZ or self.tick == LIMIT:
            return []
        field = Game(seed=self.seed)
        field.tick = self.tick
        field.turret_hp = self.turret_hp
        field.fighters = [copy(f) for f in self.fighters]
        field.shots = [copy(s) for s in self.shots if s.owner == 0]
        while field.shots and field.tick < LIMIT:
            field.tick += 1
            field._formation()
            field._tracers()
        return field.track.hits

    def _fly(self, c: Input) -> None:
        self.rewind = self.rewind + 1 if c.rewind else 0
        distance = (FOCUS_SPEED if c.focus else SPEED) / HZ
        if c.dx and c.dy:
            distance /= sqrt(2)
        x = min(1248, max(32, self.pilot.x + distance * c.dx))
        y = min(640, max(305, self.pilot.y + distance * c.dy))
        bank = self.pilot.bank + max(-0.1, min(0.1, c.dx - self.pilot.bank))
        self.pilot = Pose(x, y, bank, c.focus)
        self.track.poses.append(self.pilot)
        if c.fire and self.tick >= self._next_fire:
            self._next_fire = self.tick + CADENCE
            self.track.volleys[self.tick] = (
                Launch(x - 13, y - 10, -118 if not c.focus else 20, -950),
                Launch(x, y - 24, 0, -980),
                Launch(x + 13, y - 10, 118 if not c.focus else -20, -950),
            )
            self._emit(0, self.track)
        for slot, echo in enumerate(self.echoes, 1):
            if self.tick <= echo.duration:
                self._emit(slot, echo)
                if self.tick == echo.duration:
                    last = echo.poses[-1]
                    self.events.append(Event("fade", last.x, last.y, slot))

    def _emit(self, owner: int, track: Track) -> None:
        if volley := track.volleys.get(self.tick):
            self.shots.extend(Shot(*launch, owner) for launch in volley)
            pose = track.poses[self.tick - 1]
            self.events.append(Event("fire", pose.x, pose.y, owner))

    def _formation(self) -> None:
        if arrival := self._arrivals.get(self.tick):
            lane, drift = arrival
            self.fighters.append(Fighter(lane - drift, 200, drift, 127))
        for f in self.fighters:
            f.age += 1
            f.x += f.vx / HZ
            f.y += f.vy / HZ
            if f.age == HZ:
                f.vx = 0
                f.vy = 28
                if abs(self.pilot.x - f.x) <= 105:
                    f.lock = self.pilot.x, self.pilot.y
                    self.events.append(Event("lock", f.x, f.y))
            if f.lock:
                f.charge = (f.age - HZ) / 96
            if f.age == HZ + 96:
                self._hostile_fire(f)
                f.lock = None
                f.charge = 0
                f.vx = 335 if f.x > 640 else -335
                f.vy = 80
        self.fighters = [f for f in self.fighters if -30 <= f.x <= 1310]

    def _hostile_fire(self, f: Fighter) -> None:
        speed = 238 + self.tick // 100
        if f.lock:
            dx, dy = f.lock[0] - f.x, f.lock[1] - f.y
            scale = speed / max(1, hypot(dx, dy))
            self.bullets.append(Shot(f.x, f.y, dx * scale, dy * scale, -1))
        else:
            for vx in (-37, 37):
                self.bullets.append(Shot(f.x, f.y, vx, speed, -1))
        self.events.append(Event("bullet", f.x, f.y))

    def _tracers(self) -> None:
        airborne = []
        for shot in self.shots:
            shot.advance()
            if shot.y < 85 or not 0 <= shot.x <= 1280:
                continue
            if target := self._impact(shot):
                self.events.append(Event(target, shot.x, shot.y, shot.owner))
                if shot.owner == 0 and target != "hit":
                    self.track.hits.append((self.tick, target))
            else:
                airborne.append(shot)
        self.shots = airborne

    def _impact(self, shot: Shot) -> str:
        stats = self.stats[shot.owner]
        for f in self.fighters:
            if shot.inside(f.x, f.y, 18):
                f.hp -= 1
                if f.hp:
                    return "hit"
                self.fighters.remove(f)
                stats.kills += 1
                return "kill"
        if self.turret_hp and shot.inside(*TURRET, 32):
            self.turret_hp -= 1
            stats.turret += 1
            if not self.turret_hp:
                self.events.append(Event("destroy", *TURRET, shot.owner))
            return "turret"
        if self.opened is None and self.tick >= OPEN:
            for side, point in enumerate(RELAYS):
                if shot.inside(*point, 36):
                    self._last_hit[side] = self.tick
                    if side == 0:
                        stats.left += 1
                        return "left"
                    stats.right += 1
                    return "right"
        if shot.inside(*CORE, 47):
            if self.opened is None or not self.core_hp:
                return "hit"
            self.core_hp -= 1
            stats.core += 1
            return "core"
        # Stop stray tracers at the unfolded carrier's armor, behind the weak points.
        distance = abs(shot.x - CORE[0])
        if self.tick >= 2 * HZ and distance < 482 and shot.y < 133 + distance * 0.08:
            return "hit"
        return ""

    def _shields(self) -> None:
        if self.opened is not None:
            return
        # Bridge the space between tracers. Resolve both sides only after all hits.
        self.lit = [self.tick - last < RELAY_HOLD for last in self._last_hit]
        self.sync = self.sync + 1 if all(self.lit) else 0
        if self.sync == SYNC:
            self.opened = self.tick
            self.events.append(Event("unlock", *CORE))

    def _sweep(self) -> None:
        self.beam = None
        if not self.turret_hp or self.tick < BEAM_START:
            return
        age = (self.tick - BEAM_START) % (10 * HZ)
        if age >= BEAM_WINDUP + BEAM_SWEEP:
            return
        if age == 0:
            self._angle = atan2(self.pilot.x - TURRET[0], self.pilot.y - TURRET[1])
            self.events.append(Event("warning", *TURRET))
        if age == BEAM_WINDUP:
            self.events.append(Event("sweep", *TURRET))
        end = max(-1.53, min(1.53, self._angle + (0.6 if self._angle >= 0 else -0.6)))
        amount = max(0, age - BEAM_WINDUP) / (BEAM_SWEEP - 1)
        angle = self._angle + (end - self._angle) * amount

        def endpoint(radians: float) -> Point:
            return TURRET[0] + 1000 * sin(radians), TURRET[1] + 1000 * cos(radians)

        self.beam = Beam(
            endpoint(angle),
            endpoint(end),
            min(1, age / BEAM_WINDUP),
            age >= BEAM_WINDUP,
        )

    def _hazards(self) -> None:
        x, y = self.pilot.x, self.pilot.y
        for shot in self.bullets:
            shot.advance()
            if shot.inside(x, y, COCKPIT + 5):
                self.outcome = "hit"
        self.bullets = [s for s in self.bullets if -10 <= s.x <= 1290 and 0 <= s.y <= 730]
        for f in self.fighters:
            if hypot(f.x - x, f.y - y) <= 18 + COCKPIT:
                self.outcome = "hit"
        if self.beam and self.beam.touches(self.pilot):
            self.outcome = "beam"
