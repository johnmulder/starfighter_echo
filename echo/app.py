"""Session flow and fixed-step clocks, independent of display refresh."""

from pathlib import Path

import pygame as pg

from .controls import ACTIONS, KEYS, LEVELS, PAD, Controls, Settings
from .graphics import Canvas, S
from .replay import Playback, Replay
from .scene import Scene
from .sim import HZ, Game, Track
from .sound import Audio
from .ui import Interface

OPTIONS = (
    "Music",
    "Sound effects",
    "Camera shake",
    "Flashes",
    "Flight trails",
    "Reduced motion",
    "Remap controls",
    "Back",
)
TRANSITION = {"won": 0.75, "lost": 0.48}


class App:
    def __init__(self, folder: Path):
        self.settings_path = folder / "settings.json"
        self.best_path = folder / "split-gate.gz"
        self.settings = Settings.load(self.settings_path)
        self.controls = Controls(self.settings)
        self.audio = Audio()
        self.mix()
        self.canvas = Canvas()
        self.scene = Scene(self.canvas, self.settings)
        self.ui = Interface(self)
        self.running = True
        self.page = "title"
        self.page_time = 0.0
        self.idle = 0.0
        self.accumulator = 0.0
        self.selection = 0
        self.briefed = False
        self.parent = "title"
        self.binding = False
        self.pad_column = False
        self.problem = ""
        self.flight_no = 0
        self.game = Game()
        self.best = Replay.load(self.best_path)
        self.latest: Replay | None = None
        self.record = False
        self.playback: Playback | None = None
        self.playing = True
        self.solo = -1
        self.buttons: list[tuple[pg.Rect, int]] = []

    def mix(self) -> None:
        self.audio.mix(self.settings.music / 10, self.settings.effects / 10)

    @property
    def transitioning(self) -> bool:
        return self.page_time < TRANSITION.get(self.page, 0)

    def goto(self, page: str, index: int = 0) -> None:
        self.page = page
        self.selection = index
        self.page_time = self.idle = self.accumulator = 0
        self.buttons.clear()
        self.binding = False
        if page == "title":
            self.audio.stop()
            self.playback = None
            self.latest = None
            self.game = Game()
            self.flight_no = 0
            self.scene.reset()
        if page == "pause":
            self.audio.pause(True)
        elif page == "play":
            self.audio.pause(False)

    def launch(self, echoes: tuple[Track, ...] = ()) -> None:
        self.briefed = True
        self.playback = None
        self.latest = None
        self.flight_no += 1
        self.game = Game(echoes)
        self.scene.reset()
        self.goto("play")
        self.audio.start(self.game)

    def finish(self) -> None:
        # A quick relaunch while still holding Rewind must not end the new flight.
        rewind = ACTIONS.index("rewind")
        self.controls.held.discard(self.settings.keys[rewind])
        self.controls.held.discard(self.settings.pad[rewind])
        if self.game.outcome == "won":
            self.latest = Replay.from_game(self.game)
            self.record = self.best is None or self.latest.rank < self.best.rank
            if self.record:
                self.best = self.latest
                try:
                    self.best.save(self.best_path)
                except OSError:
                    self.problem = "Could not save the replay to disk."
            self.goto("won")
        else:
            self.goto("lost")
        if self.settings.reduced:
            self.page_time = 1

    def options(self) -> tuple[str, ...]:
        if self.page == "title":
            replay = ("Best replay",) if self.best else ()
            return ("Launch sortie", "How to play", *replay, "Settings", "Quit")
        if self.page == "brief":
            return ("Launch flight",)
        if self.page == "pause":
            return ("Resume", "Settings", "End sortie")
        if self.page == "end":
            return ("Keep flying", "End sortie")
        if self.page == "settings":
            return OPTIONS
        if self.page == "bindings":
            return (*(k.capitalize() for k in ACTIONS), "Restore defaults", "Back")
        if self.page == "lost":
            if len(self.game.echoes) == 3:
                return (
                    "Discard new flight",
                    "Replace echo 1",
                    "Replace echo 2",
                    "Replace echo 3",
                    "End sortie",
                )
            return ("Save echo & fly", "Discard & fly", "End sortie")
        if self.page == "won":
            return ("Review flight", "New sortie", "Main menu")
        return ()

    def advance(self, dt: float) -> None:
        self.page_time += dt
        self.idle += dt
        if self.page == "title" and self.best and self.idle > 15 and not self.settings.reduced:
            if not self.playback or self.playback.game.outcome == "won":
                self.playback = Playback(self.best)
            self.accumulator += dt * HZ
            self.playback.seek(self.playback.game.tick + int(self.accumulator))
            self.accumulator %= 1
        elif self.page == "review" and self.playback:
            pb = self.playback
            dx = int(self.controls.down("right")) - self.controls.down("left")
            if self.playing or dx:
                self.accumulator += dt * HZ * (6 if dx else 1)
                pb.seek(pb.game.tick + (dx or 1) * int(self.accumulator))
                self.accumulator %= 1
                if pb.game.tick == pb.replay.duration:
                    self.playing = False
        elif self.page == "play":
            self.accumulator += dt * HZ
            controls = self.controls.flight()
            while self.accumulator >= 1:
                self.accumulator -= 1
                self.game.step(controls)
                self.scene.update(self.game)
                self.audio.step(self.game)
                if self.game.outcome != "flying":
                    self.finish()
                    break

    def event(self, e: pg.event.Event) -> None:
        if e.type == pg.QUIT:
            self.running = False
            return
        if e.type in (pg.WINDOWFOCUSLOST, pg.JOYDEVICEREMOVED):
            if self.page == "play":
                self.goto("pause")
            self.binding = False
        code = self.controls.event(e)
        if e.type in (pg.MOUSEMOTION, pg.MOUSEBUTTONDOWN) and not self.binding:
            self.pointer(e)
        if code is None:
            return
        self.idle = 0
        if self.page == "title":
            self.playback = None
        if self.binding:
            if code == pg.K_ESCAPE or (self.pad_column and isinstance(code, int)):
                self.binding = False
            elif isinstance(code, str) == self.pad_column:
                self.settings.bind(self.selection, code)
                self.binding = False
                self.save_settings()
                self.audio.ui()
            return
        action = self.controls.action(code)
        if self.page != "play" and not action:
            if code in (pg.K_RETURN, pg.K_KP_ENTER):
                action = "fire"
            elif code == pg.K_ESCAPE:
                action = "pause"
        if action:
            self.handle(action)

    def pointer(self, e: pg.event.Event) -> None:
        if e.type == pg.MOUSEMOTION and e.rel == (0, 0):
            return
        if self.page == "title":
            self.playback = None
            self.idle = 0
        x, y = e.pos
        if (
            e.type == pg.MOUSEBUTTONDOWN
            and e.button == 1
            and self.page == "review"
            and self.playback
        ):
            if y > 644 * S:
                pb = self.playback
                pb.seek(round((x / S - 48) / 1184 * pb.replay.duration))
                self.playing = False
            else:
                self.handle("fire")
            return
        for rect, i in self.buttons:
            if rect.collidepoint(x, y):
                if self.selection != i:
                    self.selection = i
                    self.audio.ui()
                if self.page == "bindings":
                    self.pad_column = x > 804 * S
                if e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
                    if self.page == "settings" and i < len(LEVELS):
                        self.adjust(-1 if x < 848 * S else 1)
                    else:
                        self.handle("fire")
                break

    def handle(self, action: str) -> None:
        if self.page == "play":
            if action == "pause":
                self.goto("pause")
            return
        if self.page == "review":
            self.review_action(action)
            return
        if self.transitioning:
            self.page_time = 1
            if self.page == "won" or len(self.game.echoes) == 3:
                return
        if action == "pause":
            self.back()
        elif action in ("up", "down"):
            self.selection = (self.selection + (1 if action == "down" else -1)) % len(
                self.options()
            )
            self.audio.ui()
        elif action in ("left", "right"):
            if self.page == "settings":
                self.adjust(1 if action == "right" else -1)
            elif self.page == "bindings":
                self.pad_column = not self.pad_column
                self.audio.ui()
        elif action == "fire":
            self.audio.ui()
            self.activate(self.options()[self.selection])

    def back(self) -> None:
        if self.page in ("brief", "won"):
            self.goto("title")
        elif self.page == "pause":
            self.goto("play")
        elif self.page == "lost":
            self.parent = "lost"
            self.goto("end")
        elif self.page == "end":
            self.goto(self.parent)
            self.page_time = 1
        elif self.page == "bindings":
            self.goto("settings", 6)
        elif self.page == "settings":
            page = self.parent
            self.goto(page)
            self.selection = self.options().index("Settings")
        elif self.page == "title":
            self.selection = len(self.options()) - 1

    def activate(self, choice: str) -> None:
        if (choice == "Launch sortie" and not self.briefed) or choice == "How to play":
            self.goto("brief")
        elif choice in ("Launch flight", "Launch sortie", "New sortie"):
            self.flight_no = 0
            self.launch()
        elif choice == "Settings":
            self.parent = self.page
            self.goto("settings")
        elif choice == "Remap controls":
            self.pad_column = self.controls.pad
            self.goto("bindings")
        elif choice == "Restore defaults":
            self.settings.keys = KEYS.copy()
            self.settings.pad = PAD.copy()
            self.save_settings()
        elif choice in ("Back", "Keep flying", "Resume"):
            self.back()
        elif choice == "End sortie" and self.page != "end":
            self.parent = self.page
            self.goto("end")
        elif choice in ("Main menu", "End sortie"):
            self.goto("title")
        elif choice == "Quit":
            self.running = False
        elif choice in ("Review flight", "Best replay"):
            replay = self.latest if self.page == "won" else self.best
            assert replay
            self.parent = self.page
            self.playback = Playback(replay)
            self.solo = -1
            self.playing = True
            self.scene.reset()
            self.goto("review")
        elif self.page == "bindings":
            self.binding = True
        elif self.page == "settings":
            self.adjust(1)
        elif self.page == "lost":
            echoes = list(self.game.echoes)
            if choice == "Save echo & fly":
                echoes.append(self.game.track)
            elif choice.startswith("Replace"):
                echoes[self.selection - 1] = self.game.track
            self.launch(tuple(echoes))

    def save_settings(self) -> None:
        try:
            self.settings.save(self.settings_path)
        except OSError:
            self.problem = "Could not save settings to disk."

    def adjust(self, amount: int) -> None:
        if self.selection == len(LEVELS):
            self.settings.reduced = not self.settings.reduced
        elif self.selection < len(LEVELS):
            key = LEVELS[self.selection]
            val = getattr(self.settings, key)
            setattr(self.settings, key, max(0, min(10, val + amount)))
            self.mix()
        else:
            return
        self.save_settings()
        self.audio.ui()

    def review_action(self, action: str) -> None:
        pb = self.playback
        assert pb
        if action == "pause":
            self.goto(self.parent)
            self.page_time = 1
        elif action == "fire":
            if pb.game.tick == pb.replay.duration:
                pb.seek(0)
            self.playing = not self.playing
        elif action in ("left", "right"):
            pb.seek(pb.game.tick + (1 if action == "right" else -1) * HZ // 4)
            self.playing = False
        elif action in ("up", "down"):
            size = len(pb.replay.echoes) + 2
            self.solo = (self.solo + 1 + (1 if action == "down" else -1)) % size - 1

    def draw(self) -> pg.Surface:
        self.buttons.clear()
        self.ui.draw()
        return self.canvas.screen
