"""Command the Marigold in a profile-local series of independent watches."""

import json
from pathlib import Path
from typing import TYPE_CHECKING

from .campaign import ENDINGS
from .convoy import Convoy
from .dialogue import SCRIPT
from .replay import Playback, Replay
from .sim import HZ, Game
from .watch import DECISION, FRACTURE, LAST_LIGHT, LOCKS, WATCHES, Watch

if TYPE_CHECKING:
    from .app import App

TITLE = "The Captain’s Chair"
PAGES = ("chair", "watch", "assignment", "watch_pause", "watch_result")

# Ship seconds, including a slower stretch at the lamp. Only the internal
# intercom works while the jammer blocks Kit's radio.
TRANSMISSIONS = (
    ((0, 4, "sol_online"), (4, 8, "sol_count")),
    (
        (0, 4, "mara_watch_cabin"),
        (4, 7.5, "sol_dark"),
        (7.5, 11, "sol_light"),
        (17, 21, "mara_back"),
    ),
    (
        (0, 3.8, "sol_launch"),
        (3.8, 7, "mara_chair_kid"),
        (7, 11, "mara_cv_inbound"),
        (54, 58, "mara_cv_dock"),
    ),
    ((0, 3, "sol_before_plot"),),
    ((0, 3, "sol_weight_shutters"),),
)
REUNIONS: dict[str, tuple[str, ...]] = {
    "burn": ("kit_weight_gone", "mara_weight_find", "kit_weight_alright", "mara_weight_dream"),
    "keep": (
        "mara_weight_seat",
        "kit_weight_off",
        "mara_weight_stay",
        "kit_weight_over",
        "mara_weight_pillow",
    ),
}
LINE_TIME = 4.5
# A short breath before a reply, independent of the mixer and voice setting.
REPLY_AFTER = {
    "mara_weight_remote": 2.84,
    "mara_weight_beside": 2.52,
    "mara_weight_habit": 2.11,
    "mara_weight_yes": 1.51,
    "mara_weight_bunk": 3.88,
    "mara_weight_having": 4.12,
    "mara_weight_find": 3.36,
    "mara_weight_dream": 3.51,
    "mara_weight_seat": 4.13,
    "mara_weight_stay": 2.77,
    "mara_weight_pillow": 1.88,
    "sol_weight_shutters": 2.73,
    "sol_weight_helm": 3.01,
    "sol_weight_coat": 2.83,
    "sol_weight_steer": 2.73,
    "sol_weight_wheel": 2.50,
    "sol_weight_link": 3.59,
    "sol_weight_night": 1.62,
    "kit_weight_gone": 4.03,
    "kit_weight_alright": 1.42,
    "kit_weight_off": 1.86,
    "kit_weight_over": 1.72,
    "mara_before_mic": 2.74,
    "mara_before_galley": 2.60,
    "mara_before_wrong": 3.29,
    "mara_before_asking": 2.39,
    "mara_before_times": 3.48,
    "mara_before_count": 3.11,
    "mara_before_outside": 3.39,
    "mara_before_nothing": 2.59,
    "mara_before_half": 3.03,
    "sol_before_plot": 2.84,
    "sol_before_open": 2.62,
    "sol_before_toast": 3.35,
    "sol_before_nine": 2.20,
    "sol_before_know": 2.82,
    "sol_before_aboard": 2.81,
    "sol_before_too": 1.52,
    "sol_before_stay": 2.73,
    "sol_before_breath": 2.85,
    "sol_before_piece": 2.57,
    "mara_chair_listen": 3.95,
    "mara_chair_inside": 3.45,
    "mara_chair_phone": 3.75,
    "mara_chair_aisle": 3.85,
    "mara_chair_name": 3.95,
    "mara_chair_rope": 4.05,
    "sol_safe": 3.8,
    "sol_dock": 3.35,
    "kit_signal_wave": 1.90,
    "mara_signal_turn": 2.70,
    "kit_signal_which": 2.80,
    "mara_signal_home": 3.10,
    "kit_signal_letgo": 2.24,
    "mara_signal_hand": 2.72,
    "kit_signal_talking": 3.04,
    "mara_signal_answer": 2.86,
    "mara_signal_nell": 1.67,
    "sol_signal_wave": 2.78,
    "mara_signal_did": 1.36,
    "sol_signal_again": 2.93,
    "sol_signal_warn": 3.11,
    "sol_signal_scared": 2.48,
}


