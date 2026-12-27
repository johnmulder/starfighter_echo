"""Launch rematches with prepared or custom wings and review their results."""

from pathlib import Path
from typing import TYPE_CHECKING

from . import compare, elite_art
from .analysis import _cause
from .campaign import ASSISTS, DIFFICULTIES, MISSIONS, next_plan
from .challenges import ELITE
from .elite import SQUADS, Elite
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE
from .replay import Replay
from .sim import HZ, SEED, Track, sustained_relay
from .training import prepared

if TYPE_CHECKING:
    from .app import App
    from .ui import Interface

UNITS = {"carrier": "Shield", "layer": "Mines", "interceptor": "Pincer"}
BRIEFINGS = (
    "Take the right relay. After the link, shoot down the mine layer.",
    "Watch the mine at 14 s. Cross right during the long light.",
    "Fire down the center. Dodge vertically when the pair locks on.",
    "Fire center for 2 s, then fly right. Draw the trackers away.",
    "Avoid the red lanes. Take the right relay before 16 s.",
)


class EliteDeck:
    def __init__(self, app: "App"):
        self.app = app
        self.mission = 0
        self.custom = False
        self.bests: dict[tuple[int, int], Replay | None] = {}
        self.practice_wins: list[Replay] = []
        self.record = False

    @property
    def level(self) -> int:
        return self.app.challenges.difficulty

    def path(self, mission: int, difficulty: int) -> Path:
        return self.app.folder / "elite" / f"boss-{mission + 1}-{difficulty}.gz"

    def best(self, mission: int) -> Replay | None:
        key = mission, self.level
        if key not in self.bests:
            replay = Replay.load(self.path(*key))
            if replay and (
                not replay.elite
                or replay.seed != SEED
                or replay.legacy
                or (replay.mission, replay.difficulty) != key
            ):
                replay = None
            self.bests[key] = replay
        return self.bests[key]

    def open(self) -> None:
        a = self.app
        a.audio.stop()
        a.scene.reset()
        a.set_reference(None)
        a.flight_no = 0
        a.goto("elite", self.mission)

    def launch(self, echoes: tuple[Track, ...] | None = None) -> None:
        a = self.app
        if echoes is None:
            a.flight_no = 0
            echoes = () if self.custom else prepared(self.mission, self.level)
        a.flight_no += 1
        a.game = Elite(echoes, mission=self.mission, difficulty=self.level)
        a.set_reference(self.best(self.mission))
        a.scene.reset()
        a.goto("play")
        a.audio.start(a.game)

    def finish(self, g: Elite) -> None:
        a = self.app
        self.record = False
        if g.outcome == "won":
            new = Replay.from_game(g)
            old = self.best(g.mission)
            path = self.path(g.mission, g.difficulty)
            self.record = not old or new.rank < old.rank
            if self.record:
                self.bests[g.mission, g.difficulty] = new
            try:
                if self.record:
                    new.save(path)
                if old:
                    first, other = (new, old) if self.record else (old, new)
                    compare.remember(path, first, other)
            except OSError:
                a.problem = "Could not save an Elite replay to disk."
        a.goto("elite_result")

    def options(self) -> tuple[str, ...]:
        a = self.app
        if a.page == "elite":
            return (*(mission.name for mission in MISSIONS), "Back")
        g = a.game
        if g.outcome == "won":
            advance = ("Next encounter",) if self.mission + 1 < len(MISSIONS) else ()
            return (*advance, "Review flight", "Retry flight", "Elite briefing")
        if len(g.echoes) == 3:
            return (
                "Discard new flight",
                "Replace echo 1",
                "Replace echo 2",
                "Replace echo 3",
                "Reset formation",
                "Elite briefing",
            )
        save = ("Save echo & fly", "Discard & fly")
        if g.outcome != "rewind" and g.echoes and not sustained_relay(g.track):
            save = save[::-1]
        return (*save, "Reset formation", "Elite briefing")

    def activate(self, choice: str) -> None:
        a = self.app
        if a.page == "elite":
            if choice == "Back":
                a.challenges.hub(ELITE)
            else:
                self.mission = a.selection
                self.launch()
        elif choice == "Elite briefing":
            self.open()
        elif choice == "Next encounter":
            self.mission += 1
            self.open()
        elif choice == "Reset formation":
            self.launch()
        elif choice == "Review flight":
            a.open_replay(Replay.from_game(a.game))
        else:
            self.launch(a.next_echoes(choice))

    def handle(self, action: str) -> bool:
        a = self.app
        if action == "pause":
            if a.page == "elite":
                a.challenges.hub(ELITE)
            else:
                self.open()
        elif action == "rewind" and a.page == "elite_result":
            a.open_replay(Replay.capture(a.game), instant=a.game.outcome != "won")
        elif a.page != "elite" or a.selection >= len(MISSIONS):
            return False
        elif action in ("left", "right"):
            a.challenges.difficulty = (self.level + (1 if action == "right" else -1)) % 3
            a.audio.ui()
        elif action == "focus":
            self.custom = not self.custom
            a.audio.ui()
        elif action == "rewind":
            if best := self.best(a.selection):
                a.open_replay(best)
        else:
            return False
        return True

    def draw(self, ui: "Interface") -> None:
        a, c = self.app, ui.c
        if a.page == "elite_result":
            self.result(ui)
            return
        t = 2.0 if a.settings.reduced else a.page_time
        back = a.selection == len(MISSIONS)
        m = self.mission if back else a.selection
        boss, squad = MISSIONS[m], SQUADS[m]
        best = self.best(m)
        a.scene.background(t, mission=m)
        c.shade(183)
        c.shade(125, DARK, 0, 0, 490, 720)
        c.heading("CHALLENGES   /   REMATCHES", "ELITE ENCOUNTERS", 76, 57)
        c.mono("BEST CLEAR", 1202, 64, DIM, 14, "right")
        c.text(
            f"{best.duration / HZ:.2f} s" if best else "—", 1203, 105, 30, GOLD, "display", "right"
        )
        c.line((76, 150), (1204, 150), LINE)
        ui.menu(76, 197, 387, 52)
        c.line((76, 497), (456, 497), LINE)
        c.mono(DIFFICULTIES[self.level].upper(), 80, 527, GOLD, 16)
        c.text(ASSISTS[self.level], 453, 527, 17, WHITE, align="right")
        formation = "Record your own" if self.custom else ("Both wings" if m == 2 else "Left wing")
        c.mono("ECHOES", 80, 565, TEAL, 16)
        c.text(formation, 453, 565, 18, WHITE, align="right")
        c.text("Unlimited rewinds   /   60 s to destroy the core", 80, 604, 17, DIM)
        c.img(elite_art.preview(m, t, 660, 235), 870, 284)
        c.box(540, 166, 660, 236, LINE, 1)
        c.stripes(541, 436, ORANGE)
        c.text(squad.name.upper(), 573, 436, 24, WHITE, "display", max_w=615)
        c.text(squad.counter, 541, 471, 19, WHITE, max_w=660)
        phases = (squad.approach, squad.linked, squad.breach)
        for i, (name, wave) in enumerate(zip(("APPROACH", "LINK", "BREACH"), phases)):
            x = 541 + 223 * i
            c.mono(name, x, 514, TEAL, 14)
            if i < 2:
                c.line((x + 119, 514), (x + 195, 514), LINE, 2)
                c.poly([(x + 195, 509), (x + 203, 514), (x + 195, 519)], DIM)
            left = float(x)
            for kind in dict.fromkeys(unit.kind for unit in wave):
                if left > x:
                    left = c.text(" / ", left, 545, 17, DIM)
                left = c.text(UNITS[kind], left, 545, 18, elite_art.COLORS[kind])
        tip = BRIEFINGS[m]
        if self.custom:
            tip = (
                "Record the left switch. Fly right on the next pass."
                if m == 1
                else boss.steps[0][1]
            )
        c.text(tip, 541, 595, 19, GOLD, max_w=660)
        c.line((76, 631), (1205, 631), LINE)
        x_end = c.key(ui.key("up") + " / " + ui.key("down"), 76, 664, "Boss")
        if not back:
            x_end = c.key(ui.key("left") + " / " + ui.key("right"), x_end, 664, "Difficulty")
            x_end = c.key(ui.key("focus"), x_end, 664, "Formation")
            if best:
                x_end = c.key(ui.key("rewind"), x_end, 664, "Best replay")
        x_end = c.key(ui.key("fire"), x_end, 664, "Select" if back else "Launch")
        c.key(ui.key("pause"), x_end, 664, "Back")

    def result(self, ui: "Interface") -> None:
        a, c, g = self.app, ui.c, self.app.game
        assert isinstance(g, Elite)
        won = g.outcome == "won"
        if won:
            a.scene.aftermath(g, a.page_time)
        else:
            a.scene.flight(g)
        c.shade(222)
        name = MISSIONS[g.mission].name.upper()
        c.heading(
            f"ELITE   /   {name}   /   {DIFFICULTIES[g.difficulty].upper()}",
            "BOSS DOWN" if won else _cause(g)[0].upper(),
            78,
            64,
        )
        c.mono(
            f"FLIGHT  {a.flight_no:02}    /    {g.tick / HZ:.2f} s    /    {g.phase.upper()}",
            80,
            171,
            TEAL,
            15,
        )
        c.line((78, 204), (611, 204), LINE)
        if won:
            c.text(
                "Personal best" if self.record else "Encounter cleared",
                80,
                249,
                26,
                GOLD,
                "display",
            )
            c.text(
                f"Squadron kills   {sum(s.kills for s in g.stats)}     /     Echoes   {len(g.echoes)}",
                80,
                289,
                19,
            )
            c.mono("ENCOUNTER CLOCK", 694, 109, TEAL, 15)
            best = self.best(g.mission)
            assert best
            for i, (label, tick) in enumerate(
                (
                    ("Relays linked", g.opened),
                    ("Armor breached", g.breached),
                    ("Core destroyed", g.tick),
                    ("Personal best", best.duration),
                )
            ):
                if tick is None:
                    continue
                y = 185 + i * 92
                col = GOLD if i == 3 else WHITE
                c.diamond(707, y, 9, col, 2)
                c.text(label, 737, y, 20, col)
                c.text(f"{tick / HZ:.2f} s", 1192, y, 27, col, "display", "right")
                c.line((697, y + 39), (1192, y + 39), LINE)
        else:
            choice = a.options()[a.selection]
            note = g.advice or _cause(g)[1]
            if choice == "Reset formation":
                lines = (
                    "Reset to the formation chosen in the briefing.",
                    "Your best recording stays saved.",
                )
            elif choice == "Elite briefing":
                lines = (
                    "Choose an encounter or change the difficulty.",
                    "Leaving clears the current formation.",
                )
            else:
                lines = next_plan(g, a.next_echoes(choice), None)
            for i, line in enumerate((note, *lines)):
                c.text(line, 80, 236 + i * 34, 19, GOLD if not i else WHITE, max_w=550)
            leaving = choice in ("Reset formation", "Elite briefing")
            label = "CURRENT FLIGHT" if leaving else "NEXT FLIGHT"
            c.mono(f"RECORDINGS   /   {label}", 688, 101, TEAL, 15)
            tracks = g.echoes if leaving else a.next_echoes(choice)
            for i in range(3):
                tr = tracks[i] if i < len(tracks) else None
                ui._track(tr, i + 1, 139 + 111 * i, tr is g.track)
            ui._track(g.track, 0, 489, False)
        ui.menu(76, 359, 391, 46)
        c.line((76, 631), (1205, 631), LINE)
        end = c.key(ui.key("fire"), 76, 664, "Select")
        end = c.key(ui.key("rewind"), end, 664, "Review flight")
        c.key(ui.key("pause"), end, 664, "Elite briefing")
