"""Browse puzzles and keep the strongest verified solution for each one."""

from pathlib import Path
from typing import TYPE_CHECKING

import pygame as pg

from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas, px, tint
from .replay import Replay
from .sim import HZ, Track
from .trial_art import preview
from .trials import TRIALS, Trial

if TYPE_CHECKING:
    from .app import App
    from .ui import Interface

GROUPS = ("Synchronize", "Find the gap", "Make every shot count", "Sacrifice")
MEDALS = ("", "BRONZE", "SILVER", "GOLD")
METALS = (LINE, (234, 144, 92), (193, 215, 242), GOLD)


class TrialBoard:
    def __init__(self, app: "App"):
        self.app = app
        self.bests: dict[int, Trial] = {}
        self.loaded = False
        self.record = False
        self.hint = False
        self.index = 0

    def path(self, index: int) -> Path:
        return self.app.folder / "trials" / f"trial-{index + 1:02}.gz"

    def open(self) -> None:
        a = self.app
        if not self.loaded:
            for index in range(len(TRIALS)):
                clear = Replay.load_clear(self.path(index))
                if clear and isinstance(g := clear[1], Trial) and g.index == index:
                    self.bests[index] = g
            self.loaded = True
        a.audio.stop()
        a.set_reference(None)
        a.scene.reset()
        a.flight_no = 0
        self.hint = False
        a.goto("trials", self.index)

    def fly(self, index: int, echoes: tuple[Track, ...] = ()) -> None:
        a = self.app
        self.index = index
        self.hint = False
        a.flight_no += 1
        a.game = Trial(index, echoes)
        a.scene.reset()
        a.goto("play")
        a.audio.start(a.game)

    def finish(self, game: Trial) -> None:
        previous = self.bests.get(game.index)
        self.record = game.outcome == "won" and (not previous or game.rank < previous.rank)
        if self.record:
            self.bests[game.index] = game
            try:
                Replay.from_game(game).save(self.path(game.index))
            except OSError:
                self.app.problem = "Could not save this trial solution to disk."
        self.app.goto("trial_result")

    def options(self) -> tuple[str, ...]:
        if self.app.page == "trials":
            return tuple(spec.name for spec in TRIALS)
        g = self.app.game
        assert isinstance(g, Trial)
        if g.outcome == "won":
            advance = ("Next trial",) if self.index + 1 < len(TRIALS) else ()
            return (*advance, "Review flight", "Reset trial", "Trial board")
        if len(g.echoes) < g.spec.slots:
            retry: tuple[str, ...] = ("Save echo & fly", "Discard & fly")
        elif g.echoes:
            retry = ("Discard & fly", *(f"Replace echo {n + 1}" for n in range(len(g.echoes))))
        else:
            return ("Retry", "Trial board")
        reset = ("Reset trial",) if g.echoes else ()
        return (*retry, *reset, "Trial board")

    def activate(self, choice: str) -> None:
        a = self.app
        if a.page == "trials":
            self.fly(a.selection)
        elif choice == "Trial board":
            self.open()
        elif choice == "Next trial":
            self.index += 1
            self.open()
        elif choice == "Review flight":
            a.open_replay(Replay.from_game(a.game))
        elif choice == "Reset trial":
            a.flight_no = 0
            self.fly(self.index)
        else:
            self.fly(self.index, a.next_echoes(choice))

    def handle(self, action: str) -> bool:
        a = self.app
        board = a.page == "trials"
        moves = {"up": -3, "down": 3, "left": -1, "right": 1}
        if board and action in moves:
            a.selection = (a.selection + moves[action]) % len(TRIALS)
            self.hint = False
            a.audio.ui()
        elif action == "pause":
            if board:
                self.index = a.selection
                a.goto("title")
                a.selection = a.options().index("Echo Trials")
            else:
                self.open()
        elif action == "focus":
            self.hint = not self.hint
            a.audio.ui()
        elif action == "rewind":
            if not board:
                a.open_replay(Replay.capture(a.game), instant=a.game.outcome != "won")
            elif best := self.bests.get(a.selection):
                a.open_replay(Replay.from_game(best))
        else:
            return False
        return True

    def draw(self, ui: "Interface") -> None:
        a, c = self.app, ui.c
        board = a.page == "trials"
        index = a.selection if board else self.index
        spec = TRIALS[index]
        best = self.bests.get(index)
        a.scene.background(a.page_time)
        c.shade(210)
        if board:
            c.heading("TACTICAL PUZZLES", "ECHO TRIALS", 76, 60)
            gold = sum(g.medal == 3 for g in self.bests.values())
            c.mono(f"{len(self.bests)} / 12 CLEAR    {gold} GOLD", 605, 60, GOLD, 14, "right")
            self.grid(c)
        else:
            self.result(ui)
        c.stripes(666, 60, ORANGE)
        c.mono(f"TRIAL  {index + 1:02}   /   {GROUPS[index // 3].upper()}", 696, 60, TEAL, 14)
        c.text(spec.name.upper(), 666, 106, 36, WHITE, "display", max_w=538)
        c.img(preview(index, 540, 255), 935, 269)
        c.box(665, 141, 540, 256, LINE, 1)
        ammo = f"{spec.ammo} VOLLEYS PER SHIP" if spec.ammo else "UNLIMITED FIRE"
        slots = f"{spec.slots} ECHO SLOT" + ("" if spec.slots == 1 else "S")
        c.mono(f"{spec.limit / HZ:g} s    /    {slots}    /    {ammo}", 666, 420, TEAL, 14)
        c.text(spec.goal, 666, 455, 20, max_w=539)
        c.mono("SILVER FOR ONE   /   GOLD FOR BOTH", 666, 496, GOLD, 14)
        result = best if board else a.game
        for n, label in enumerate(spec.mastery):
            x: float = 666 + n * 273
            met = isinstance(result, Trial) and result.outcome == "won" and result.earned[n]
            c.diamond(x + 7, 527, 7, GOLD if met else DIM, 0 if met else 1)
            c.text(label, x + 23, 527, 18, max_w=240)
        c.line((666, 555), (1204, 555), LINE)
        if self.hint:
            c.text(spec.hint, 666, 586, 18, TEAL, max_w=540)
        elif best:
            c.mono(f"BEST   /   {MEDALS[best.medal]}", 666, 586, METALS[best.medal], 15)
            c.text(stats(best), 1204, 586, 17, WHITE, align="right")
        else:
            c.text("Clear for bronze. Retry as often as you like.", 666, 586, 18, DIM)
        c.line((76, 631), (1205, 631), LINE)
        x = c.key(ui.key("fire"), 76, 664, "Fly" if board else "Select")
        x = c.key(ui.key("focus"), x, 664, "Hide hint" if self.hint else "Hint")
        if not board or best:
            x = c.key(ui.key("rewind"), x, 664, "Best replay" if board else "Review flight")
        end = c.key(ui.key("pause"), x, 664, "Main menu" if board else "Trial board")
        windows = "   /   ".join(f"{w.start / HZ:g}–{w.end / HZ:g} s" for w in spec.waves)
        c.text(
            f"WAVES   {windows}", 1204, 664, 15, TEAL, "mono", "right", max_w=max(100, 1204 - end)
        )

    def grid(self, c: Canvas) -> None:
        for i, spec in enumerate(TRIALS):
            row, col = divmod(i, 3)
            x, y = 76 + col * 181, 192 + row * 117
            if not col:
                c.mono(f"0{row + 1}    {GROUPS[row].upper()}", x, y - 23, DIM, 14)
            selected = i == self.app.selection
            self.app.buttons.append((pg.Rect(px(x, y), px(171, 76)), i))
            c.box(x, y, 171, 76, ORANGE if selected else (14, 33, 48))
            c.line((x, y), (x + 170, y), ORANGE if selected else LINE, 2)
            c.mono(f"{i + 1:02}", x + 14, y + 21, DARK if selected else TEAL, 15)
            c.text(spec.name, x + 14, y + 51, 19, DARK if selected else WHITE, "display", max_w=143)
            if best := self.bests.get(i):
                for j in range(best.medal):
                    cx = x + 151 - 17 * j
                    c.diamond(cx, y + 21, 8, DARK)
                    c.diamond(cx, y + 21, 6, METALS[best.medal])

    def result(self, ui: "Interface") -> None:
        a, c, g = self.app, ui.c, self.app.game
        assert isinstance(g, Trial)
        won = g.outcome == "won"
        title = (
            MEDALS[g.medal]
            if won
            else {"rewind": "REWOUND", "hit": "HIT"}.get(g.outcome, "TIME UP")
        )
        c.heading(f"FLIGHT  {a.flight_no:02}   /   ECHO TRIALS", title, 76, 60)
        if won:
            for n in range(g.medal):
                x = 343 + n * 48
                color = METALS[g.medal]
                if not a.settings.reduced:
                    age = (a.page_time - 0.11 * n) / 0.32
                    if age < 0:
                        continue
                    if age < 1:
                        c.diamond(x, 104, 20 + age * 18, tint(color, 1 - age), 2)
                c.glow(x, 104, 48, tint(color, 0.5))
                c.diamond(x, 104, 20, color, 3)
                c.diamond(x, 104, 13, color)
            if self.record:
                c.mono("NEW BEST", 603, 105, GOLD, 14, "right")
        c.text(g.reason, 76, 168, 20, WHITE, max_w=530)
        c.text(stats(g), 76, 207, 18, TEAL)
        c.line((76, 241), (605, 241), LINE)
        ui.menu(75, 289, 391, 49)
        if not won and g.echoes:
            for j, track in enumerate(g.echoes):
                c.mono(
                    f"E{j + 1}   {track.duration / HZ:05.2f} s",
                    604,
                    289 + j * 49,
                    DIM,
                    13,
                    "right",
                )
        if not won:
            note = (
                "Save this recording to fly alongside it."
                if len(g.echoes) < g.spec.slots
                else (
                    "Slots full. Replace one recording or discard this flight."
                    if g.echoes
                    else "Solo trial. No recordings can be saved."
                )
            )
            c.text(note, 76, 587, 18, DIM, max_w=530)


def stats(g: Trial) -> str:
    echoes = "1 echo" if len(g.echoes) == 1 else f"{len(g.echoes)} echoes"
    shots = "1 volley" if g.volleys == 1 else f"{g.volleys} volleys"
    return f"{echoes}   /   {shots}   /   {g.tick / HZ:.2f} s"
