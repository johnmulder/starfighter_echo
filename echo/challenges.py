"""Offline competition. Runs are separate from campaign sorties and Academy reports."""

from dataclasses import dataclass
from datetime import date
from random import Random
from typing import TYPE_CHECKING

from . import hangar
from .campaign import MISSIONS, best_file
from .replay import Replay
from .sim import HZ, SEED, Game
from .survival import Survival
from .training import prepared

if TYPE_CHECKING:
    from .app import App

PAGES = ("challenges", "records", "hangar", "results")
DAILY, RUSH, SURVIVAL = "Daily challenge", "Boss rush", "Survival"
ELITE = "Elite encounters"
MENU = (DAILY, RUSH, SURVIVAL, ELITE, "Pilot record", "Hangar", "Back")
SEEDS = (76, 305, 524, 832)
QUOTAS = (18, 8, 9, 11, 9)


@dataclass(frozen=True)
class Daily:
    day: date
    mission: int
    seed: int
    goal: str
    silent: bool

    @classmethod
    def for_day(cls, day: date) -> "Daily":
        # Rotate the mission every day. Only use approaches tested on every difficulty.
        n = day.toordinal()
        mission = n % len(MISSIONS)
        rng = Random(n)
        return cls(
            day,
            mission,
            rng.choice(SEEDS),
            rng.choice(("time", "link", "kills")),
            mission == 4 and bool(rng.randrange(2)),
        )

    def key(self, level: int) -> str:
        return f"{self.day.isoformat()}-{level}"

    @property
    def objective(self) -> str:
        if self.goal == "time":
            return "Clear within 28 seconds"
        if self.goal == "link":
            return "Link by 17 seconds"
        return f"Destroy {QUOTAS[self.mission]} escorts as a squadron"

    def meets_goal(self, g: Game) -> bool:
        if self.goal == "time":
            return g.outcome == "won" and g.tick <= 28 * HZ
        if self.goal == "link":
            return g.opened is not None and g.opened <= 17 * HZ
        return sum(s.kills for s in g.stats) >= QUOTAS[self.mission]

    def status(self, g: Game) -> str:
        if self.goal == "time":
            return "Clear by 28.00 s"
        if self.goal == "link":
            return "Link by 17.00 s" if not g.opened else f"Linked at {g.opened / HZ:.2f} s"
        return f"Escorts  {sum(s.kills for s in g.stats)} / {QUOTAS[self.mission]}"


def current_best(replay: Replay | None, mission: int, level: int, seed: int = SEED) -> bool:
    return bool(
        replay
        and not replay.elite
        and not replay.legacy
        and (replay.mission, replay.difficulty, replay.seed) == (mission, level, seed)
    )