def debrief(index: int, choice: int, *, nine: bool = False) -> tuple[str, ...]:
    if index == 0:
        return ("sol_safe", "mara_chair_seat")
    if index == 1:
        return ("sol_watch_dog",) if choice == 0 else ("mara_chair_note",)
    if index == FRACTURE:
        private = (
            (
                "mara_before_wrong",
                "sol_before_nine",
                "mara_before_asking",
                "mara_before_times",
                "sol_before_know",
            )
            if nine
            else ("mara_before_count", "sol_before_aboard", "mara_before_outside", "sol_before_too")
        )
        if choice:
            return (*private, "sol_before_piece", "mara_before_half")
        return (*private, "sol_before_stay", "mara_before_nothing", "sol_before_breath")
    if index == LAST_LIGHT:
        return (
            "sol_weight_wheel" if choice else "sol_weight_steer",
            "mara_weight_habit",
            "sol_weight_link",
            "mara_weight_yes",
            "mara_weight_bunk",
            "sol_weight_night",
            "mara_weight_having",
        )
    return ("sol_dock", "mara_chair_home")


def closing_lines(g: Watch) -> tuple[str, ...]:
    """Carry Mara's response into the conversation without changing Sol's assignment."""
    ending = debrief(g.index, g.choice, nine=g.nine)
    if g.index == LAST_LIGHT:
        return ending + REUNIONS.get(g.ending, ())
    if not g.flight or g.index == FRACTURE:
        return ending
    if isinstance(g.flight, Convoy):
        reply: tuple[str, ...]
        if g.flight.missed:
            reply = ("sol_signal_warn" if g.answered else "sol_signal_scared",)
        else:
            reply = ("sol_signal_wave", "mara_signal_did") if g.answered else ("sol_signal_again",)
        return (ending[0], "mara_signal_nell", *reply, ending[1])
    if g.index == 0:
        if g.answered:
            return ("kit_signal_wave", "mara_signal_turn", *ending)
        return ("kit_signal_which", "mara_signal_home", *ending)
    if g.contact >= 18 * HZ:
        return ("kit_signal_talking", "mara_signal_answer", *ending)
    return ("kit_signal_letgo", "mara_signal_hand", *ending)


def bridge_profile(path: Path) -> tuple[list[int], dict[str, int]]:
    """Keep old star lists and ignore damaged handovers independently of ratings."""
    try:
        data = json.loads(path.read_text())
        ratings = data.get("stars") if isinstance(data, dict) else data
        if (
            isinstance(ratings, list)
            and len(ratings) <= len(WATCHES)
            and all(type(r) is int and 1 <= r <= 3 for r in ratings)
        ):
            relief = data.get("helm") if isinstance(data, dict) else None
            if len(ratings) == len(WATCHES) and isinstance(relief, dict):
                return ratings, {
                    k: v
                    for k, v in relief.items()
                    if k in ENDINGS and type(v) is int and v in (0, 1)
                }
            return ratings, {}
    except (OSError, ValueError, RecursionError):
        pass
    return [], {}


def records(path: Path) -> list[int]:
    """One star rating per cleared watch, always in route order."""
    return bridge_profile(path)[0]


