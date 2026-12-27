"""Command the Marigold in a profile-local series of independent watches."""

import json
from pathlib import Path
from typing import TYPE_CHECKING

from .dialogue import SCRIPT
from .sim import HZ
from .watch import DECISION, WATCHES, Watch

if TYPE_CHECKING:
    from .app import App

TITLE = "The Captain’s Chair"
PAGES = ("chair", "watch", "assignment", "watch_pause", "watch_result")

# Ship seconds, including a slower stretch at the lamp. Only the internal
# intercom works while the jammer blocks Kit's radio.
TRANSMISSIONS = (
    ((0, 4, "sol_online"), (5, 9, "sol_count")),
    ((0, 4, "mara_watch_cabin"), (4, 8, "sol_dark"), (8, 11, "sol_light"), (17, 21, "mara_back")),
    ((0, 4, "sol_launch"), (6, 10, "mara_cv_inbound"), (54, 58, "mara_cv_dock")),
)
DEBRIEFS = (
    ("sol_safe", "mara_chair_seat"),
    ("mara_watch_soda",),
    ("sol_dock", "mara_chair_home"),
)
LINE_TIME = 4.5


def records(path: Path) -> list[int]:
    """One star rating per cleared watch, always in route order."""
    try:
        ratings = json.loads(path.read_text())
        if (
            isinstance(ratings, list)
            and len(ratings) <= len(WATCHES)
            and all(type(r) is int and 1 <= r <= 3 for r in ratings)
        ):
            return ratings
    except (OSError, ValueError, RecursionError):
        pass
    return []


class Chair:
    def __init__(self, app: "App"):
        self.app = app
        self.path = app.folder / "bridge.json"
        self.bests = records(self.path)
        self.game = Watch(min(len(self.bests), len(WATCHES) - 1))
        self.reply_at = 0
        self.rearm = False

    def open(self, index: int | None = None) -> None:
        self.app.audio.stop()
        self.app.goto("chair", self.game.index if index is None else index)

    def launch(self, index: int) -> None:
        a = self.app
        self.game = Watch(index)
        self.reply_at = 0
        self.rearm = False
        a.goto("watch")
        a.audio.start_bridge()

    def transmission(self) -> tuple[str, str] | None:
        a, g = self.app, self.game
        if not a.settings.story:
            return None
        if a.page == "watch_result" and g.stars:
            lines = DEBRIEFS[g.index]
            beat = int(a.page_time / LINE_TIME)
            return SCRIPT[lines[beat]] if beat < len(lines) else None
        if a.page == "watch":
            if path := g.assignment:
                if g.tick < DECISION + LINE_TIME * HZ:
                    return SCRIPT[path.command]
                if self.reply_at and self.reply_at <= g.tick < self.reply_at + LINE_TIME * HZ:
                    return SCRIPT[path.reply]
            for start, end, name in TRANSMISSIONS[g.index]:
                if start * HZ <= g.tick < end * HZ:
                    return SCRIPT[name]
        return None

    def options(self) -> tuple[str, ...]:
        page = self.app.page
        g = self.game
        if page == "chair":
            return tuple(s.title for s in WATCHES)
        if page == "assignment":
            return tuple(p.title for p in g.spec.paths)
        if page == "watch_pause":
            return ("Resume", "Restart watch", "Watch list")
        if page == "watch_result":
            advance = ("Next watch",) if g.stars and g.index + 1 < len(WATCHES) else ()
            return (*advance, "Retry watch", "Watch list")
        return ()

    def _finish(self) -> None:
        a, g = self.app, self.game
        a.audio.stop()
        a.goto("watch_result")
        a.audio.cue("won" if g.stars else "fade", 640, 0.7)
        if not g.stars:
            return
        if g.index == len(self.bests):
            self.bests.append(0)
        self.bests[g.index] = max(self.bests[g.index], g.stars)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.bests))
            tmp.replace(self.path)
        except OSError:
            a.problem = "Could not save bridge progress."

    def pause(self) -> None:
        self.app.audio.pause(True)
        self.app.goto("watch_pause")

    def resume(self) -> None:
        self.rearm = self.game.holding
        if not self.rearm:
            self.app.audio.pause(False)
        self.app.goto("watch")

    def handle(self, action: str) -> bool:
        a, g = self.app, self.game
        if a.page == "watch":
            if action == "pause":
                self.pause()
            elif action in ("left", "right"):
                g.selected = (g.selected + (1 if action == "right" else -1)) % 3
                a.audio.ui()
            elif action == "fire" and g.active:
                order = g.active
                issued = g.issue()
                if issued and g.assignment and order == g.assignment.order:
                    self.reply_at = max(g.tick, DECISION + round(LINE_TIME * HZ))
                a.audio.cue("unlock" if issued else "warning", 240 + 400 * g.selected, 0.55)
            elif action == "focus" and g.flash():
                a.audio.cue("relay" if g.holding else "ui", 640, 0.85)
            return True
        if action != "pause":
            return False
        if a.page == "chair":
            a.goto("title")
            a.selection = a.options().index(TITLE)
        elif a.page == "watch_pause":
            self.resume()
        else:
            self.open()
        return True

    def activate(self, choice: str) -> None:
        a = self.app
        if a.page == "chair":
            if a.selection <= len(self.bests):
                self.launch(a.selection)
        elif a.page == "assignment":
            self.game.decide(a.selection)
            self.resume()
        elif choice == "Resume":
            self.resume()
        elif choice == "Watch list":
            self.open()
        elif choice == "Next watch":
            self.open(self.game.index + 1)
        else:
            self.launch(self.game.index)

    def advance(self, dt: float) -> None:
        a, g = self.app, self.game
        held = a.controls.down("focus")
        # Focus loss releases held keys. Give the player time to take the switch back.
        if self.rearm:
            if not held:
                return
            a.audio.pause(False)
            self.rearm = False
        a.accumulator += dt * HZ
        while a.accumulator >= (cost := 3 if g.signal else 1):
            a.accumulator -= cost
            missed = g.missed
            g.step(held)
            if g.status == "decision":
                a.audio.pause(True)
                a.goto("assignment")
                return
            if g.status != "running":
                self._finish()
                return
            if g.missed != missed:
                a.audio.cue("hit", 640, 0.65)
            elif g.active and g.tick == g.active.start * HZ:
                a.audio.cue("lock", 240 + 400 * g.active.circuit, 0.5)
