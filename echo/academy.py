"""Flight Academy navigation and training state. Training never awards campaign credit."""

from typing import TYPE_CHECKING

from .campaign import MISSIONS
from .drills import LESSONS, Drill
from .mastery import Rehearsal
from .reports import FEEDBACK, Report, load_report, report_paths
from .sim import HZ, Track
from .training import Demonstration, prepared

if TYPE_CHECKING:
    from .app import App

HUB = (*LESSONS, "Watch demonstration", "Practice simulator", "Playtests", "Back")
PAGES = (
    "academy",
    "lesson_result",
    "demo",
    "practice",
    "practice_clear",
    "playtests",
    "reports",
    "leave_test",
)
FORMATIONS = ("Prepared", "Empty", "Silent")


class Academy:
    def __init__(self, app: "App") -> None:
        self.app = app
        self.brief_mission: int | None = None
        self.drill: Drill | Rehearsal | None = None
        self.recording: Track | None = None
        self.demo: Demonstration | None = None
        self.practice = False
        self.encounter = 0
        self.difficulty = app.settings.difficulty
        self.formation = 0
        self.paths = report_paths(app.folder / "playtests")
        self.report_index = 0
        self.view: Report | None = None
        self.feedback = ""

    @property
    def training(self) -> bool:
        return self.practice or self.drill is not None

    def options(self) -> tuple[str, ...]:
        a = self.app
        if a.page == "academy":
            if a.report:
                return (*HUB[:-2], "End playtest", "Back")
            return HUB
        if a.page == "practice":
            return (*(m.name for m in MISSIONS), "Back")
        if a.page == "practice_clear":
            return ("Fly again", "Change encounter", "Flight Academy")
        if a.page == "lesson_result":
            assert self.drill
            if isinstance(self.drill, Rehearsal):
                repeat = ("Record again",) if self.drill.index > 1 else ()
                if self.drill.passed and not self.drill.recording:
                    return ("Flight plan", "Retry lesson", *repeat)
                advance = ("Save echo & fly",) if self.drill.passed else ()
                return (*advance, "Retry lesson", *repeat, "Flight plan")
            if self.drill.guided:
                if not self.drill.passed:
                    restart = ("Record again",) if self.drill.index == 2 else ()
                    return ("Retry lesson", *restart, "Flight plan")
                if self.drill.index == 1:
                    return ("Save echo & fly", "Record again", "Flight plan")
                return ("Flight plan", "Record again")
            next_step = ("Next lesson", "Save echo & link", "Practice Split Gate")[self.drill.index]
            return (*((next_step,) if self.drill.passed else ()), "Retry lesson", "Flight Academy")
        if a.page == "playtests":
            return ("Start guest session", "View reports", "Back")
        if a.page == "leave_test":
            return ("Keep testing", "Finish session")
        return ()

    def hub(self, index: int = 0) -> None:
        a = self.app
        if a.page in ("title", "brief"):
            self.brief_mission = a.mission if a.page == "brief" else None
        a.abandon()
        a.audio.stop()
        a.scene.reset()
        self.practice = False
        self.drill = None
        self.demo = None
        a.playback = None
        a.flight_no = 0
        a.goto("academy", index)

    def lesson(self, index: int, *, guided: bool = False) -> None:
        a = self.app
        echo = self.recording if index == 2 else None
        if guided and index == 2:
            echo = a.game.echoes[0] if a.game.echoes else a.game.track
        self._start(Drill(index, echo, guided=guided))

    def guide(self) -> None:
        if self.app.mission:
            self._start(Rehearsal(self.app.mission, self.app.settings.difficulty))
        else:
            self.lesson(1, guided=True)

    def _start(self, drill: Drill | Rehearsal) -> None:
        a = self.app
        a.log_activity("lesson")
        self.drill = drill
        a.game = drill.game
        a.flight_no = drill.index if isinstance(drill, Rehearsal) else 1
        a.set_reference(None)
        a.scene.reset()
        a.goto("play")
        a.audio.start(a.game)

    def finish_lesson(self) -> None:
        a = self.app
        drill = self.drill
        assert drill
        a.audio.stop()
        if drill.passed:
            a.audio.cue("unlock", 640, 0.65)
            if not drill.guided and drill.index not in a.settings.lessons:
                a.settings.lessons.append(drill.index)
                a.save_settings()
        else:
            a.audio.cue("fade", 640, 0.6)
        a.goto("lesson_result")

    def flight_plan(self) -> None:
        self.hub()
        self.back()

    def simulator(self) -> None:
        self.hub()
        self.app.goto("practice", self.encounter)

    def reset_practice(self) -> None:
        a = self.app
        a.abandon()
        self.practice = True
        self.drill = None
        a.flight_no = 0
        echoes = (
            ()
            if self.formation == 1
            else prepared(self.encounter, self.difficulty, silent=self.formation == 2)
        )
        a.launch(echoes)

    def reports(self, index: int = 0) -> None:
        self.paths = report_paths(self.app.folder / "playtests")
        self.app.goto("reports", 1)
        self.show_report(index)

    def show_report(self, index: int) -> None:
        self.report_index = index % len(self.paths) if self.paths else 0
        self.view = load_report(self.paths[self.report_index]) if self.paths else None

    def activate(self, choice: str) -> None:
        a = self.app
        if choice == "Back" or choice == "Keep testing":
            self.back()
        elif choice == "Flight Academy":
            self.hub(self.drill.index if self.drill else HUB.index("Practice simulator"))
        elif choice in LESSONS:
            self.lesson(LESSONS.index(choice))
        elif choice == "Next lesson":
            self.lesson(1)
        elif choice == "Save echo & link":
            self.recording = a.game.track
            self.lesson(2)
        elif choice == "Save echo & fly":
            if isinstance(self.drill, Rehearsal):
                g = a.game
                self._start(Rehearsal(g.mission, g.difficulty, (*g.echoes, g.track)))
            else:
                self.lesson(2, guided=True)
        elif choice == "Record again":
            self.guide()
        elif choice == "Flight plan":
            self.flight_plan()
        elif choice in ("Retry lesson", "Restart lesson"):
            assert self.drill
            if isinstance(self.drill, Rehearsal):
                g = a.game
                self._start(Rehearsal(g.mission, g.difficulty, g.echoes))
            else:
                self.lesson(self.drill.index, guided=self.drill.guided)
        elif choice == "Watch demonstration":
            a.log_activity("demo")
            self.demo = Demonstration(paused=a.settings.reduced)
            a.goto("demo")
        elif choice == "Practice Split Gate":
            self.encounter = self.formation = 0
            self.simulator()
        elif choice in ("Practice simulator", "Change encounter", "End practice"):
            self.simulator()
        elif choice in ("Fly again", "Reset practice"):
            self.reset_practice()
        elif choice == "Playtests":
            self.paths = report_paths(a.folder / "playtests")
            # A repeated confirm must not consent on the player's behalf.
            a.goto("playtests", 2)
        elif choice == "Start guest session":
            a.start_guest()
        elif choice == "End playtest":
            self.feedback = ""
            a.goto("leave_test")
        elif choice == "Finish session":
            try:
                if self.feedback and a.report:
                    a.report.answer(self.feedback)
            except OSError:
                a.end_guest()
                a.problem = "Could not save the optional answer."
            else:
                a.end_guest()
        elif choice == "View reports":
            self.reports()
        elif a.page == "practice":
            self.encounter = a.selection
            if self.encounter != 4 and self.formation == 2:
                self.formation = 0
            a.log_activity("practice")
            self.reset_practice()

    def back(self) -> None:
        a = self.app
        if a.page == "academy":
            if self.brief_mission is not None:
                a.select_mission(self.brief_mission)
                a.goto("brief")
            else:
                a.goto("title")
                a.selection = a.options().index("Flight Academy")
        elif a.page == "practice_clear":
            self.simulator()
        elif a.page == "reports":
            a.goto("playtests", 1)
        elif a.page == "leave_test":
            a.goto("title")
        elif a.page == "lesson_result" and self.drill:
            if self.drill.guided:
                self.flight_plan()
            else:
                self.hub(self.drill.index)
        else:
            item = {
                "demo": "Watch demonstration",
                "practice": "Practice simulator",
                "playtests": "Playtests",
            }
            self.hub(HUB.index(item[a.page]))

    def handle(self, action: str) -> bool:
        """Handle Academy controls and return False for actions left to App."""
        a = self.app
        delta = -1 if action in ("up", "left") else 1
        if action == "pause":
            self.back()
        elif a.page == "leave_test" and action in ("left", "right"):
            choices = tuple(FEEDBACK)
            self.feedback = choices[(choices.index(self.feedback) + delta) % len(choices)]
        elif a.page == "reports":
            if action == "fire":
                self.back()
            elif action in ("left", "right"):
                self.show_report(self.report_index + delta)
            elif action in ("up", "down"):
                a.selection = (a.selection + delta) % 3
        elif self.demo:
            if action == "fire":
                self.demo.toggle()
            elif action == "up":
                self.demo.paused = True
                flight = self.demo.clear if self.demo.game.echoes else self.demo.recording
                a.open_replay(flight.replay)
                assert a.tactics
                a.tactics.scrub(self.demo.game.tick)
                a.goto("timeline")
            elif action in ("left", "right"):
                self.demo.paused = True
                self.demo.seek(self.demo.tick + delta * 2 * HZ)
            elif action == "rewind":
                self.demo.seek(0)
            elif action == "focus":
                self.demo.next_cue()
        elif a.page == "practice" and action in ("left", "right", "focus"):
            if action == "focus":
                self.formation = (self.formation + 1) % (3 if a.selection == 4 else 2)
            else:
                self.difficulty = (self.difficulty + delta) % 3
        else:
            return False
        a.audio.ui()
        return True
