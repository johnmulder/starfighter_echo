"""A self-contained morning on Marigold, before the ferry casts off."""

from typing import TYPE_CHECKING

import pygame as pg

from .dialogue import DAWN_LINES
from .passage import Passage
from .sim import HZ

if TYPE_CHECKING:
    from .app import App

TITLE = "The Dawn Run"
ROOMS = ("galley", "window", "bridge")
BOARDING = (
    "mara_dawn_ticket",
    "kit_dawn_ticket",
    "mara_dawn_gave",
    "kit_dawn_coffee",
    "mara_dawn_cup",
    "kit_dawn_habit",
)
GALLEY = (
    "sol_dawn_hair",
    "kit_dawn_hair",
    "sol_dawn_soda",
    "kit_dawn_bottle",
    "sol_dawn_fresh",
)
HANDOVER = (
    ("sol_dawn_hands", "kit_dawn_now", "sol_dawn_coffee"),
    ("sol_dawn_seat", "kit_dawn_before", "sol_dawn_coat"),
)
GLARE = (
    "sol_dawn_glare",
    "kit_dawn_glare",
    "sol_dawn_signal",
    "mara_dawn_signal",
    "kit_dawn_lesson",
)
MANUAL = ("mara_dawn_beam", "kit_dawn_beam")
SHARED = ("mara_dawn_banks", "kit_dawn_banks", "mara_dawn_port")
LETTER = (
    "sol_dawn_bag",
    "kit_dawn_mail",
    "mara_dawn_signed",
    "kit_dawn_twice",
    "mara_dawn_twice",
)
BURN = ("kit_dawn_miss", "mara_dawn_miss", "kit_dawn_second", "mara_dawn_first")
KEEP = ("kit_dawn_once", "mara_dawn_once")
DEPARTURE = ("kit_dawn_wake", "mara_dawn_sleep")


