"""Review and practice flights without scoring or replacing App.game."""

from dataclasses import replace
from functools import cached_property
from typing import TYPE_CHECKING

from . import compare
from .campaign import best_file
from .controls import focus_aim
from .convoy import LIFETIME, Convoy
from .formation import Formation
from .moments import Moment
from .replay import Playback, Replay
from .sim import HZ, Game
from .survival import Survival
from .telemetry import Timeline
from .trials import Trial

if TYPE_CHECKING:
    from .app import App

SPEEDS = (1.0, 0.5, 0.25)
SPEED_LABELS = ("1x", "1/2x", "1/4x")
# The hit regions and the rendered scales share these field coordinates.
BAR = (48, 1232)
CHART = (177, 1228)
ROWS = (514, 550, 586)


class Tactics:
    def __init__(
        self, app: "App", pb: Playback, *, instant: bool = False, moment: Moment | None = None
    ):
        self.app = app
        self.pb = pb
        self.origin = app.page
        self.selection = app.selection
        self.moment = moment
        self.passed = False
        self.guidance = app.settings.hints
        self.speed = int(instant or moment is not None)
        self.instant = instant
        self.start = max(0, pb.replay.duration - 3 * HZ) if instant else 0
        self.tick = self.start
        self.duration = pb.replay.duration
        self.held = 0.0
        self.paths: Formation | None = None
        self.branch: Game | None = None
        self.take_page = "review"
        self.take_selection = 0
        self.candidates: list[tuple[Replay, str]] = []
        self.left = pb
        self.right: Playback | None = None
        self.index = 0
        self.message = ""
        self.previous_tick = 0
        self.previous_solo = -1
        app.solo = -1
        app.playing = not app.settings.reduced
        app.audio.stop()
        app.scene.reset()
        if moment:
            self.tick = moment.start
            pb.seek(self.tick)
            self.branch = pb.fork()
            app.playing = False
            app.controls.held.clear()
            app.goto("moment_ready")
        elif self.origin == "analysis":
            self.paths = Formation(
                app.analysis_echoes,
                app.game.mission,
                choice=app.analysis_choice,
                difficulty=app.game.difficulty,
            )
            # Lead with the relay handoff, or the start of a scouting flight.
            self.tick = min(
                (start for holds in self.paths.windows.values() for start, _, _ in holds),
                default=0,
            )
            if isinstance(app.game, Convoy) and app.game.last_hit:
                # Show the formation as the last raider to hit Kestrel arrived.
                self.tick = app.game.last_hit[0] - LIFETIME[app.game.difficulty]
            self.duration = self.paths.duration
            app.playing = False
            app.goto("paths")
        else:
            pb.seek(self.tick)
            app.goto("review")

    @cached_property
    def timeline(self) -> Timeline:
        return Timeline(self.pb)

    @property
    def percent(self) -> int:
        return int(self.app.flight_speed * SPEEDS[self.speed]) if self.moment else 100

    def options(self) -> tuple[str, ...]:
        page = self.app.page
        if self.moment and page != "takeover":
            return (
                *(("Resume",) if page == "take_pause" else ()),
                "Start practice" if page == "moment_ready" else "Retry moment",
                f"Speed  ·  {self.percent}%",
                "Guidance  ·  " + ("On" if self.guidance else "Off"),
                "Return to retry",
            )
        if page == "timeline":
            trial = isinstance(self.pb.game, Trial)
            won = self.pb.replay.outcome == "won"
            return (
                "Pause" if self.app.playing else "Play",
                f"Speed  ·  {SPEED_LABELS[self.speed]}",
                *(("Squadron paths",) if not trial else ()),
                *(("Compare clears",) if won and not trial else ()),
                *(("Last 3 seconds",) if not won else ()),
                "Take control",
            )
        if page == "take_pause":
            return ("Resume", "Retry takeover", "Return to replay")
        if page == "take_result":
            assert self.branch
            can_compare = self.branch.outcome == "won" and not isinstance(self.branch, Trial)
            extra = ("Compare clears",) if can_compare else ()
            return ("Retry takeover", *extra, "Return to replay")
        return ()

    def close(self) -> None:
        a = self.app
        a.playback = None
        a.tactics = None
        a.goto(self.origin, self.selection)
        a.page_time = 1

    def seek(self, tick: int) -> None:
        self.tick = min(self.duration, max(0, tick))
        if self.right:
            self.left.seek(self.tick)
            self.right.seek(self.tick)
        elif self.paths is None:
            self.pb.seek(self.tick)
        if self.tick == self.duration:
            self.app.playing = False

    def scrub(self, tick: int) -> None:
        self.app.playing = False
        self.app.accumulator = 0
        self.seek(tick)

    def toggle(self) -> None:
        if self.tick == self.duration:
            self.seek(self.start if self.app.page == "review" else 0)
        self.app.playing = not self.app.playing

    def advance(self, dt: float) -> None:
        a = self.app
        if a.page == "takeover":
            assert self.branch
            g = self.branch
            a.accumulator += dt * HZ * self.percent / 100
            controls = a.controls.flight()._replace(rewind=False)
            aim = self.moment is not None and a.settings.aim
            while a.accumulator >= 1 - 1e-9:
                a.accumulator -= 1
                g.step(focus_aim(g, controls) if aim else controls)
                a.scene.update(g)
                a.audio.step(g)
                if self.moment:
                    if (passed := self.moment.evaluate(g)) is not None:
                        self.passed = passed
                        a.audio.stop()
                        a.audio.cue("unlock" if passed else "fade", 640, 0.65)
                        a.goto("take_result")
                        break
                elif g.outcome != "flying":
                    if g.outcome == "won" and not isinstance(g, Trial):
                        # A v1 encounter can share v2 physics. Preserve the exact source version.
                        a.remember_practice(
                            replace(Replay.from_game(g), version=self.pb.replay.version)
                        )
                    a.goto("take_result")
                    break
            return
        if self.branch:
            return
        dx = 0 if a.page == "timeline" else int(a.controls.down("right")) - a.controls.down("left")
        # A tap means exactly one simulation tick, a hold accelerates the seek.
        if dx:
            self.held += dt
            if self.held < 0.18:
                return
        else:
            self.held = 0
            if not a.playing:
                return
        a.accumulator += dt * HZ * (6 if dx else SPEEDS[self.speed])
        steps = int(a.accumulator)
        a.accumulator -= steps
        if steps:
            self.seek(self.tick + (dx or 1) * steps)

    def interrupt(self) -> None:
        if self.app.page == "takeover":
            self.app.audio.pause(True)
            self.app.goto("take_pause")
        self.app.playing = False
        self.held = 0

    def takeover(self) -> None:
        a = self.app
        if not self.branch:
            self.take_page, self.take_selection = a.page, a.selection
        a.playing = False
        if a.page != "moment_ready":
            self.branch = self.pb.fork()
        assert self.branch
        self.passed = False
        self.message = ""
        a.scene.reset()
        a.audio.practice(self.branch)
        a.goto("takeover")

    def leave_practice(self) -> None:
        a = self.app
        a.audio.stop()
        a.scene.reset()
        self.branch = None
        self.message = ""
        if self.moment:
            a.controls.held.clear()
            self.close()
            return
        a.goto(self.take_page, self.take_selection)

    def compare_clears(self) -> None:
        a = self.app
        if isinstance(self.pb.game, Survival):
            self.message = "Survival records time, with no boss to clear."
            return
        practice = a.elite.practice_wins if self.pb.replay.elite else a.practice_wins
        if self.pb.replay.outcome == "won":
            self.left = self.pb
        elif self.branch and self.branch.outcome == "won":
            self.left = Playback(practice[0])
        else:
            self.message = "Clear this encounter to compare two wins."
            return
        source = self.left.replay
        self.candidates.clear()
        path = (
            a.elite.path(source.mission, source.difficulty)
            if source.elite
            else best_file(
                a.campaign_folder
                if self.origin in ("title", "campaign", "won", "lost", "analysis")
                else a.folder,
                source.mission,
                source.difficulty,
            )
        )
        choices = [(rep, "Practice") for rep in practice]
        if a.rival:
            choices.append((a.rival, "Prior best"))
        choices.extend((rep, "Saved clear") for rep in compare.alternatives(path, source))
        for rep, label in choices:
            if compare.compatible(source, rep) and all(
                compare.compatible(other, rep) for other, _ in self.candidates
            ):
                self.candidates.append((rep, label))
        if not self.candidates:
            self.message = (
                "Retry and win with a different route to compare."
                if self.branch
                else "Win with a different route using Take control."
            )
            return
        if self.branch:
            self.leave_practice()
        self.previous_tick = self.tick
        self.index = 0
        self.show_pair(0)
        a.goto("compare")
        a.playing = not a.settings.reduced

    def show_pair(self, tick: int) -> None:
        self.right = Playback(self.candidates[self.index][0])
        self.duration = max(self.left.replay.duration, self.right.replay.duration)
        self.seek(tick)

    def plot(self) -> None:
        g = self.pb.game
        self.previous_tick = self.tick
        self.paths = Formation(
            g.echoes,
            g.mission,
            pilot=self.timeline.track,
            choice="Elite recording" if self.pb.replay.elite else "",
            difficulty=g.difficulty,
            survival=isinstance(g, Survival),
            relay_hits=self.timeline.relay_hits,
        )
        self.duration = self.paths.duration
        self.previous_solo = self.app.solo
        self.app.solo = -1
        self.app.playing = False
        self.app.goto("paths")

    def back_to_chart(self) -> None:
        if self.origin == "analysis":
            self.close()
            return
        index = 2 if self.paths else 3
        if self.paths:
            self.app.solo = self.previous_solo
        self.left = self.pb
        self.paths = self.right = None
        self.duration = self.pb.replay.duration
        self.scrub(self.previous_tick)
        self.app.goto("timeline", index)

    def handle(self, action: str) -> None:
        a = self.app
        page = a.page
        delta = -1 if action in ("up", "left") else 1
        self.message = ""
        if page == "takeover":
            if action == "pause":
                self.interrupt()
            elif action == "rewind":
                self.takeover()
            return
        if page in ("timeline", "moment_ready", "take_pause", "take_result"):
            if action in ("up", "down"):
                a.selection = (a.selection + delta) % len(self.options())
            elif action == "fire" or (self.moment and action in ("left", "right")):
                choice = self.options()[a.selection]
                if choice.startswith("Speed"):
                    self.speed = (self.speed + delta) % len(SPEEDS)
                elif choice.startswith("Guidance"):
                    self.guidance = not self.guidance
                elif action != "fire":
                    return
                elif choice == "Resume":
                    self.resume()
                elif choice in ("Return to replay", "Return to retry"):
                    self.leave_practice()
                elif choice == "Compare clears":
                    self.compare_clears()
                elif choice == "Last 3 seconds":
                    self.speed = 1
                    self.scrub(self.duration - 3 * HZ)
                    a.playing = not a.settings.reduced
                    a.goto("review")
                elif choice in ("Start practice", "Retry moment"):
                    a.controls.held.clear()
                    self.takeover()
                elif choice in ("Take control", "Retry takeover"):
                    self.takeover()
                elif choice == "Squadron paths":
                    self.plot()
                else:
                    self.toggle()
            elif page == "timeline":
                if action in ("left", "right"):
                    self.scrub(self.timeline.jump(self.tick, delta))
                elif action in ("focus", "pause"):
                    a.goto("review")
                elif action == "rewind":
                    self.takeover()
            elif action == "pause":
                if page == "take_pause":
                    self.resume()
                else:
                    self.leave_practice()
            return
        if action == "pause":
            if page == "review":
                self.close()
            else:
                self.back_to_chart()
        elif action == "fire":
            self.toggle()
        elif action == "focus":
            if page == "review":
                a.playing = False
                a.goto("timeline")
            else:
                self.speed = (self.speed + 1) % len(SPEEDS)
        elif action == "rewind" and page == "review":
            self.takeover()
        elif action in ("left", "right"):
            self.held = 0
            self.scrub(self.tick + delta)
        elif action in ("up", "down"):
            if self.right:
                if len(self.candidates) > 1:
                    self.index = (self.index + delta) % len(self.candidates)
                    self.show_pair(self.tick)
            else:
                slots = (
                    self.paths.slots
                    if self.paths
                    else tuple(range(-1, len(self.pb.game.echoes) + 1))
                )
                a.solo = slots[(slots.index(a.solo) + delta) % len(slots)]

    def resume(self) -> None:
        if self.moment:
            # Menu navigation (including a speed change) is not steering input.
            self.app.controls.held.clear()
        self.app.audio.pause(False)
        self.app.goto("takeover")

    def pointer(self, x: float, y: float, click: bool, drag: bool) -> bool:
        """Seek on the common bar or snap to a nearby marker in a timeline row."""
        if self.branch:
            return self.app.page == "takeover"
        if not (click or drag):
            return False
        if self.app.page == "timeline":
            if 484 <= y <= 631 and CHART[0] - 12 <= x <= CHART[1] + 12:
                scale = self.duration / (CHART[1] - CHART[0])
                at = (x - CHART[0]) * scale
                near = [
                    m.tick
                    for m in self.timeline.marks
                    if abs(ROWS[m.lane] - y) < 17 and abs(m.tick - at) <= 8 * scale
                ]
                self.scrub(min(near, key=lambda t: abs(t - at)) if near else round(at))
                return True
            return False
        if 637 <= y < 675:
            self.scrub(round((x - BAR[0]) * self.duration / (BAR[1] - BAR[0])))
        elif click and y < 637:
            self.toggle()
        return True
