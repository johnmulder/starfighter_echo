"""Local, opt-in playtest notes. No player identity, input stream or replay data."""

import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from .campaign import DIFFICULTIES, MISSIONS
from .sim import HZ, LIMIT, Game, Track
from .version import VERSION

if TYPE_CHECKING:
    from .ui import Interface

_ACTIVITIES = ("lesson", "demo", "practice")
_WINGS = ("", "left", "right")
_DEATHS = ("hit", "beam", "strike")
_SYSTEMS = {"darwin": "macOS", "win32": "Windows", "linux": "Linux"}
FEEDBACK = {
    "": "Skip question",
    "controls": "Steering and aiming",
    "echo": "Recording an echo",
    "wings": "Choosing a wing",
    "link": "Timing the link",
    "danger": "Dodging shots",
    "display": "Reading the display",
    "clear": "Nothing was difficult",
}


def _wing(track: Track, mission: int) -> str:
    # An echo on the right cannot operate the live switch in Blackout.
    return next((side for _, _, side in track.relay_windows if mission != 1 or side == "left"), "")


@dataclass
class Flight:
    mission: str
    difficulty: str
    practice: bool
    academy_used: bool
    echo_wings: list[str]
    outcome: str = "incomplete"
    ticks: int = 0
    link_tick: int | None = None
    source: str = ""
    first_wing_hit: str = ""
    usable_wing: str = ""
    hinted: bool = False
    assisted: bool = False

    @property
    def changed_wings(self) -> bool:
        saved = set(self.echo_wings) - {""}
        return len(saved) == 1 and self.first_wing_hit in {"left", "right"} - saved

    def valid(self) -> bool:
        return (
            self.mission in (m.name for m in MISSIONS)
            and self.difficulty in DIFFICULTIES
            and type(self.assisted) is bool
            and all(type(v) is bool for v in (self.practice, self.academy_used, self.hinted))
            and isinstance(self.echo_wings, list)
            and len(self.echo_wings) <= 3
            and all(w in _WINGS for w in self.echo_wings)
            and self.outcome in (*_DEATHS, "rewind", "timeout", "won", "incomplete")
            and type(self.ticks) is int
            and 0 <= self.ticks <= LIMIT
            and (
                self.link_tick is None
                or (type(self.link_tick) is int and 0 < self.link_tick <= self.ticks)
            )
            and self.source in ("", "shot", "collision", "flanker", "copy", "barrage")
            and self.first_wing_hit in _WINGS
            and self.usable_wing in _WINGS
        )


def report_paths(folder: Path) -> list[Path]:
    paths = [
        p
        for p in folder.glob("playtest-*.json")
        if re.fullmatch(r"playtest-[0-9]{4,9}", p.stem) and p.is_file()
    ]
    return sorted(paths, key=lambda p: int(p.stem[9:]), reverse=True)


def _reserve(folder: Path) -> Path:
    folder.mkdir(exist_ok=True, parents=True)
    paths = report_paths(folder)
    n = 1 + int(paths[0].stem[9:]) if paths else 1
    while True:
        path = folder / f"playtest-{n:04}.json"
        try:
            path.touch(exist_ok=False)
            return path
        except FileExistsError:
            n += 1