class Challenges:
    def __init__(self, app: "App") -> None:
        self.app = app
        self.difficulty = app.settings.difficulty
        self.daily = Daily.for_day(date.today())
        self.mode = ""
        self.spares = 0
        self.ticks = 0
        self.splits: list[int] = []
        self.previous = 0
        self.cleared = False
        self.record = False
        self.scanned = False

    @property
    def continuing(self) -> bool:
        return (
            self.mode == RUSH
            and not self.cleared
            and (self.app.game.outcome == "won" or self.spares > 0)
        )

    def options(self) -> tuple[str, ...]:
        a = self.app
        if a.page == "challenges":
            return MENU
        if a.page == "hangar":
            return (*hangar.NAMES, "Back")
        if a.page == "records":
            return (*(m.name for m in MISSIONS), "Back")
        if self.continuing:
            first = "Next boss" if a.game.outcome == "won" else "Use spare ship"
        else:
            first = "Try again"
        return (first, *(("Review flight",) if a.latest else ()), "Challenges")

    def import_bests(self) -> None:
        """Credit missing campaign records once from compatible local replays."""
        if self.scanned:
            return
        self.scanned = True
        a = self.app
        before = len(a.pilot.missions)
        for m in range(len(MISSIONS)):
            for level in range(3):
                if (m, level) in a.pilot.missions:
                    continue
                result = Replay.load_clear(best_file(a.folder, m, level))
                if result and current_best(result[0], m, level):
                    a.pilot.award(result[1])
        if len(a.pilot.missions) != before:
            a.save_pilot()

    def hub(self, item: str = "") -> None:
        a = self.app
        a.audio.stop()
        self.import_bests()
        self.daily = Daily.for_day(date.today())
        a.goto("challenges", MENU.index(item or self.mode or DAILY))
        self.mode = ""
        a.playback = None
        a.latest = None
        a.flight_no = 0
        a.set_reference(None)
        a.scene.reset()

    def handle(self, action: str) -> bool:
        a = self.app
        if action == "pause":
            self.back()
        elif a.page in ("challenges", "records") and action in ("left", "right"):
            self.difficulty = (self.difficulty + (1 if action == "right" else -1)) % 3
        elif a.page == "records" and action == "focus":
            a.pilot.ghost = not a.pilot.ghost
            a.save_pilot()
        else:
            return False
        a.audio.ui()
        return True

    def back(self) -> None:
        a = self.app
        if a.page == "challenges":
            a.goto("title")
            a.selection = a.options().index("Challenges")
        else:
            self.hub({"records": "Pilot record", "hangar": "Hangar"}.get(a.page, ""))

    def activate(self, choice: str) -> None:
        a = self.app
        if choice == "Back":
            self.back()
        elif a.page == "hangar":
            if a.pilot.unlocked[a.selection]:
                a.pilot.livery = a.selection
                a.scene.livery = a.selection
                a.save_pilot()
        elif a.page == "records":
            replay = Replay.load(best_file(a.folder, a.selection, self.difficulty))
            if (
                replay
                and not replay.elite
                and (replay.mission, replay.difficulty) == (a.selection, self.difficulty)
            ):
                a.open_replay(replay)
        elif choice == ELITE:
            a.elite.open()
        elif choice == "Pilot record":
            a.goto("records")
        elif choice == "Hangar":
            a.goto("hangar", a.pilot.livery)
        elif choice in (DAILY, RUSH, SURVIVAL):
            self.start(choice)
        elif choice in ("Try again", "Restart run"):
            self.start(self.mode)
        elif choice == "Next boss":
            self.launch()
        elif choice == "Use spare ship":
            if a.page == "pause":
                self.ticks += a.game.tick
            self.spares -= 1
            self.launch()
        elif choice in ("Challenges", "Leave run"):
            self.hub()
        elif choice == "Review flight" and a.latest:
            a.open_replay(a.latest)

    def start(self, mode: str) -> None:
        if mode == DAILY and self.daily.day != date.today():
            # Never silently substitute a different mission after midnight.
            self.hub(DAILY)
            return
        self.mode = mode
        self.spares = 2 - self.difficulty if mode == RUSH else 0
        self.ticks = 0
        self.splits.clear()
        self.cleared = self.record = False
        self.app.flight_no = 0
        pilot = self.app.pilot
        if mode == DAILY:
            self.previous = pilot.daily.get(self.daily.key(self.difficulty), 0)
        elif mode == RUSH:
            self.previous = pilot.rush.get(self.difficulty, 0)
        else:
            self.previous = pilot.survival.get(self.difficulty, (0, 0))[0]
        self.launch()

    def launch(self) -> None:
        a = self.app
        a.latest = None
        a.playback = None
        a.flight_no += 1
        a.radio.reset()
        a.set_reference(None)
        a.unlocked = ""
        if self.mode == SURVIVAL:
            a.game = Survival(self.difficulty)
        else:
            daily = self.mode == DAILY
            m = self.daily.mission if daily else len(self.splits)
            seed = self.daily.seed if daily else SEED
            echoes = prepared(m, self.difficulty, seed=seed, silent=daily and self.daily.silent)
            a.game = Game(echoes, seed, mission=m, difficulty=self.difficulty)
            if daily and self.previous:
                result = Replay.load_clear(a.folder / f"daily-{self.daily.key(self.difficulty)}.gz")
                if result:
                    replay, clear = result
                    if (
                        current_best(replay, m, self.difficulty, seed)
                        and replay.duration == self.previous
                        and replay.echoes == echoes
                    ):
                        a.set_reference(replay, clear.track)
        a.scene.reset()
        a.goto("play")
        a.audio.start(a.game)

    def finish(self) -> None:
        a = self.app
        g = a.game
        old = a.pilot.unlocked
        level = self.difficulty
        if isinstance(g, Survival):
            self.ticks = g.elapsed
            result = (g.elapsed, g.kills)
            self.record = result > a.pilot.survival.get(level, (0, 0))
            if self.record:
                a.pilot.survival[level] = result
        else:
            self.ticks += g.tick
            if g.outcome == "won":
                a.latest = Replay.from_game(g)
                if self.mode == DAILY:
                    self.cleared = self.daily.meets_goal(g)
                else:
                    self.splits.append(self.ticks)
                    self.cleared = len(self.splits) == len(MISSIONS)
            self.record = self.cleared and (not self.previous or self.ticks < self.previous)
            if self.record:
                if self.mode == DAILY:
                    key = self.daily.key(level)
                    a.pilot.daily[key] = self.ticks
                    assert a.latest
                    try:
                        path = a.folder / f"daily-{key}.gz"
                        archived = (
                            Replay.load(path)
                            if key in a.pilot.classic_daily and not self.previous
                            else None
                        )
                        a.latest.save(path, previous=archived)
                    except OSError:
                        a.problem = "Could not save the daily ghost."
                else:
                    a.pilot.rush[level] = self.ticks
        if self.record:
            a.save_pilot(old)
        a.goto("results")
