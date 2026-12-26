"""Endless escort waves. Each completed minute becomes a single new wingman."""

from random import Random
from typing import TYPE_CHECKING, NamedTuple

from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE
from .sim import HZ, LANES, LIMIT, Event, Fighter, Game, Input, Pose, Track

if TYPE_CHECKING:
    from .ui import Interface


# Lane numbers are the positions at lock time. Trackers can aim across the
# whole field, so sitting at either edge won't outlast the squadron.
_WAVES = (
    ("Vanguard", "fighter", (1, 3, 5)),
    ("Pincer", "tracker", (0, 6)),
    ("Double tap", "jammer", (1, 2, 4, 5)),
    ("Crossfire", "fighter", (0, 2, 3, 4, 6)),
    ("Pursuit", "tracker", (1, 3, 5)),
    ("Barrage", "guard", (0, 1, 2, 4, 5, 6)),
)


class SectorStart(NamedTuple):
    """Only this state and the armed echoes carry across a sector boundary."""

    sector: int
    pilot: Pose
    shields: int
    invulnerable: int
    kills: int


class Survival(Game):
    # The same shot and kill credit rules, without a hidden carrier collision.
    _impact = Game._fighter_hit

    def __init__(self, difficulty: int, sector: int = 1, echoes: tuple[Track, ...] = ()):
        super().__init__(echoes, difficulty=difficulty)
        self.sector = sector
        self.wave = 0
        self.start = SectorStart(sector, self.pilot, self.shields, self.invulnerable, 0)
        self._arrivals.clear()
        self._next_wave = HZ
        self._patterns = list(_WAVES)
        if sector > 1:
            # Remain reproducible without falling into a repeating loop when
            # the sector cadence reaches its cap.
            Random(self.seed + sector).shuffle(self._patterns)

    @property
    def elapsed(self) -> int:
        return (self.sector - 1) * LIMIT + self.tick

    @property
    def kills(self) -> int:
        return self.start.kills + sum(s.kills for s in self.stats)

    @classmethod
    def from_start(
        cls, difficulty: int, echoes: tuple[Track, ...], start: SectorStart
    ) -> "Survival":
        game = cls(difficulty, start.sector, echoes)
        game.start = start
        game.pilot = start.pilot
        game.shields = start.shields
        game.invulnerable = start.invulnerable
        return game

    def next_sector(self) -> "Survival":
        if self.outcome != "sector":
            raise ValueError("Only a completed minute can become a wingman")
        start = SectorStart(
            self.sector + 1, self.pilot, self.shields, self.invulnerable, self.kills
        )
        return self.from_start(self.difficulty, (*self.echoes[-2:], self.track), start)

    def _incoming(self) -> tuple[str, str, tuple[int, ...]]:
        return self._patterns[self.wave % len(self._patterns)]

    def _dispatch(self) -> None:
        _, kind, lanes = self._incoming()
        drift = 160 if (self.sector + self.wave) % 2 else -160
        for lane in lanes:
            y = 116 + 14 * abs(lane - 3)
            self.fighters.append(
                Fighter(LANES[lane] - drift, y, drift, 127, kind=kind, flanker=kind == "tracker")
            )
        self.wave += 1
        # Accelerate through the minute and keep tightening the spacing as
        # the pilot collects wingmen. Leave time to see and react to each lock.
        gap = (540, 480, 405)[self.difficulty] - 57 * (self.sector - 1) - self.tick // 72
        self._next_wave += max(216, gap)
        if self._next_wave > LIMIT - 2 * HZ:
            self._next_wave = LIMIT + 1

    def step(self, controls: Input) -> None:
        self.events = []
        if self.outcome != "flying":
            return
        self.tick += 1
        self.invulnerable = max(0, self.invulnerable - 1)
        controls = controls._replace(rewind=False)
        self.inputs.append(controls)
        self._fly(controls)
        if self.tick == self._next_wave:
            self._dispatch()
        self._formation()
        self._tracers()
        self._hazards()
        if self.outcome != "flying":
            self.events.append(Event("death", self.pilot.x, self.pilot.y, 0))
        elif self.tick == LIMIT:
            self.outcome = "sector"
        if self.outcome != "flying":
            self.track.cause = self.outcome


def clock(ticks: int) -> str:
    minutes, rest = divmod(ticks, LIMIT)
    return f"{minutes:02}:{rest / HZ:05.2f}"


def draw_survival(ui: "Interface", g: Survival) -> None:
    c, a = ui.c, ui.a
    best = a.pilot.survival.get(g.difficulty)
    c.box(0, 0, 1280, 73, DARK)
    c.mono("SURVIVAL", 24, 20, TEAL, 14, tracking=2)
    c.text(clock(g.elapsed), 23, 48, 29, WHITE, "display", max_w=175)
    c.box(213, 14, 1, 44, LINE)
    c.mono(f"SECTOR {g.sector:02}   /   WAVE {max(1, g.wave):02}", 239, 20, TEAL, 14)
    if any(f.lock for f in g.fighters):
        tip = "Target locked. Release Focus and dodge."
        color = GOLD
    elif g.tick >= LIMIT - 4 * HZ:
        tip = (
            "Hold on. Practice ends at the sector boundary."
            if a.tactics
            else "Hold on. Your flight joins the next sector."
        )
        color = TEAL
    elif g.sector > 1 and g.tick < 3 * HZ:
        tip = "Your last flight is now an echo."
        color = TEAL
    else:
        tip = "Survive each minute. Keep your last 3 echoes."
        color = WHITE
    c.text(tip, 239, 47, 20, color, max_w=415)
    for center, label, value in (
        (694, "ECHOES", f"{len(g.echoes)} / 3"),
        (836, "KILLS", str(g.kills)),
        (975, "NEXT ECHO", f"{(LIMIT - g.tick) / HZ:04.1f} s"),
        (1155, "BEST", clock(best[0]) if best else "—"),
    ):
        c.mono(label, center, 20, DIM, 13, "center")
        c.text(value, center, 47, 21, WHITE, "display", "center", max_w=143)
    c.box(0, 72, 1280, 2, LINE)
    c.box(0, 72, 1280 * g.tick / LIMIT, 2, TEAL)

    c.box(0, 671, 1280, 49, DARK)
    x = c.key(ui.key("fire"), 23, 695, "Hold to stop" if a.settings.auto_fire else "Fire")
    x = c.key(ui.key("focus"), x, 695, "Focus")
    x = c.key(ui.key("pause"), x, 695, "Pause")
    if not g.difficulty:
        c.mono(f"SHIELDS {g.shields}", x, 695, TEAL, 14)
    if g._next_wave < LIMIT:
        name, _, lanes = g._incoming()
        remaining = (g._next_wave - g.tick) / HZ
        if remaining <= 1:
            for lane in lanes:
                c.diamond(LANES[lane], 88, 6, ORANGE, 2)
        c.mono(f"INBOUND   /   {name.upper()}   {remaining:.1f} s", 1255, 695, GOLD, 14, "right")
