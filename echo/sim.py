"""Combat on a 1280×720 field. Velocities are in pixels per second."""

from collections.abc import Sequence
from copy import copy
from dataclasses import dataclass, field
from itertools import combinations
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
MISSION_IDS = ("split-gate-1", "blackout-1", "graveyard-1", "fracture-1", "last-light-1")
SHIELD_GRACE = HZ * 5 // 4
HUNTER_START = HZ * 3
HUNTER_PERIOD = HZ * 5
HUNTER_WINDUP = HZ * 3 // 2
HUNTER_STRIKE = HZ * 2 // 5
CROSS_X = 860
CROSS_START = 14 * HZ
BLACKOUT_PULSES = ((25 * HZ // 2, HZ // 4), (53 * HZ // 4, HZ // 4), (CROSS_START, HZ * 3 // 2))
NODE = (223, 570)
NODE_LOCK = HUNTER_START + HUNTER_PERIOD
COPY_LENGTH = HZ * 3 // 4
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
    """A recorded path and its shots. A fuse in Echo Trials also checks the cause of death."""

    poses: list[Pose] = field(default_factory=list)
    volleys: dict[int, tuple[Launch, ...]] = field(default_factory=dict)
    hits: list[tuple[int, str]] = field(default_factory=list)
    cause: str = ""
    # Advice only. Never extend the recorded flight or serialize projected hits.
    _windows: list[tuple[int, int, str]] | None = field(
        default=None, init=False, repr=False, compare=False
    )

    @property
    def duration(self) -> int:
        return len(self.poses)

    @property
    def relay_windows(self) -> list[tuple[int, int, str]]:
        return self._windows if self._windows is not None else _relay_windows(self.hits)


def _relay_windows(hits: list[tuple[int, str]]) -> list[tuple[int, int, str]]:
    """Return half-open relay intervals of at least SYNC ticks for each wing."""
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
    for onset, end, side in track.relay_windows:
        if max(start, onset) + SYNC <= end:
            return max(start, onset), side
    return None


def paired_relays(tracks: Sequence[Track], start: int = 0) -> int | None:
    """Find the first sync start for two tracks holding opposite wings."""
    window = paired_window(tracks, start)
    return window[0] if window else None


def paired_window(tracks: Sequence[Track], start: int = 0) -> tuple[int, int] | None:
    """First usable overlap, keeping the longest tie. The end is exclusive."""
    return min(
        (
            (max(a, b, start), min(end_a, end_b))
            for first, second in combinations(tracks, 2)
            for a, end_a, wing in first.relay_windows
            for b, end_b, other in second.relay_windows
            if wing != other and max(a, b, start) + SYNC <= min(end_a, end_b)
        ),
        key=lambda w: (w[0], -w[1]),
        default=None,
    )


def mirror_bursts(track: Track) -> dict[int, float]:
    """Map scanned volleys at least half a second apart to mirrored firing positions."""
    ready = 0
    bursts = {}
    for tick in sorted(track.volleys):
        age = tick % (8 * HZ) - 4 * HZ
        if tick >= ready and 0 <= age < COPY_LENGTH:
            bursts[tick] = 1280 - track.poses[tick - 1].x
            ready = tick + HZ // 2
    return bursts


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
    flanker: bool = False
    barrage: bool = False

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
    kind: str = "fighter"
    flanker: bool = False


class Hunter(NamedTuple):
    x: float
    y: float
    owner: int
    charge: float
    active: bool
    radius: int = 88

    def over_node(self) -> bool:
        return hypot(self.x - NODE[0], self.y - NODE[1]) <= self.radius


def hunter_target(echoes: Sequence[Track], tick: int) -> Hunter | None:
    """Select the Hunter's mark at a lock tick, skipping echoes that have faded."""
    cycle, age = divmod(tick - HUNTER_START, HUNTER_PERIOD)
    if cycle < 0 or age:
        return None
    targets = [i for i, track in enumerate(echoes) if tick <= track.duration]
    if not targets:
        return None
    i = targets[cycle % len(targets)]
    p = echoes[i].poses[tick - 1]
    return Hunter(p.x, p.y, i + 1, 0, False)


class Reflection(NamedTuple):
    x: float
    y: float
    bank: float
    owner: int
    charge: float
    active: bool


class Warning(NamedTuple):
    muzzle: Point
    end: Point
    charge: float
    remaining: int

    def x_at(self, y: float) -> float:
        x0, y0 = self.muzzle
        x1, y1 = self.end
        return x0 + (x1 - x0) * (y - y0) / (y1 - y0)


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

# The carrier's escorts defend different lanes on each approach. Reinforcements
# after the first link window give the pilot a reason to finish the core quickly.
_APPROACHES: tuple[dict[int, tuple[int, ...]], ...] = (
    {},
    {1: (5, 4, 3), 4: (0, 1, 2), 7: (6, 3, 0), 11: (0, 6, 2, 4), 14: (3,), 18: (1, 5)},
    {2: (3, 4, 2), 6: (0, 6, 1, 5), 10: (2, 4, 3), 13: (1, 5), 18: (0, 6, 3)},
    {1: (1, 5), 5: (3, 0, 6), 9: (2, 4), 12: (6, 0, 3), 18: (1, 5, 2, 4)},
    {1: (3, 0, 6), 6: (2, 4, 3), 9: (6, 0, 1, 5), 13: (3, 2, 4), 18: (5, 1, 6, 0)},
)
_ESCORTS = ("fighter", "jammer", "salvager", "tracker", "guard")

# Each gun on the left has a mirrored partner on the right. The delay is in
# ticks, followed by the muzzle x and where the round crosses the lower edge.
_BARRAGES = (
    ((0, 360, 360), (0, 497, 497)),  # Carrier lanes
    ((0, 276, 276), (0, 478, 478), (150, 276, 276), (150, 478, 478)),  # Double pulse
    ((0, 360, 98), (0, 360, 360), (0, 360, 575)),  # Vault fans
    ((0, 223, 438), (0, 383, 607)),  # Converging blades
    ((0, 240, 240), (36, 375, 375), (72, 510, 510), (108, 565, 565)),  # Curtain
)

# Escorts launched as mirrored pairs after a link. Each entry gives a fighter's
# initial x and its lane at lock. The hunter loses its second pair with the node.
_REINFORCEMENTS = (
    ((485, 360),),
    ((223, 414), (223, 302)),
    ((360, 497), (360, 225)),
    ((423, 249), (132, 345)),
    ((224, 493), (349, 349), (493, 224)),
)


class Game:
    """Each live step advances inputs, poses and events by one tick."""

    def __init__(
        self,
        echoes: Sequence[Track] = (),
        seed: int = SEED,
        *,
        mission: int = 0,
        difficulty: int = 1,
        legacy: bool = False,
        classic: bool = False,
    ):
        if len(echoes) > 3:
            raise ValueError("only three echo slots available")
        if (
            type(mission) is not int
            or mission not in range(len(MISSION_IDS))
            or type(difficulty) is not int
            or difficulty not in range(3)
        ):
            raise ValueError("unknown mission or difficulty")
        self.mission = mission
        self.difficulty = difficulty
        self.legacy = legacy
        self.classic = classic or legacy
        self.barrage: tuple[Warning, ...] = ()
        self.crossed = False
        self.cross_end = CROSS_START + (2 * HZ, 3 * HZ // 2, HZ)[difficulty]
        self.shields = 2 if difficulty == 0 else 0
        self.invulnerable = 0
        self.hunter: Hunter | None = None
        self.node_down = False
        self.reflections: list[Reflection] = []
        self.mirror_hit = False
        self.fatal_source = ""
        self._bursts = tuple(mirror_bursts(t) for t in echoes) if mission == 4 else ()
        self.copies_armed = any(self._bursts)
        self.silent_copy = (
            mission == 4 and not self.copies_armed and any(sustained_relay(t) for t in echoes)
        )
        self._forecast: tuple[float, ...] = ()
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
        self.breached: int | None = None
        self.sync = 0
        self.peak_sync = 0
        self.opened: int | None = None
        self.lit = [False, False]
        self.center_lit = False
        self._last_center = -HZ
        self.stats = [Stats() for _ in range(len(echoes) + 1)]
        self.shots: list[Shot] = []
        self.bullets: list[Shot] = []
        self.fighters: list[Fighter] = []
        self.events: list[Event] = []
        self.beam: Beam | None = None
        self._next_fire = 1
        self._last_hit = [-HZ, -HZ]
        self._relay_owner = [0, 0]
        self._angle = 0.0
        rng = Random(seed)
        self._arrivals = {}
        waves = WAVES
        if mission:
            waves = _APPROACHES[mission] | {s: lanes for s, lanes in WAVES.items() if s >= 24}
        if difficulty == 2:
            waves = waves | {3: (2, 4), 15: (3,), 21: (1, 5), 33: (0, 6), 51: (2, 4)}
        for second, lanes in sorted(waves.items()):
            drift = rng.choice((-160, 160))
            for rank, lane in enumerate(lanes):
                self._arrivals[second * HZ + rank * 11] = (LANES[lane], drift)

    @property
    def jammed(self) -> bool:
        return self.mission == 1 and self.tick >= 4 * HZ and self.opened is None

    @property
    def copy_age(self) -> int:
        return self.tick % (8 * HZ) - 4 * HZ

    @property
    def mirror_lanes(self) -> tuple[float, ...]:
        """Forecast actual bursts, then keep warning until rounds pass the cockpit."""
        lanes = list(self._forecast)
        for shot in self.bullets:
            if shot.owner < -1 and shot.y <= self.pilot.y + COCKPIT + 5:
                ahead = max(0.0, self.pilot.y - shot.y) / shot.vy if shot.vy else 0.0
                lanes.append(shot.x + shot.vx * ahead)
        return tuple(dict.fromkeys(lanes))

    @property
    def flank_danger(self) -> bool:
        return any(f.flanker and f.lock is not None for f in self.fighters) or any(
            shot.flanker and shot.y <= self.pilot.y + COCKPIT + 5 for shot in self.bullets
        )

    def step(self, controls: Input) -> None:
        self.events = []
        if self.outcome != "flying":
            return
        self.tick += 1
        self.invulnerable = max(0, self.invulnerable - 1)
        self.inputs.append(controls)
        self._fly(controls)
        if self.tick == OPEN:
            self.events.append(Event("relays", *CORE))
        self._formation()
        self._tracers()
        self._shields()
        self._sweep()
        if self.opened is not None and not self.classic:
            self._barrage()
        if self.mission == 3:
            self._hunt()
        elif self.mission == 4:
            self._reflect()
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
            self.track.cause = self.outcome
            self.track._windows = _relay_windows(self.track.hits + self._pending_hits())

    def _pending_hits(self) -> list[tuple[int, str]]:
        """Predict hits from the pilot's remaining shots on a separate field."""
        if self.opened or self.tick < OPEN - HZ or self.tick == LIMIT:
            return []
        field = Game(
            seed=self.seed,
            mission=self.mission,
            difficulty=self.difficulty,
            legacy=self.legacy,
            classic=self.classic,
        )
        field._arrivals = self._arrivals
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
        if (
            self.mission == 1
            and not self.legacy
            and not self.crossed
            and CROSS_START <= self.tick < self.cross_end
            and self.pilot.x < CROSS_X <= x
        ):
            self.crossed = True
            self.events.append(Event("cross", x, y))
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
        if self.opened is not None and not self.classic:
            rank, offset = divmod(self.tick - self.opened - 7 * HZ // 2, HZ // 4)
            pairs = _REINFORCEMENTS[self.mission]
            if not offset and 0 <= rank < len(pairs) and not (rank and self.node_down):
                start, lane = pairs[rank]
                kind = _ESCORTS[self.mission]
                for x, vx in ((start, lane - start), (1280 - start, start - lane)):
                    self.fighters.append(
                        Fighter(x, 200, vx, 127, hp=5 if kind == "salvager" else 3, kind=kind)
                    )
        if (
            self.difficulty == 2
            and not self.legacy
            and self.opened
            and self.tick == self.opened + 3 * HZ // 2
        ):
            for side in (-1, 1):
                self.fighters.append(
                    Fighter(640 + side * 570, 200, -side * 160, 127, kind="tracker", flanker=True)
                )
        if arrival := self._arrivals.get(self.tick):
            lane, drift = arrival
            kind = _ESCORTS[self.mission]
            hp = 5 if kind == "salvager" else 3
            self.fighters.append(Fighter(lane - drift, 200, drift, 127, hp=hp, kind=kind))
        for f in self.fighters:
            f.age += 1
            f.x += f.vx / HZ
            f.y += f.vy / HZ
            if f.age == HZ:
                f.vx = 0
                f.vy = 28
                if f.flanker or abs(self.pilot.x - f.x) <= (265 if f.kind == "tracker" else 105):
                    f.lock = self.pilot.x, self.pilot.y
                    self.events.append(Event("lock", f.x, f.y))
            if f.lock:
                windup = 66 if f.kind == "jammer" else 96
                f.charge = min(1.0, (f.age - HZ) / windup)
            if f.kind == "jammer" and f.age == HZ + 66:
                self._hostile_fire(f)
            if f.age == HZ + 96:
                self._hostile_fire(f)
                f.lock = None
                f.charge = 0
                f.vx = 335 if f.x > 640 else -335
                f.vy = 80
        self.fighters = [f for f in self.fighters if -30 <= f.x <= 1310]

    def _hostile_fire(self, f: Fighter) -> None:
        speed = 238 + self.tick // 100 + (55 if self.difficulty == 2 else 0)
        if f.lock:
            dx, dy = f.lock[0] - f.x, f.lock[1] - f.y
            scale = speed / max(1, hypot(dx, dy))
            self.bullets.append(Shot(f.x, f.y, dx * scale, dy * scale, -1, flanker=f.flanker))
        else:
            spread = (-61, 61) if f.kind == "salvager" else (-37, 37)
            for vx in spread:
                self.bullets.append(Shot(f.x, f.y, vx, speed, -1))
        if f.kind == "guard":
            self.bullets.append(Shot(f.x, f.y, 0, speed, -1))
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

    def _fighter_hit(self, shot: Shot) -> str:
        for f in self.fighters:
            if shot.inside(f.x, f.y, 18):
                f.hp -= 1
                if f.hp:
                    return "hit"
                self.fighters.remove(f)
                self.stats[shot.owner].kills += 1
                return "kill"
        return ""

    def accepts_relay(self, side: int, owner: int) -> bool:
        """Whether this pilot or echo can light this wing on the current tick."""
        if self.mission == 1:
            return owner > 0 if side == 0 else owner == 0 and (self.crossed or self.legacy)
        if self.mission == 2:
            return owner > 0
        return True

    def _impact(self, shot: Shot) -> str:
        if hit := self._fighter_hit(shot):
            return hit
        stats = self.stats[shot.owner]
        if self.turret_hp and shot.inside(*TURRET, 32):
            self.turret_hp -= 1
            stats.turret += 1
            if not self.turret_hp:
                self.events.append(Event("destroy", *TURRET, shot.owner))
            return "turret"
        if self.opened is None and self.tick >= OPEN:
            for side, point in enumerate(RELAYS):
                if shot.inside(*point, 36):
                    # Record both sides even on a scouting pass. A switch can
                    # reject the live ship now and accept its echo next time.
                    if self.accepts_relay(side, shot.owner):
                        self._last_hit[side] = self.tick
                        self._relay_owner[side] = shot.owner
                    if side == 0:
                        stats.left += 1
                        return "left"
                    stats.right += 1
                    return "right"
        if shot.inside(*CORE, 47):
            if self.mission == 2 and self.tick >= OPEN and not self.turret_hp and shot.owner == 0:
                self._last_center = self.tick
            if self.opened is None or not self.core_hp:
                return "hit"
            self.core_hp -= 1
            if self.core_hp == CORE_HP // 2 and not self.classic:
                self.breached = self.tick
                self.events.append(Event("breach", *CORE))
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
        self.center_lit = self.tick - self._last_center < RELAY_HOLD
        linked = all(self.lit)
        if self.mission == 2:
            linked = linked and self.center_lit and self._relay_owner[0] != self._relay_owner[1]
        self.sync = self.sync + 1 if linked else 0
        self.peak_sync = max(self.peak_sync, self.sync)
        if self.sync == SYNC:
            self.opened = self.tick
            self.events.append(Event("unlock", *CORE))

    def _barrage(self) -> None:
        """Trace and fire along the same fixed paths. A new angle needs a fresh warning."""
        assert self.opened is not None
        # Let the pilot cross after linking. Fracture first needs time to bait the trackers.
        elapsed = self.tick - self.opened - (13 * HZ // 4 if self.mission == 3 else 3 * HZ // 2)
        if not self.core_hp or elapsed < 0:
            self.barrage = ()
            return
        windup = (150, 120, 105)[self.difficulty]
        speed = (280, 320, 360)[self.difficulty]
        cycle = elapsed % ((5 - self.difficulty) * HZ)
        # Re-aim at cycle boundaries only. A breach during a countdown must
        # never redirect the pilot's already advertised volley.
        damaged = self.breached is not None and self.breached <= self.tick - cycle
        warnings = []
        last_cue = -1
        for delay, start, finish in _BARRAGES[self.mission]:
            if damaged:
                # Close the escape lanes but leave the center line viable.
                finish = min(609, finish + (90, 115, 78, 120, 108)[self.mission])
            remaining = delay + windup - cycle
            if not 0 <= remaining <= windup:
                continue
            if remaining in (windup, 0) and delay != last_cue:
                self.events.append(Event("lock" if remaining else "bullet", *CORE))
                last_cue = delay
            for x, end in ((start, finish), (1280 - start, 1280 - finish)):
                if remaining:
                    warnings.append(
                        Warning((x, 208), (end, 720), 1 - remaining / windup, remaining)
                    )
                else:
                    vx = (end - x) * speed / (720 - 208)
                    self.bullets.append(Shot(x, 208, vx, speed, -1, barrage=True))
        self.barrage = tuple(warnings)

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

    def _hunt(self) -> None:
        """Mark one recorded position and keep it fixed, even if that echo fades."""
        if self.tick < HUNTER_START:
            return
        age = (self.tick - HUNTER_START) % HUNTER_PERIOD
        if age == 0:
            if mark := hunter_target(self.echoes, self.tick):
                self.hunter = mark
                self.events.append(Event("hunter", mark.x, mark.y, mark.owner))
        elif self.hunter:
            if age >= HUNTER_WINDUP + HUNTER_STRIKE:
                self.hunter = None
                return
            self.hunter = self.hunter._replace(
                charge=min(1.0, age / HUNTER_WINDUP), active=age >= HUNTER_WINDUP
            )
            if age == HUNTER_WINDUP:
                self.events.append(Event("strike", self.hunter.x, self.hunter.y, self.hunter.owner))
                if (
                    not self.legacy
                    and self.tick == NODE_LOCK + HUNTER_WINDUP
                    and self.hunter.over_node()
                ):
                    self.node_down = True
                    for i in range(len(_APPROACHES[3][18])):
                        self._arrivals.pop(18 * HZ + 11 * i, None)
                    self.events.append(Event("node", *NODE))

    def _reflect(self) -> None:
        """Mirror each active echo and return fire from its scanned volleys."""
        self.reflections.clear()
        self._forecast = tuple(
            x
            for bursts in self._bursts
            for t, x in bursts.items()
            if self.tick < t <= self.tick + HZ
        )
        for i, track in enumerate(self.echoes):
            if self.tick > track.duration:
                continue
            p = track.poses[self.tick - 1]
            x, y = 1280 - p.x, 115 + (640 - p.y) * 0.47
            active = self.tick in self._bursts[i]
            until = min((t - self.tick for t in self._bursts[i] if t >= self.tick), default=HZ)
            charge = max(0.0, 1 - until / HZ)
            self.reflections.append(Reflection(x, y, -p.bank, i + 1, charge, active))
            if active:
                for shot in track.volleys[self.tick]:
                    self.bullets.append(
                        Shot(x + p.x - shot.x, y + 16, -shot.vx * 0.4, -shot.vy * 0.32, -2 - i)
                    )
                self.events.append(Event("mirror", x, y, i + 1))

    def _hazards(self) -> None:
        x, y = self.pilot.x, self.pilot.y
        damage = ""
        reflected = False
        source = ""
        for shot in self.bullets:
            shot.advance()
            if shot.inside(x, y, COCKPIT + 5):
                damage = "hit"
                reflected |= shot.owner < -1
                source = "barrage" if shot.barrage else "flanker" if shot.flanker else "shot"
        self.bullets = [s for s in self.bullets if -10 <= s.x <= 1290 and 0 <= s.y <= 730]
        for f in self.fighters:
            if hypot(f.x - x, f.y - y) <= 18 + COCKPIT:
                damage = "hit"
                source = "collision"
        if self.beam and self.beam.touches(self.pilot):
            damage = "beam"
        if (
            self.hunter
            and self.hunter.active
            and hypot(self.hunter.x - x, self.hunter.y - y) <= self.hunter.radius + COCKPIT
        ):
            damage = "strike"
        self._damage(damage, source, reflected)

    def _damage(self, damage: str, source: str, reflected: bool = False) -> None:
        if damage and not self.invulnerable:
            if self.shields:
                self.shields -= 1
                self.invulnerable = SHIELD_GRACE
                self.events.append(Event("shield", self.pilot.x, self.pilot.y, 0))
            else:
                self.outcome = damage
                self.mirror_hit = reflected and damage == "hit"
                if damage == "hit":
                    self.fatal_source = "copy" if reflected else source
