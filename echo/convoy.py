"""The Convoy. Defend a rescue launch from three directions until docking."""

from dataclasses import dataclass
from math import sin, tau

from .sim import HZ, LIMIT, REWIND, SEED, Event, Fighter, Game, Input, Point, Shot, Track

CONVOY = 5
LANES = (240, 640, 1040)
SIDES = ("Left", "Center", "Right")
STAGING_Y = 174
DIVE = HZ
LIFETIME = (4 * HZ, 15 * HZ // 4, 7 * HZ // 2)

# All passes see the same approaches. The first three teach the lanes, the
# pairs reward a second pilot, then the first recordings begin to run out.
WAVES = tuple(
    (second * HZ, lanes)
    for second, lanes in (
        (1, (0,)),
        (5, (1,)),
        (9, (2,)),
        (13, (0, 2)),
        (17, (0, 1)),
        (21, (0, 2)),
        (25, (0, 1)),
        (29, (0, 1, 2)),
        (33, (0, 1, 2)),
        (37, (0, 1, 2)),
        (41, (1, 2)),
        (44, (0,)),
        (47, (1,)),
        (50, (2,)),
        (53, (0,)),
        (56, (1,)),
    )
)


def route(tick: int) -> Point:
    """Position of Kestrel on the crossing, including both endpoints."""
    progress = tick / LIMIT
    return 150 + 980 * progress, 365 + 36 * sin(2 * tau * progress)


@dataclass(slots=True)
class Raider:
    lane: int
    start: int
    due: int
    max_hp: int
    hp: int
    x: float = 0
    y: float = 0

    def move(self, tick: int) -> None:
        # Slide into the marked lane, brake, then dive at the rendezvous
        # point. Shots can still intercept a raider on the impact tick.
        x = LANES[self.lane]
        approach = max(0, 1 - (tick - self.start) / (HZ // 2)) ** 2
        dive = max(0, 1 - (self.due - tick) / DIVE) ** 2
        dx, dy = route(self.due)
        self.x = x + (self.lane - 1) * LANES[0] * approach + (dx - x) * dive
        rise = STAGING_Y * approach if self.lane == 1 else 0
        self.y = STAGING_Y - rise + (dy - STAGING_Y) * dive


class Convoy(Game):
    def __init__(self, echoes: tuple[Track, ...] = (), *, difficulty: int = 1, seed: int = SEED):
        super().__init__(echoes, difficulty=difficulty, seed=seed)
        self.mission = CONVOY
        self._arrivals.clear()
        self.max_hull = self.hull = (6, 5, 4)[difficulty]
        self.ship = route(0)
        self.raiders: list[Raider] = []
        self.missed: list[tuple[int, int]] = []
        self.wave = 0

    @property
    def next_wave(self) -> tuple[int, tuple[int, ...]] | None:
        """Arrival tick and lanes of the next group."""
        return WAVES[self.wave] if self.wave < len(WAVES) else None

    @property
    def last_hit(self) -> tuple[int, int] | None:
        """Tick and approach lane of the last hull impact."""
        return self.missed[-1] if self.missed else None

    def _incoming(self) -> None:
        wave = self.next_wave
        if wave and wave[0] == self.tick:
            self.wave += 1
            hp = (6, 9, 12)[self.difficulty]
            for lane in wave[1]:
                self.raiders.append(
                    Raider(lane, self.tick, self.tick + LIFETIME[self.difficulty], hp, hp)
                )
                self.events.append(Event("raid", LANES[lane], STAGING_Y, lane))
            # Escort fire pressures the cockpit while raiders commit to Kestrel.
            if self.wave >= 3:
                drift = 160 if self.wave % 2 else -160
                for i in range(self.difficulty + 1):
                    x = LANES[(self.wave + i) % len(LANES)]
                    tracker = self.difficulty == 2 and self.wave in (5, 8, 11) and x == LANES[1]
                    kind = "tracker" if tracker else "fighter"
                    self.fighters.append(
                        Fighter(x - drift, 200, drift, 127, kind=kind, flanker=tracker)
                    )
        for raider in self.raiders:
            raider.move(self.tick)

    def _impact(self, shot: Shot) -> str:
        for raider in self.raiders:
            if shot.inside(raider.x, raider.y, 31):
                raider.hp -= 1
                if raider.hp:
                    return "hit"
                self.raiders.remove(raider)
                self.stats[shot.owner].kills += 1
                return "kill"
        return self._fighter_hit(shot)

    def _damage_hull(self) -> None:
        for raider in self.raiders:
            if raider.due == self.tick:
                self.hull -= 1
                self.missed.append((self.tick, raider.lane))
                self.events.append(Event("hull", *self.ship, raider.lane))
                if not self.hull:
                    break
        self.raiders = [r for r in self.raiders if r.due > self.tick]

    def step(self, controls: Input) -> None:
        self.events = []
        if self.outcome != "flying":
            return
        self.tick += 1
        self.ship = route(self.tick)
        self.invulnerable = max(0, self.invulnerable - 1)
        self.inputs.append(controls)
        self._fly(controls)
        self._incoming()
        self._formation()
        self._tracers()
        self._damage_hull()
        self._hazards()
        # Resolve both sets of hazards before accepting a dock or a rewind.
        if self.hull == 0:
            self.outcome = "convoy"
            self.events.append(Event("death", *self.ship))
        elif self.outcome == "hit":
            self.events.append(Event("death", self.pilot.x, self.pilot.y, 0))
        elif self.tick == LIMIT:
            self.outcome = "won"
            self.events.append(Event("won", *self.ship))
        elif self.rewind == REWIND:
            self.outcome = "rewind"
        if self.outcome != "flying":
            self.track.cause = self.outcome