class Report:
    def __init__(self, folder: Path, *, existing: Path | None = None):
        self.path = existing or _reserve(folder)
        self.activities = dict.fromkeys(_ACTIVITIES, 0)
        self.flights: list[Flight] = []
        self.build = VERSION
        self.system = _SYSTEMS.get(sys.platform, "Other")
        self.feedback = ""
        if existing is None:
            self._save()

    def _save(self) -> None:
        data = {
            "version": 2,
            "build": self.build,
            "system": self.system,
            "feedback": self.feedback,
            "ticks_per_second": HZ,
            "activities": self.activities,
            "flights": [asdict(f) for f in self.flights],
        }
        tmp = self.path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            tmp.replace(self.path)
        except OSError:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
            raise

    def answer(self, choice: str) -> None:
        if choice not in FEEDBACK:
            raise ValueError("Unknown playtest answer")
        self.feedback = choice
        self._save()

    def academy(self, activity: str) -> None:
        self.activities[activity] += 1
        self._save()

    def launch(self, game: Game, practice: bool, *, assisted: bool = False) -> None:
        # Commit the launch immediately so a quit or restart cannot erase an attempt.
        self.flights.append(
            Flight(
                MISSIONS[game.mission].name,
                DIFFICULTIES[game.difficulty],
                practice,
                any(self.activities.values()),
                [_wing(echo, game.mission) for echo in game.echoes],
                assisted=assisted,
            )
        )
        self._save()

    def finish(self, game: Game, practice: bool, *, hinted: bool = False) -> None:
        if not self.flights:
            return
        f = self.flights[-1]
        if f.outcome != "incomplete" or f.practice != practice:
            return
        if game.outcome != "flying":
            f.outcome = game.outcome
            if f.outcome != "won":
                f.usable_wing = _wing(game.track, game.mission)
        f.ticks = game.tick
        f.link_tick = game.opened
        f.source = game.fatal_source
        f.first_wing_hit = next((s for _, s in game.track.hits if s in ("left", "right")), "")
        f.hinted = hinted
        self._save()


def load_report(path: Path) -> Report | None:
    try:
        if not path.is_file():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        visits = data["activities"]
        if (
            type(data["version"]) is not int
            or data["version"] not in (1, 2)
            or type(data["ticks_per_second"]) is not int
            or data["ticks_per_second"] != HZ
            or not isinstance(visits, dict)
            or visits.keys() != set(_ACTIVITIES)
            or any(type(n) is not int or n < 0 for n in visits.values())
            or not isinstance(data["flights"], list)
        ):
            return None
        report = Report(path.parent, existing=path)
        if data["version"] == 2:
            if (
                not isinstance(data["build"], str)
                or len(data["build"]) > 24
                or not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+(?:-[a-zA-Z0-9.-]+)?", data["build"])
                or data["system"] not in (*_SYSTEMS.values(), "Other")
                or data["feedback"] not in FEEDBACK
            ):
                return None
            report.build = data["build"]
            report.system = data["system"]
            report.feedback = data["feedback"]
        else:
            report.build = "legacy"
            report.system = "Unknown"
        report.activities = visits
        report.flights = [Flight(**entry) for entry in data["flights"]]
        if all(f.valid() for f in report.flights):
            return report
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        pass
    return None


def draw_report(ui: "Interface", report: Report | None, number: int, count: int) -> None:
    from .graphics import DIM, LINE, TEAL, WHITE

    c, a = ui.c, ui.a
    a.scene.background(a.page_time)
    c.shade(216)
    c.heading("FLIGHT ACADEMY   /   LOCAL REPORT", "PLAYTEST", 82, 54)
    c.line((79, 149), (1200, 149), LINE)
    if count:
        c.mono(f"REPORT   {number:02} / {count:02}", 1197, 55, TEAL, 15, "right", 2)
    if report:
        _draw_results(ui, report)
    else:
        message = "Could not read this report." if count else "No playtests saved yet."
        c.text(message, 640, 332, 30, WHITE, "display", "center")
        if not count:
            c.text(
                "Start a guest playtest to save a report here.",
                640,
                390,
                21,
                DIM,
                align="center",
            )
    c.line((79, 630), (1200, 630), LINE)
    x = c.key(ui.key("pause"), 80, 667, "Back")
    if count > 1:
        x = c.key(ui.key("left") + " / " + ui.key("right"), x, 667, "Report")
    if report:
        c.key(ui.key("up") + " / " + ui.key("down"), x, 667, "Difficulty")