class Dawn:
    """Read the latest ending at boarding. Leave the save and flight clock alone."""

    def __init__(self, app: "App"):
        self.app = app
        self.source = app.page
        ending = app.progress.endings[-1] if app.progress.endings else ""
        self.shared = ending == "keep"
        helm = app.chair.helm.get(ending)
        self.handover = HANDOVER[helm] if helm is not None else ()
        self.passage = Passage(self.shared)
        self.phase = "deck"
        self.room = ROOMS[0]
        self.lines: tuple[str, ...] = ()
        self.after = ""
        self.beat = 0
        self.elapsed = 0.0
        self.paused = False
        self.rearm = False
        self.pressed: set[str] = set()
        self.drawing = ""
        self.choice = 0
        self.met_sol = False

    def board(self) -> None:
        self.app.goto("dawn")
        self.app.audio.start_cabin()
        if self.app.settings.story:
            self.talk(BOARDING, "deck")

    @property
    def cue(self) -> str:
        return self.lines[self.beat]

    @property
    def inscription(self) -> str:
        p = self.app.progress
        losses, _, answered = p.memories.get(p.endings[-1], [p.deaths, p.rewinds, int(p.answered)])
        if self.drawing:
            if answered and losses < 4:
                return "Nell asks how old he was when he learned the signal. Nine. Same as her."
            if losses:
                return "His hand starts to shake. Nell takes it and guides his finger to her name."
            return "Nell finds her name on the letter. She tucks her drawing inside."
        if answered and losses < 4:
            return "In the margin, a tiny sketch of the porch light. Kit is nine again."
        if losses:
            return "Kit reads every name. His hand is steady by the time he reaches the last."
        return "Kit turns the page over. Someone’s drawn a cup of coffee on the back."

    @property
    def duration(self) -> float:
        """Leave space to read short lines and hear the last breath of each take."""
        line = DAWN_LINES[self.cue]
        sample = self.app.audio.voices.get(line)
        spoken = sample.get_length() if sample else len(line[1]) / 13
        gap = 0.84 if self.cue in ("kit_dawn_habit", "kit_dawn_second", "mara_dawn_sleep") else 0.38
        return max(1.4, len(line[1]) / 19, spoken + gap)

    def _enter(self, phase: str) -> None:
        self.phase = phase
        self.elapsed = 0.0
        self.app.audio.say(None)
        if phase == "letter":
            self.room = "window"

    def talk(self, lines: tuple[str, ...], after: str) -> None:
        self.lines = lines
        self.after = after
        self.phase = "talk"
        self._speak(0)

    def _speak(self, index: int) -> None:
        if index >= len(self.lines):
            self._enter(self.after)
            return
        self.beat = index
        self.elapsed = 0.0
        self.app.audio.say(DAWN_LINES[self.cue])

    def pause(self) -> None:
        self.paused = True
        self.pressed.clear()
        self.app.audio.pause(True)

    def _leave(self) -> None:
        a = self.app
        a.audio.stop()
        a.goto(self.source)
        a.selection = a.options().index(TITLE)

    def _visit(self) -> None:
        if self.room == "galley":
            self.met_sol = True
            invitation = () if self.drawing else ("sol_dawn_nell",)
            self.talk(GALLEY + self.handover + invitation, "deck")
        elif self.room == "window":
            self._enter("card")
        elif self.app.settings.story:
            self.talk(GLARE + (SHARED if self.shared else MANUAL), "passage")
        else:
            self._enter("passage")

    def handle(self, action: str) -> None:
        a = self.app
        if self.paused:
            if action == "focus":
                self._leave()
            elif action in ("fire", "pause"):
                self.paused = False
                self.rearm = self.passage.holding
                if not self.rearm:
                    a.audio.pause(False)
        elif action == "pause":
            self.pause()
        elif self.phase == "talk":
            if action == "focus":
                self._enter(self.after)
            elif action in ("right", "fire"):
                self._speak(self.beat + 1)
            elif action == "left" and self.beat:
                self._speak(self.beat - 1)
        elif self.phase == "deck":
            if action in ("left", "right", "up", "down"):
                offset = 1 if action in ("right", "down") else -1
                self.room = ROOMS[(ROOMS.index(self.room) + offset) % len(ROOMS)]
                self.elapsed = 0.0
                a.audio.ui()
            elif action == "fire":
                self._visit()
        elif self.phase == "card":
            if action in ("left", "right", "up", "down"):
                self.choice = 1 - self.choice
                a.audio.ui()
            elif action == "fire":
                self.drawing = ("race", "ride")[self.choice]
                self.talk((("kit_dawn_race", "kit_dawn_passenger")[self.choice],), "deck")
            elif action == "focus":
                self._enter("deck")
        elif self.phase == "passage":
            if self.passage.status == "running":
                # A tap can begin and end between two ticks on a busy frame.
                if action in ("left", "right", "fire"):
                    self.pressed.add(action)
            elif action in ("left", "right") and self.passage.status in ("ready", "retry"):
                self.passage.move(-1 if action == "left" else 1)
            elif action == "fire" and self.passage.status in ("ready", "retry", "next"):
                self.passage.start(left=a.controls.down("left"), right=a.controls.down("right"))
                a.accumulator = 0.0
                a.audio.ui()
        elif self.phase == "letter" and action == "fire":
            if a.settings.story:
                self.talk((KEEP if self.shared else BURN) + DEPARTURE, "done")
            else:
                self._enter("done")
        elif self.phase == "done" and action == "fire":
            self._leave()

    def advance(self, dt: float) -> None:
        a = self.app
        if self.paused:
            return
        controls = a.controls
        fire = controls.down("fire") or any(
            key in controls.held and not controls.action(key)
            for key in (pg.K_RETURN, pg.K_KP_ENTER)
        )
        if self.rearm:
            if not fire:
                return
            self.rearm = False
            a.audio.pause(False)
        self.elapsed += dt
        if self.phase == "talk" and self.elapsed >= self.duration:
            self._speak(self.beat + 1)
        elif self.phase == "passage":
            g = self.passage
            if g.status == "won" and self.elapsed >= 1.5:
                if a.settings.story:
                    self.talk(LETTER, "letter")
                else:
                    self._enter("letter")
            if g.status != "running":
                return
            a.accumulator += dt * HZ
            while a.accumulator >= 1 and g.status == "running":
                a.accumulator -= 1
                lamp, echo = g.lamp, g.echo_lamp
                g.step(
                    controls.down("left") or "left" in self.pressed,
                    controls.down("right") or "right" in self.pressed,
                    fire or "fire" in self.pressed,
                )
                self.pressed.clear()
                if g.lamp and not lamp:
                    a.audio.cue("relay" if g.holding else "ui", 910 if g.replaying else 640, 1)
                if g.echo_lamp and not echo:
                    a.audio.cue("relay", 245, 0.8)
                if g.status != "running":
                    self.elapsed = 0.0
                    a.audio.cue("warning" if g.status == "retry" else "unlock", 640, 0.46)
