"""Persistent pilot achievements. Only a completed campaign flight earns a grade."""

import json
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

from .campaign import DIFFICULTIES, MISSIONS, best_file
from .graphics import DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas
from .sim import HZ, LIMIT, TURRET_HP, Game

if TYPE_CHECKING:
    from .ui import Interface

GRADES = ("D", "C", "B", "A", "S")
MEDALS = ("Precision", "Efficiency", "Ingenuity")
TITLES = ((0, "Cadet"), (3, "Pilot"), (6, "Flight Leader"), (10, "Squadron Leader"), (15, "Ace"))
INGENUITY = (
    "Link after your only echo fades. Its shots keep flying.",
    "Have one echo hit left and destroy five escorts.",
    "Deal half the turret damage or more with echoes.",
    "Bait the hunter into destroying the tracking node.",
    "Record a wing and leave the copies no shots to fire.",
)


@dataclass(frozen=True)
class Award:
    grade: str
    marks: tuple[bool, ...]
    medals: tuple[str, ...]
    new_medals: tuple[str, ...]


@dataclass(frozen=True)
class MissionRecord:
    grade: str
    medals: tuple[str, ...]
    ticks: int
    echoes: int
    classic: bool = False


def _ingenuity(g: Game) -> bool:
    # Use stats resolved during the victory. Replaying the original wing can
    # change which ships its bullets hit, especially in a larger squadron.
    if g.mission == 0:
        return len(g.echoes) == 1 and g.echoes[0].duration < (g.opened or 0)
    if g.mission == 1:
        return any(s.left and s.kills >= 5 for s in g.stats[1:])
    if g.mission == 2:
        return sum(s.turret for s in g.stats[1:]) * 2 >= TURRET_HP
    if g.mission == 3:
        return g.node_down
    # Early rewinds can rely on shots that land after the recording ends.
    # Their predicted relay windows are deliberately absent from replay files.
    return not g.copies_armed and any(s.left or s.right for s in g.stats[1:])