def _draw_results(ui: "Interface", report: Report) -> None:
    from .graphics import DIM, GOLD, LINE, ORANGE, TEAL, WHITE

    c = ui.c
    level = DIFFICULTIES[ui.a.selection]
    c.mono(report.path.name.upper(), 381, 107, DIM, 16)
    if report.build != "legacy":
        c.mono(f"{report.system}   /   {report.build}", 627, 107, DIM, 14)
    c.text(level.upper(), 1198, 102, 32, WHITE, "display", "right")
    flights = [f for f in report.flights if f.difficulty == level]
    gate = [f for f in flights if not f.practice and f.mission == MISSIONS[0].name]
    linked = next((f for f in gate if f.link_tick), None)
    scope = (
        "INCLUDES ASSISTED FLIGHTS"
        if any(f.assisted for f in gate)
        else "FIRST LAUNCH TO REACH EACH MILESTONE"
    )
    c.mono(f"SPLIT GATE    /    {scope}", 82, 183, TEAL, 14)
    if linked:
        used = "YES" if linked.academy_used else "NO"
        c.mono(f"ACADEMY BEFORE LINK    /    {used}", 1198, 183, DIM, 14, "right")
    for i, title in enumerate(("USABLE ECHO", "CHANGED WINGS", "LINK", "CLEAR")):
        x = 82 + i * 283
        first = next(
            (
                n
                for n, f in enumerate(gate, 1)
                if (f.usable_wing, f.changed_wings, f.link_tick, f.outcome == "won")[i]
            ),
            None,
        )
        col = DIM if not first else GOLD if i == 2 and first > 3 else TEAL
        c.box(x, 210, 266, 67, (16, 34, 48))
        c.box(x, 210, 4, 67, col if i != 2 else ORANGE)
        c.text(f"#{first}" if first else "—", x + 22, 242, 29, col, "display", max_w=75)
        c.mono(title, x + 248, 243, WHITE, 14, "right")
    heads = ("LAUNCH", "LINK", "CLEAR", "DEATH", "REWIND", "TIMEOUT", "EXIT", "HINT", "PRACTICE")
    c.mono("CAMPAIGN", 82, 323, TEAL, 14)
    for i, head in enumerate(heads):
        c.mono(head, 345 + 100 * i, 323, TEAL if i < 8 else GOLD, 13, "center")
    for row, mission in enumerate(MISSIONS):
        y = 366 + 41 * row
        c.line((82, y - 21), (1196, y - 21), LINE)
        runs = [f for f in flights if f.mission == mission.name]
        live = [f for f in runs if not f.practice]
        practice = [f for f in runs if f.practice]
        c.text(mission.name, 82, y, 20, WHITE if runs else DIM)
        values = (
            len(live),
            sum(f.link_tick is not None for f in live),
            sum(f.outcome == "won" for f in live),
            sum(f.outcome in _DEATHS for f in live),
            sum(f.outcome == "rewind" for f in live),
            sum(f.outcome == "timeout" for f in live),
            sum(f.outcome == "incomplete" for f in live),
            sum(f.hinted for f in live),
        )
        for i, value in enumerate(values):
            color = DIM if not value else TEAL if i in (1, 2) else WHITE
            c.mono(str(value) if value else "·", 345 + 100 * i, y, color, 19, "center")
        clears = sum(f.outcome == "won" for f in practice)
        stat = f"{clears}/{len(practice)}" if practice else "·"
        c.mono(stat, 1145, y, GOLD if practice else DIM, 19, "center")
    c.line((82, 552), (1196, 552), LINE)
    visits = report.activities
    c.mono(
        f"ALL LEVELS   /   LESSONS {visits['lesson']}     DEMOS {visits['demo']}",
        82,
        592,
        DIM,
        14,
    )
    if report.feedback:
        c.mono(f"HARDEST   /   {FEEDBACK[report.feedback]}", 530, 592, WHITE, 14)
    c.text("Practice shows clears / launches.", 1196, 592, 17, GOLD, align="right")