class Chair:
    def __init__(self, app: "App"):
        self.app = app
        self.path = app.folder / "bridge.json"
        self.bests, self.helm = bridge_profile(self.path)
        self.game = Watch(min(len(self.bests), len(WATCHES) - 1))
        self.flights: dict[int | str, tuple[Game, bool] | None] = {}
        self.branch = ""
        self.standard: set[int] = set()
        self.cursor: Playback | None = None
        self.result_paused = False
        self.reply_at = 0
        self.rearm = False

    def open(self, index: int | None = None) -> None:
        self.app.audio.stop()
        if self.app.page == "title":
            self.flights.clear()
            self.branch = self.branches[0]
        self.cursor = None
        self.app.goto("chair", self.game.index if index is None else index)

    @property
    def branches(self) -> tuple[str, ...]:
        """Newest earned choice first. Standard always stops before the decision."""
        return (*reversed(self.app.progress.endings), "")

    def recording(self, index: int) -> tuple[Game, bool] | None:
        """Validate once per watch on each visit, including a missing recording."""
        if index == LAST_LIGHT:
            if not self.branch:
                return None
            if self.branch not in self.flights:
                flight = self.app.ending_flight(self.branch)
                self.flights[self.branch] = (flight, False) if flight else None
            return self.flights[self.branch]
        if index not in self.flights:
            self.flights[index] = self.app.watch_recording(index)
        return self.flights[index]

    def launch(self, index: int) -> None:
        saved = None if index in self.standard else self.recording(index)
        nine = index == FRACTURE and (saved[1] if saved else self.app.progress.answered)
        branch = self.branch if index == LAST_LIGHT else ""
        self.game = Watch(index, saved[0] if saved else None, nine=nine, ending=branch)
        flight = self.game.flight
        self.cursor = Playback(Replay.from_game(flight)) if flight else None
        self.reply_at = 0
        self.rearm = False
        if nine and self.app.settings.story and self.app.page == "chair":
            self.app.start_story("nine", "watch")
        else:
            self.start_watch()

    def start_watch(self) -> None:
        """Start the bridge clock after any opening conversation."""
        self.app.goto("watch")
        self.app.audio.start_bridge()

    def result_line(self) -> tuple[str | None, float]:
        """The portrait and caption share the voice cut even when sound is off."""
        elapsed = self.app.page_time
        if self.app.settings.story and self.game.stars:
            start = 0.0
            for name in closing_lines(self.game):
                end = start + REPLY_AFTER.get(name, LINE_TIME)
                if elapsed < end:
                    return name, elapsed - start
                start = end
        return None, 0.0

    def result_scene(self) -> tuple[str, float]:
        """Start the drive animation on the first line of the siblings' exchange."""
        g = self.game
        elapsed = self.app.page_time
        if g.ending and self.app.settings.story:
            # Accumulate in the same order as result_line to cut on the same frame.
            cut = 0.0
            for name in debrief(g.index, g.choice):
                cut += REPLY_AFTER[name]
            if elapsed >= cut:
                return g.ending, elapsed - cut
        return "", elapsed

    def transmission(self) -> tuple[str, str] | None:
        a, g = self.app, self.game
        if not a.settings.story:
            return None
        if a.page == "watch_result":
            name, _ = self.result_line()
            return SCRIPT[name] if name else None
        if a.page == "watch":
            if path := g.assignment:
                queued = g.contact > DECISION and g.choice == 0
                if not queued and g.tick < DECISION + round(REPLY_AFTER[path.command] * HZ):
                    return SCRIPT[path.command]
                # A queued call needs both the order and a working radio.
                reply = max(self.reply_at, g.contact + 3 * HZ) if queued else self.reply_at
                if self.reply_at and reply <= g.tick < reply + LINE_TIME * HZ:
                    return SCRIPT[path.reply]
            for start, end, name in TRANSMISSIONS[g.index]:
                if name == "mara_back" and g.flight:
                    # Sol's order and reply own the intercom around the decision.
                    # Never cut one off, or start the reply halfway through a line.
                    free = (
                        g.contact + 3 * HZ <= DECISION
                        or (g.contact > DECISION and g.choice == 0)
                        or 41 * HZ <= g.contact <= 57 * HZ
                    )
                    if free and g.contact <= g.tick < g.contact + 3 * HZ:
                        return SCRIPT[name]
                    continue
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
        self.result_paused = False
        a.audio.stop()
        a.goto("watch_result")
        a.audio.cue("won" if g.stars else "fade", 640, 0.7)
        if not g.stars:
            return
        if g.index == len(self.bests):
            self.bests.append(0)
        self.bests[g.index] = max(self.bests[g.index], g.stars)
        if g.ending:
            self.helm[g.ending] = g.choice
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp = self.path.with_suffix(".tmp")
            data = {"stars": self.bests, "helm": self.helm} if self.helm else self.bests
            tmp.write_text(json.dumps(data))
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
        if a.page == "chair" and action in ("left", "right"):
            index = a.selection
            if index == LAST_LIGHT and index <= len(self.bests) and self.app.progress.endings:
                options = self.branches
                step = 1 if action == "right" else -1
                self.branch = options[(options.index(self.branch) + step) % len(options)]
                a.audio.ui()
            elif index <= len(self.bests) and self.recording(index):
                self.standard.symmetric_difference_update((index,))
                a.audio.ui()
            return True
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
                    end = DECISION + round(REPLY_AFTER[g.assignment.command] * HZ)
                    self.reply_at = max(g.tick, end)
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
            if self.cursor:
                self.cursor.seek(g.tick)
            if g.status == "decision":
                a.audio.pause(True)
                a.goto("assignment")
                return
            if g.status != "running":
                self._finish()
                return
            if g.missed != missed:
                a.audio.cue("hit", 640, 0.65)
            elif g.index == FRACTURE and g.tick in LOCKS and not g.answered:
                a.audio.cue("lock", 640, 0.65)
            elif g.scans and (scan := g.scan) and scan.first_shot and g.tick == scan.warning:
                a.audio.cue("lock", 640, 0.7)
            elif g.response and g.tick == g.response.start:
                a.audio.cue("ui", 640, 0.7)
            elif g.flight and g.index == 1 and g.tick == g.contact:
                a.audio.cue("unlock", 640, 0.32)
            elif g.active and g.tick == g.active.start * HZ:
                a.audio.cue("lock", 240 + 400 * g.active.circuit, 0.5)