@dataclass
class Pilot:
    missions: dict[tuple[int, int], MissionRecord] = field(default_factory=dict)
    daily: dict[str, int] = field(default_factory=dict)
    rush: dict[int, int] = field(default_factory=dict)
    survival: dict[int, tuple[int, int]] = field(default_factory=dict)
    livery: int = 0
    ghost: bool = False
    classic_daily: dict[str, int] = field(default_factory=dict)
    classic_rush: dict[int, int] = field(default_factory=dict)

    @property
    def total(self) -> int:
        return len({(m, medal) for (m, _), r in self.missions.items() for medal in r.medals})

    @property
    def title(self) -> str:
        count = self.total
        return next(title for threshold, title in reversed(TITLES) if count >= threshold)

    @property
    def unlocked(self) -> tuple[bool, ...]:
        minute = any(ticks >= LIMIT for ticks, _ in self.survival.values())
        return (
            True,
            self.total > 0,
            bool(self.daily or self.classic_daily),
            bool(self.rush or self.classic_rush),
            minute,
        )

    def award(self, game: Game) -> Award:
        if game.outcome != "won" or not game.opened or game.legacy or game.classic:
            raise ValueError("Only current campaign clears can earn a grade")
        t = game.tick
        minimum = len(game.echoes) == (2 if game.mission == 2 else 1)
        marks = (t <= 35 * HZ, t <= 28 * HZ, game.opened <= 35 * HZ // 2, minimum)
        grade = GRADES[sum(marks)]
        earned = (game.opened <= 17 * HZ, minimum and t <= 30 * HZ, _ingenuity(game))
        medals = tuple(name for name, yes in zip(MEDALS, earned) if yes)
        key = (game.mission, game.difficulty)
        old = self.missions.get(key)
        previous = old.medals if old else ()
        new = tuple(name for name in medals if name not in previous)
        best = (t, len(game.echoes))
        if old and not old.classic:
            best = min(best, (old.ticks, old.echoes))
        self.missions[key] = MissionRecord(
            max(grade, old.grade, key=GRADES.index) if old else grade,
            tuple(name for name in MEDALS if name in previous or name in new),
            *best,
        )
        return Award(grade, marks, medals, new)

    def save(self, path: Path) -> None:
        data = {
            "version": 2,
            "classic_daily": self.classic_daily,
            "classic_rush": self.classic_rush,
            "missions": {f"{m}-{d}": asdict(r) for (m, d), r in self.missions.items()},
            "daily": self.daily,
            "rush": self.rush,
            "survival": self.survival,
            "livery": self.livery,
            "ghost": self.ghost,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        pending = path.with_suffix(".tmp")
        pending.write_text(json.dumps(data))
        pending.replace(path)

    @classmethod
    def load(cls, path: Path) -> "Pilot":
        try:
            data = json.loads(path.read_text())
            if (
                type(data["version"]) is not int
                or data["version"] not in (1, 2)
                or type(data["ghost"]) is not bool
            ):
                return cls()
            pilot = cls(ghost=data["ghost"])
            classic = data["version"] == 1
            levels = tuple(str(i) for i in range(len(DIFFICULTIES)))
            for key, row in data["missions"].items():
                m, d = key.split("-")
                if m not in tuple(str(i) for i in range(len(MISSIONS))) or d not in levels:
                    return cls()
                medals = row["medals"]
                previous = classic or row["classic"]
                if not (
                    row["grade"] in GRADES
                    and type(previous) is bool
                    and isinstance(medals, list)
                    and len(set(medals)) == len(medals)
                    and all(name in MEDALS for name in medals)
                    and type(row["ticks"]) is int
                    and 0 < row["ticks"] <= LIMIT
                    and type(row["echoes"]) is int
                    and 1 <= row["echoes"] <= 3
                ):
                    return cls()
                pilot.missions[int(m), int(d)] = MissionRecord(
                    row["grade"], tuple(medals), row["ticks"], row["echoes"], previous
                )
            # Survival uses unchanged rules. Only timed boss modes need separate records.
            for prefix in ("",) if classic else ("", "classic_"):
                daily = pilot.classic_daily if classic or prefix else pilot.daily
                rush = pilot.classic_rush if classic or prefix else pilot.rush
                for key, t in data[prefix + "daily"].items():
                    day, d = key.rsplit("-", 1)
                    if (
                        d not in levels
                        or date.fromisoformat(day).isoformat() != day
                        or type(t) is not int
                        or not 0 < t <= LIMIT
                    ):
                        return cls()
                    daily[key] = t
                for d, t in data[prefix + "rush"].items():
                    if d not in levels or type(t) is not int or not 0 < t <= 7 * LIMIT:
                        return cls()
                    rush[int(d)] = t
            for d, pair in data["survival"].items():
                if d not in levels or not isinstance(pair, list) or len(pair) != 2:
                    return cls()
                if any(type(n) is not int or n < 0 for n in pair):
                    return cls()
                pilot.survival[int(d)] = (pair[0], pair[1])
            index = data["livery"]
            if type(index) is int and 0 <= index < len(pilot.unlocked) and pilot.unlocked[index]:
                pilot.livery = index
            return pilot
        except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
            return cls()


def _badge(c: Canvas, x: int, y: int, earned: bool) -> None:
    color = GOLD if earned else LINE
    for side in (-1, 1):
        c.poly([(x + side * 11, y + 7), (x + side * 13, y + 24), (x, y + 17), (x, y + 5)], color)
    c.disc(x, y, 17, color, 2)
    if earned:
        c.glow(x, y, 28, (65, 39, 0))
        c.diamond(x, y, 10, GOLD)
    else:
        c.diamond(x, y, 8, DIM, 2)


def draw_record(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    pilot = a.pilot
    d = a.challenges.difficulty
    back = a.selection == len(MISSIONS)
    m = 0 if back else a.selection
    total = pilot.total
    selected = pilot.missions.get((m, d))
    a.scene.background(a.page_time, mission=m)
    c.shade(213)
    c.heading("CHALLENGES   /   CAMPAIGN", "PILOT RECORD", 80, 55)
    milestone = next(
        (f"NEXT   /   {name.upper()} AT {n}" for n, name in TITLES if n > total), "TOP TITLE"
    )
    c.mono(milestone, 661, 55, TEAL, 13)
    c.text(pilot.title.upper(), 661, 100, 26, WHITE, "display", max_w=257)
    c.mono(f"{total} / 15 DISTINCT MEDALS", 1200, 55, GOLD, 14, "right")
    for i in range(15):
        c.box(945 + 17 * i, 91, 13, 16, GOLD if i < total else LINE)
    c.line((80, 149), (1200, 149), LINE)
    c.mono(DIFFICULTIES[d].upper(), 84, 180, TEAL, 15, tracking=2)
    c.mono("GRADE", 483, 180, DIM, 14, "center")
    c.mono("MEDALS", 578, 180, DIM, 14, "center")
    ui.menu(77, 228, 355, 59)
    for i in range(len(MISSIONS)):
        y = 228 + 59 * i
        row = pilot.missions.get((i, d))
        c.text(row.grade if row else "—", 483, y, 23, WHITE if row else LINE, "display", "center")
        for j, name in enumerate(MEDALS):
            has = row and name in row.medals
            c.diamond(558 + 20 * j, y, 6, GOLD if has else LINE, 0 if has else 2)
    c.line((636, 175), (636, 541), LINE)
    best_label = "ORIGINAL RULES" if selected and selected.classic else "PERSONAL BEST"
    c.mono("MISSION MEDALS" if back else best_label, 670, 180, TEAL, 14)
    time = f"{selected.ticks / HZ:.2f} s" if selected else "—"
    c.text("OVERVIEW" if back else time, 670, 234, 44, WHITE, "display")
    c.mono("GHOST", 1198, 180, TEAL, 14, "right")
    c.text(
        "ON" if pilot.ghost else "OFF",
        1198,
        234,
        29,
        GOLD if pilot.ghost else DIM,
        "display",
        "right",
    )
    minimum = "the minimum squadron" if back else "2 echoes" if m == 2 else "1 echo"
    goals = (
        "Link by 17 seconds.",
        f"Clear with {minimum} in 30 seconds or less.",
        "Use the special recording tactic on each mission." if back else INGENUITY[m],
    )
    for j, (name, goal) in enumerate(zip(MEDALS, goals)):
        y = 310 + 85 * j
        if back:
            count = sum(name in r.medals for (_, level), r in pilot.missions.items() if d == level)
            has = count == len(MISSIONS)
            status = f"{count} / {len(MISSIONS)}"
        else:
            has = bool(selected and name in selected.medals)
            status = "EARNED" if has else "OPEN"
        c.line((666, y - 39), (1200, y - 39), LINE)
        _badge(c, 695, y, has)
        c.text(name.upper(), 737, y - 10, 19, GOLD if has else WHITE, "display", tracking=1)
        c.mono(status, 1198, y - 10, GOLD if has else DIM, 14, "right")
        c.text(goal, 737, y + 18, 19, DIM, max_w=460)
    c.line((80, 556), (1200, 556), LINE)
    c.mono("D   C   B   A   S", 84, 594, ORANGE, 15)
    c.text(
        f"Gain one grade each for a clear by 35 s, a clear by 28 s, a link by 17.5 s and flying with {minimum}.",
        285,
        594,
        19,
        WHITE,
        max_w=904,
    )
    c.line((80, 631), (1200, 631), LINE)
    x = c.key(ui.key("up") + " / " + ui.key("down"), 80, 666, "Mission")
    x = c.key(ui.key("left") + " / " + ui.key("right"), x, 666, "Difficulty")
    x = c.key(ui.key("focus"), x, 666, "Toggle ghost")
    if not back and best_file(a.folder, m, d).is_file():
        x = c.key(ui.key("fire"), x, 666, "Review")
    c.key(ui.key("fire") + " / " + ui.key("pause") if back else ui.key("pause"), x, 666, "Back")
