"""Session flow and fixed-step clocks, independent of display refresh."""

from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import pygame as pg

from . import blackout, chair, challenges, compare, dawn, hangar
from .academy import PAGES, Academy
from .analysis import Coach
from .campaign import ENDINGS, ESCORT, MEMORY_SCENES, MISSIONS, ROUTES, Progress, best_file, budget
from .controls import ACTIONS, KEYS, LEVELS, PAD, SPEEDS, Controls, Settings, focus_aim
from .convoy import CONVOY, Convoy
from .diagnostics import Diagnostics
from .dialogue import SCRIPT
from .elite import Elite
from .elite_deck import EliteDeck
from .graphics import ASSETS, Canvas, S
from .moments import Moment, diagnose
from .pilot import Award, Pilot
from .radio import Radio
from .replay import Playback, Replay
from .reports import Report
from .scene import Scene
from .sim import HZ, SEED, Game, Track
from .sound import Audio
from .story import CHAPTERS, Story
from .survival import Survival
from .tactics import Tactics
from .trial_board import TrialBoard
from .trials import Trial
from .ui import Interface

OPTIONS = (
    "Music",
    "Sound effects",
    "Voice",
    "Camera shake",
    "Flashes",
    "Flight trails",
    "Reduced motion",
    "Story scenes",
    "Auto fire",
    "Adaptive hints",
    "Remap controls",
    "Diagnostics",
    "Flight assists",
    "Back",
)
ASSIST_MENU = ("Flight speed", "Aim assist", "Adaptive pace", "High contrast", "Back")
CLIPS = {name: clip for clip, name in CHAPTERS.items()}
MEMORY_MISSIONS = {clip: mission for mission, clip in MEMORY_SCENES.items()}
MEMORY_MISSIONS.update(dict.fromkeys(ENDINGS, len(MISSIONS) - 1))
# Porch light keeps using the best in the gallery. Mara needs the latest clear.
AFTER_FLIGHT = {0: "home", **MEMORY_SCENES}
# Fracture has no automatic victory scene. The bridge still records the clear.
RECORDED_FLIGHTS = {**AFTER_FLIGHT, 3: "fracture"}
MISSION_NAMES = tuple(m.name for m in ROUTES)
TRANSITION = {"won": 0.75, "lost": 0.48}


class App:
    def __init__(self, folder: Path):
        self.owner = folder
        self.diagnostics = Diagnostics(folder / "diagnostics")
        self.guest: TemporaryDirectory[str] | None = None
        self.report: Report | None = None
        self.controls = Controls(Settings())
        self.audio = Audio()
        self.canvas = Canvas()
        self.load_profile(folder)

    def load_profile(self, folder: Path) -> None:
        """Keep the same window and input devices across isolated guest sessions."""
        self.folder = folder
        self.settings_path = folder / "settings.json"
        self.settings = Settings.load(self.settings_path)
        self.progress_path = folder / "campaign.json"
        self.progress = Progress.load(self.progress_path)
        self.mission = 0
        self.ending = ""
        self.best_path = best_file(self.campaign_folder, 0, self.settings.difficulty)
        self.sortie_losses = 0
        self.flight_speed = 100
        self.controls.held.clear()
        self.controls.settings = self.settings
        self.audio.stop()
        self.mix()
        self.scene = Scene(self.canvas, self.settings)
        self.pilot_path = folder / "pilot.json"
        self.pilot = Pilot.load(self.pilot_path)
        self.scene.livery = self.pilot.livery
        self.challenges = challenges.Challenges(self)
        self.elite = EliteDeck(self)
        self.award: Award | None = None
        self.unlocked = ""
        self.rival: Replay | None = None
        self.reference: Track | None = None
        self.story = Story()
        self.radio = Radio()
        self.coach = Coach()
        self.moment: Moment | None = None
        self.analysis_choice = ""
        self.decision_selection = 0
        self.analysis_echoes: tuple[Track, ...] = ()
        self.academy = Academy(self)
        self.trials = TrialBoard(self)
        self.chair = chair.Chair(self)
        self.logging_flight = False
        self._shock_remaining = 0.0
        self._nine_flight: Game | None = None
        self.seen: set[str] = set()
        self.ui = Interface(self)
        self.running = True
        self.page = "title"
        self.dawn = dawn.Dawn(self)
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
        self.captain_log = False
        self.game = Game()
        self.best = self.load_best()
        if not self.progress.cleared:
            legacy = self.best
            if not legacy and (self.settings.difficulty != 1 or self.settings.assisted):
                legacy = Replay.load(best_file(folder, 0, 1))
            if legacy and not legacy.elite and legacy.mission == 0:
                self.progress.cleared = 1
        self.latest: Replay | None = None
        self.pending_echoes: tuple[Track, ...] = ()
        self.first_clear = False
        self.record = False
        self.playback: Playback | None = None
        self.tactics: Tactics | None = None
        self.practice_wins: list[Replay] = []
        self.playing = True
        self.solo = -1
        self.buttons: list[tuple[pg.Rect, int]] = []

    def start_guest(self) -> None:
        if self.guest:
            return
        try:
            self.guest = TemporaryDirectory()
            self.report = Report(self.owner / "playtests")
        except OSError:
            if self.guest:
                self.guest.cleanup()
                self.guest = None
            self.problem = "Could not create a local playtest. Check folder permissions."
            return
        self.diagnostics.stop()
        self.load_profile(Path(self.guest.name))

    def end_guest(self) -> None:
        if self.guest:
            self.abandon()
            self.guest.cleanup()
            self.guest = None
            self.report = None
            self.load_profile(self.owner)
            self.academy.reports()

    def log_activity(self, activity: str) -> None:
        if not self.report:
            return
        try:
            if activity == "launch":
                self.report.launch(
                    self.game,
                    self.academy.practice,
                    assisted=self.settings.assisted and not self.academy.practice,
                )
                self.logging_flight = True
            elif activity == "finish":
                if self.logging_flight:
                    self.logging_flight = False
                    hinted = self.game.outcome != "flying" and bool(self.advice)
                    self.report.finish(self.game, self.academy.practice, hinted=hinted)
            else:
                self.report.academy(activity)
        except OSError:
            self.problem = "Could not save playtest data. This report may be incomplete."

    def abandon(self) -> None:
        self._nine_flight = None
        if self.logging_flight:
            self.log_activity("finish")

    @property
    def advice(self) -> str:
        if self.settings.hints and self.rewinds_left != 0:
            return self.coach.hint(self.game)
        return ""

    def load_best(self) -> Replay | None:
        best = Replay.load(self.best_path)
        if (
            best
            and not best.elite
            and best.mission == self.mission
            and best.difficulty == self.settings.difficulty
        ):
            return best
        return None

    def save_pilot(self, before: tuple[bool, ...] = ()) -> None:
        self.unlocked = next(
            (
                name
                for name, was, now in zip(hangar.NAMES, before, self.pilot.unlocked)
                if now and not was
            ),
            "",
        )
        try:
            self.pilot.save(self.pilot_path)
        except OSError:
            self.problem = "Could not save the pilot record."

    def set_reference(self, replay: Replay | None, track: Track | None = None) -> None:
        """Set a personal-best ghost without using an echo slot."""
        if replay is not self.rival:
            self.rival = replay
            self.reference = None
        if not self.pilot.ghost:
            self.reference = None
        elif replay and self.reference is None:
            self.reference = track or Playback(replay).seek(replay.duration).track

    @property
    def campaign_folder(self) -> Path:
        return self.folder / "assisted" if self.settings.assisted else self.folder

    @property
    def campaign_flight(self) -> bool:
        return (
            not self.academy.training
            and not self.challenges.mode
            and not isinstance(self.game, (Elite, Trial))
        )

    @property
    def next_speed(self) -> int:
        if not self.settings.adaptive:
            return self.settings.speed
        return max(SPEEDS[0], self.settings.speed - 20 * (self.sortie_losses // 2))

    def select_mission(self, index: int) -> None:
        self.mission = index
        path = best_file(self.campaign_folder, index, self.settings.difficulty)
        if path != self.best_path:
            self.best_path = path
            self.best = self.load_best()

    @property
    def rewinds_left(self) -> int | None:
        if self.academy.training or self.challenges.mode or isinstance(self.game, (Elite, Trial)):
            return None
        total = budget(self.mission, self.settings.difficulty)
        return None if total is None else total - max(0, self.flight_no - 1)

    def save_progress(self) -> None:
        try:
            self.progress.save(self.progress_path)
        except OSError:
            self.problem = "Could not save campaign progress."

    def begin(self, index: int) -> None:
        if index > self.progress.available:
            return
        self.select_mission(index)
        self.ending = ""
        self.flight_no = 0
        if self.settings.story:
            self.start_story(ROUTES[index].clip, "brief")
        else:
            self.goto("brief")

    def mix(self) -> None:
        self.audio.mix(
            self.settings.music / 10, self.settings.effects / 10, self.settings.voice / 10
        )

    @property
    def transitioning(self) -> bool:
        return self.page_time < TRANSITION.get(self.page, 0)

    def goto(self, page: str, index: int = 0) -> None:
        if self.page == "lost":
            self.audio.say(None)
        self.page = page
        self.selection = index
        self.page_time = self.idle = self.accumulator = 0
        self.buttons.clear()
        self.binding = False
        if page == "title":
            self.set_reference(None)
            self.select_mission(0)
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
        self.moment = None
        practice = self.academy.practice
        if practice:
            self.mission = self.academy.encounter
        else:
            self.briefed = True
        self.playback = None
        self.latest = None
        if not self.flight_no:
            self.ending = ""
            self.sortie_losses = 0
            self.radio.reset()
            self.coach.reset()
            # A new Fracture sortie can have its own question and answer.
            if not practice:
                self.seen.discard("nine")
            self._shock_remaining = 0
        self.pending_echoes = ()
        self.flight_no += 1
        self.flight_speed = 100 if practice else self.next_speed
        difficulty = self.academy.difficulty if practice else self.settings.difficulty
        if self.mission == CONVOY:
            self.game = Convoy(echoes, difficulty=difficulty)
        else:
            self.game = Game(echoes, mission=self.mission, difficulty=difficulty)
        match = not practice and challenges.current_best(self.best, self.mission, difficulty)
        self.set_reference(self.best if match else None)
        if self.mission != CONVOY:
            self.log_activity("launch")
        if not practice:
            self.radio.launch(
                self.game, shock=self._shock_remaining > 0, final=self.rewinds_left == 0
            )
        self._shock_remaining = 0
        self.scene.reset()
        self.goto("play")
        self.audio.start(self.game)
        if self.settings.story and not practice:
            self.audio.say(self.radio.message(self.game))

    def finish(self) -> None:
        after_nine = self.game is self._nine_flight
        self._nine_flight = None
        self.audio.say(None)
        # A quick relaunch while still holding Rewind must not end the new flight.
        rewind = ACTIONS.index("rewind")
        self.controls.held.discard(self.settings.keys[rewind])
        self.controls.held.discard(self.settings.pad[rewind])
        if isinstance(self.game, Trial):
            self.trials.finish(self.game)
            return
        if isinstance(self.game, Elite):
            self.elite.finish(self.game)
            return
        if self.challenges.mode:
            self.challenges.finish()
            return
        if self.academy.drill:
            self.academy.finish_lesson()
            return
        self.coach.record(self.game)
        self.log_activity("finish")
        if self.academy.practice:
            if self.game.outcome == "won":
                self.remember_practice(Replay.from_game(self.game))
            self.goto("practice_clear" if self.game.outcome == "won" else "lost")
            if self.settings.reduced:
                self.page_time = 1
            return
        if self.game.outcome == "won":
            self.first_clear = self.mission < CONVOY and self.progress.cleared == self.mission
            if self.mission < len(MISSIONS) - 1:
                self.progress.cleared = max(self.progress.cleared, self.mission + 1)
                self.save_progress()
            self.latest = Replay.from_game(self.game)
            if after_nine:
                self.latest = replace(self.latest, after_nine=True)
            previous = self.best
            self.award = None
            self.unlocked = ""
            before = self.pilot.unlocked
            if self.mission in RECORDED_FLIGHTS:
                self.save_memory(RECORDED_FLIGHTS[self.mission])
            if self.mission == CONVOY:
                self.progress.rescue = self.progress.endings[-1]
                self.save_progress()
            elif not self.settings.assisted:
                if (
                    previous
                    and challenges.current_best(previous, self.mission, self.game.difficulty)
                    and (self.mission, self.game.difficulty) not in self.pilot.missions
                ):
                    self.pilot.award(Playback(previous).seek(previous.duration))
                self.award = self.pilot.award(self.game)
                self.save_pilot(before)
            self.record = previous is None or previous.legacy or self.latest.rank < previous.rank
            if self.record:
                self.best = self.latest
                try:
                    self.best.save(self.best_path, previous=previous)
                except OSError:
                    self.problem = "Could not save the replay to disk."
            if previous and self.best:
                alternate = previous if self.record else self.latest
                try:
                    compare.remember(self.best_path, self.best, alternate)
                except OSError:
                    self.problem = "Could not save the alternate replay."
            self.goto("won")
        else:
            if self.game.outcome in ("beam", "hit", "strike", "convoy"):
                self.sortie_losses += 1
            if self.mission != CONVOY and self.game.outcome == "rewind":
                self.progress.rewinds += 1
                self.save_progress()
            if self.mission != CONVOY and self.game.outcome in ("beam", "hit", "strike"):
                self.progress.deaths += 1
                self.save_progress()
            self.moment = diagnose(self.game)
            self.goto("lost")
            if self.settings.story and self.radio.loss[1]:
                if self.game.outcome == "timeout":
                    # Mara's final transmission accompanies the gun strike.
                    self.audio.say(self.radio.loss)
                elif self.radio.loss == SCRIPT["kit_alive"]:
                    # Carry a missed reaction through a quick retry, but don't
                    # restart the whole take once Kit has said "I felt that."
                    self._shock_remaining = 1.0
        if self.settings.reduced:
            self.end_transition()

    def end_transition(self) -> None:
        if self.transitioning:
            self.page_time = 1
        if self.page == "won" and self.mission == len(MISSIONS) - 1:
            self.goto("choice")
        elif self.page == "won" and self.mission in AFTER_FLIGHT and self.settings.story:
            self.start_story(AFTER_FLIGHT[self.mission], "won")
        elif (
            self.page == "lost"
            and self.settings.story
            and self.radio.loss[1]
            and self.game.outcome != "timeout"
        ):
            self.audio.say(self.radio.loss)

    def save_memory(self, name: str) -> None:
        # The best flight may be a completely different formation.
        if self.latest:
            try:
                self.latest.save(self.folder / f"memory-{name}.gz")
            except OSError:
                if name in ENDINGS:
                    self.problem = "Could not save this flight for Story scenes and the bridge."
                else:
                    destination = "the bridge" if name in ("home", "fracture") else "Story scenes"
                    self.problem = f"Could not save this flight to {destination}."

    def watch_flight(self, index: int) -> Game | None:
        """Return a verified campaign victory for Mara's selected watch."""
        result = self.watch_recording(index)
        return result[0] if result else None

    def watch_recording(self, index: int) -> tuple[Game, bool] | None:
        """Return the recorded flight and whether Mara heard Nine on this pass."""
        if index == 4:
            if self.progress.endings and (flight := self.ending_flight(self.progress.endings[-1])):
                return flight, False
            return None
        mission = (0, 1, CONVOY, 3)[index]
        result = self._saved_clear(RECORDED_FLIGHTS[mission], mission, watch=True)
        if not result:
            return None
        replay, flight = result
        return flight, replay.after_nine and self.progress.answered

    def ending_flight(self, ending: str) -> Game | None:
        """Use only the last flight saved for this earned Last Light choice."""
        if ending not in ENDINGS or ending not in self.progress.endings:
            return None
        result = self._saved_clear(ending, MEMORY_MISSIONS[ending], watch=True)
        return result[1] if result else None

    def memory_flight(self, clip: str) -> Game | None:
        """Prefer the latest clear. Older pilots may only have a personal best."""
        result = self._saved_clear(clip, MEMORY_MISSIONS[clip], watch=False)
        return result[1] if result else None

    def _saved_clear(self, clip: str, mission: int, *, watch: bool) -> tuple[Replay, Game] | None:
        candidates: list[tuple[Path, int | None]] = [(self.folder / f"memory-{clip}.gz", None)]
        # A personal best predates the choice. It cannot identify Mara's watch.
        if not (watch and clip in ENDINGS):
            folders = [self.folder]
            if watch or clip == "both":
                folders.append(self.folder / "assisted")
                if self.settings.assisted:
                    folders.reverse()
            levels = dict.fromkeys((self.settings.difficulty, 1, 0, 2))
            candidates.extend(
                (best_file(folder, mission, level), level) for folder in folders for level in levels
            )
        for path, level in candidates:
            result = Replay.load_clear(path)
            if not result:
                continue
            replay, flight = result
            if replay.elite or replay.mission != mission or (watch and replay.seed != SEED):
                continue
            if level is not None and replay.difficulty != level:
                continue
            if clip != "both" or blackout.usable(flight):
                return result
        return None

    def start_story(self, clip: str, destination: str) -> None:
        self.parent = destination
        self.goto("story")
        if destination == "watch":
            self.story.start(clip, self.audio)
            return
        if destination != "chapters":
            self.seen.add(clip)
        flight = self.game if destination != "chapters" else None
        if clip == "home" and destination == "chapters":
            # The bundled recording is an actual clear for viewers without a personal best.
            replay = self.best or Replay.load(ASSETS / "story" / "approach.gz")
            if replay:
                flight = Playback(replay).seek(replay.duration)
        if destination == "chapters" and clip in MEMORY_MISSIONS:
            flight = self.memory_flight(clip)
        prologue = destination == "play" and self._shock_remaining > 0
        progress = self.progress
        choice = progress.endings[-1] if progress.endings else ""
        # Both gallery scenes belong to the saved rescue, even after a different ending.
        if clip == "docking" or (
            clip == "convoy" and destination == "chapters" and progress.rescue
        ):
            choice = progress.rescue
        losses, rewinds, answered = progress.memories.get(
            clip, [progress.deaths, progress.rewinds, int(progress.answered)]
        )
        self.story.start(
            clip,
            self.audio,
            flight,
            prologue=prologue,
            losses=losses,
            rewinds=rewinds,
            remembered=bool(answered),
            shared=choice == "keep",
        )
        self._shock_remaining = 0

    def end_story(self) -> None:
        self.audio.stop()
        if self.parent == "play":
            self.launch(self.pending_echoes)
            if self.story.clip == "nine":
                # A skipped conversation also happened, but only on this retry.
                self._nine_flight = self.game
        elif self.parent == "watch":
            self.chair.start_watch()
        elif self.parent == "choice":
            self.goto("choice", self.decision_selection)
        elif self.parent == "chapters":
            chapters = self.progress.chapters
            self.goto(
                "chapters", chapters.index(self.story.clip) if self.story.clip in chapters else 0
            )
        else:
            self.goto(self.parent)
            if self.page == "won":
                self.page_time = 1

    def options(self) -> tuple[str, ...]:
        if self.page in chair.PAGES:
            return self.chair.options()
        if self.tactics:
            return self.tactics.options()
        if self.page in challenges.PAGES:
            return self.challenges.options()
        if self.page in PAGES:
            return self.academy.options()
        if self.page in ("trials", "trial_result"):
            return self.trials.options()
        if self.page in ("elite", "elite_result"):
            return self.elite.options()
        if self.page == "title":
            replay = ("Best replay",) if self.best else ()
            returning = bool(self.progress.cleared)
            launch = "Launch sortie"
            if self.progress.endings:
                launch = "Replay Last Light"
            elif returning:
                launch = f"Continue · {MISSION_NAMES[self.progress.current]}"
            return (
                launch,
                "Campaign",
                *((dawn.TITLE,) if self.progress.endings else ()),
                *(("Replay Split Gate",) if returning else ()),
                "Flight Academy",
                "Challenges",
                "Echo Trials",
                chair.TITLE,
                "Settings",
                "Story scenes",
                "How to play",
                *replay,
                "End playtest" if self.report else "Quit",
            )
        if self.page == "campaign":
            epilogue = (dawn.TITLE,) if self.progress.endings else ()
            return (*MISSION_NAMES, *epilogue, "Back")
        if self.page == "log":
            return ("Back",)
        if self.page == "choice":
            return tuple(ENDINGS.values())
        if self.page == "chapters":
            return (*(CHAPTERS[key] for key in self.progress.chapters), "Back")
        if self.page == "brief":
            return ("Launch flight",)
        if self.page == "pause":
            if isinstance(self.game, Trial):
                return ("Resume", "Settings", "Reset trial", "Trial board")
            ghost = (
                (("Best ghost · On" if self.pilot.ghost else "Best ghost · Off"),)
                if self.rival
                else ()
            )
            if isinstance(self.game, Elite):
                return ("Resume", "Settings", *ghost, "Reset formation", "Elite briefing")
            if self.challenges.mode:
                spare = ("Use spare ship",) if self.challenges.spares else ()
                return ("Resume", "Settings", *ghost, *spare, "Restart run", "Leave run")
            if self.academy.drill:
                if self.academy.drill.guided:
                    return ("Resume", "Restart lesson", "Settings", "Flight plan")
                return ("Resume", "Restart lesson", "Settings", "Flight Academy")
            if self.academy.practice:
                return ("Resume", "Reset practice", "Settings", "Change encounter")
            if self.rewinds_left == 0:
                return ("Resume", "Restart sortie", "Settings", *ghost, "End sortie")
            return ("Resume", "Settings", *ghost, "End sortie")
        if self.page == "end":
            return ("Keep flying", "End sortie")
        if self.page == "settings":
            return OPTIONS
        if self.page == "assists":
            return ASSIST_MENU
        if self.page == "diagnostics":
            if self.guest:
                return ("Back",)
            return ("Stop & save" if self.diagnostics.active else "Start diagnostics", "Back")
        if self.page == "bindings":
            return (*(k.capitalize() for k in ACTIONS), "Restore defaults", "Back")
        if self.page == "lost":
            end = "End practice" if self.academy.practice else "End sortie"
            if self.rewinds_left == 0:
                return ("Restart sortie", "End sortie")
            if len(self.game.echoes) == 3:
                return (
                    "Discard new flight",
                    "Replace echo 1",
                    "Replace echo 2",
                    "Replace echo 3",
                    end,
                )
            return ("Save echo & fly", "Discard & fly", end)
        if self.page == "won":
            if self.mission == len(MISSIONS) - 1:
                return (ESCORT.name, "Review flight", "Campaign", "New sortie", "Main menu")
            if self.first_clear and self.mission < len(MISSIONS) - 1:
                return ("Next mission", "Review flight", "New sortie", "Main menu")
            advance = ("Next mission",) if self.mission < len(MISSIONS) - 1 else ("Campaign",)
            return ("Review flight", *advance, "New sortie", "Main menu")
        return ()

    def next_echoes(self, choice: str | None = None) -> tuple[Track, ...]:
        """Return the formation for the selected retry action."""
        choice = choice or self.options()[self.selection]
        if choice in ("End sortie", "End practice", "Restart sortie"):
            return ()
        echoes = list(self.game.echoes)
        if choice == "Save echo & fly":
            echoes.append(self.game.track)
        elif choice.startswith("Replace echo"):
            echoes[int(choice[-1]) - 1] = self.game.track
        return tuple(echoes)

    def advance(self, dt: float) -> None:
        if self.page == "watch_result" and self.chair.result_paused:
            return
        if self.page == "story" and self.story.paused:
            return
        if self.page == "dawn" and (self.dawn.paused or self.dawn.rearm):
            self.dawn.advance(dt)
            return
        transitioning = self.transitioning
        self.page_time += dt
        self.idle += dt
        if self.tactics:
            self.tactics.advance(dt)
        elif self.page == "watch":
            self.chair.advance(dt)
        elif self.page == "dawn":
            self.dawn.advance(dt)
        elif transitioning and not self.transitioning:
            self.end_transition()
        elif self.page == "lost" and not transitioning:
            self._shock_remaining = max(0.0, self._shock_remaining - dt)
        elif self.page == "story":
            if self.story.update(dt, self.audio):
                self.end_story()
        elif self.page == "demo":
            demo = self.academy.demo
            if demo and not demo.paused:
                self.accumulator += dt * HZ
                demo.seek(demo.tick + int(self.accumulator))
                self.accumulator %= 1
        elif self.page == "title" and self.best and self.idle > 15 and not self.settings.reduced:
            if not self.playback or self.playback.game.outcome == "won":
                self.playback = Playback(self.best)
            self.accumulator += dt * HZ
            self.playback.seek(self.playback.game.tick + int(self.accumulator))
            self.accumulator %= 1
        elif self.page == "play":
            radio = self.campaign_flight
            rate = HZ * self.flight_speed / 100 if radio else HZ
            self.accumulator += dt * rate
            controls = self.controls.flight()
            aim = radio and self.settings.aim
            if self.challenges.mode:
                controls = controls._replace(rewind=False)
            # At 60% speed, five display frames of 1.2 ticks can sum to just under six.
            while self.accumulator >= 1 - 1e-9:
                self.accumulator -= 1
                drill = self.academy.drill
                if drill:
                    drill.step(controls)
                else:
                    self.game.step(focus_aim(self.game, controls) if aim else controls)
                if isinstance(self.game, Survival) and self.game.outcome == "sector":
                    self.game = self.game.next_sector()
                    self.scene.reset()
                    self.audio.start(self.game)
                    continue
                if radio:
                    self.radio.step(
                        self.game, enabled=self.settings.story, rewinds=self.rewinds_left
                    )
                self.scene.update(self.game)
                self.audio.step(self.game)
                if self.game.outcome != "flying" or (drill and drill.done):
                    self.finish()
                    break
            if self.page == "play" and self.settings.story and radio:
                self.audio.say(self.radio.message(self.game))
            elif self.page == "play" and (lesson := self.academy.drill) and lesson.guided:
                self.audio.say(lesson.message() if self.settings.story else None)
        if self.page in ("watch", "watch_result"):
            self.audio.say(self.chair.transmission())
        self.audio.update(dt)

    def event(self, e: pg.event.Event) -> None:
        if e.type == pg.QUIT:
            self.abandon()
            if self.guest:
                self.guest.cleanup()
            self.running = False
            return
        if self.page == "story" and e.type in (pg.WINDOWFOCUSLOST, pg.WINDOWFOCUSGAINED):
            self.story.paused = e.type == pg.WINDOWFOCUSLOST
            self.audio.pause(self.story.paused, scene_time=self.story.scene_time)
        if self.page == "watch_result" and e.type in (pg.WINDOWFOCUSLOST, pg.WINDOWFOCUSGAINED):
            self.chair.result_paused = e.type == pg.WINDOWFOCUSLOST
            self.audio.pause(self.chair.result_paused)
        if e.type in (pg.WINDOWFOCUSLOST, pg.JOYDEVICEREMOVED):
            if self.tactics:
                self.tactics.interrupt()
            if self.academy.demo:
                self.academy.demo.paused = True
            if self.page == "play":
                self.goto("pause")
            elif self.page == "watch":
                self.chair.pause()
            elif self.page == "dawn":
                self.dawn.pause()
            self.binding = False
        if self.page == "watch_result" and self.chair.result_paused:
            # Keep device bookkeeping current without accepting an unseen retry.
            if e.type in (pg.WINDOWFOCUSLOST, pg.JOYDEVICEADDED, pg.JOYDEVICEREMOVED):
                self.controls.event(e)
            return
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
            self.page in ("demo", "reports", "analysis")
            and e.type == pg.MOUSEBUTTONDOWN
            and e.button == 1
        ):
            if self.page == "demo" and (demo := self.academy.demo) and y > 640 * S:
                demo.paused = True
                demo.seek(round((x / S - 48) / 1184 * demo.duration))
            else:
                self.handle("fire")
            return
        if self.page == "story":
            if (
                e.type == pg.MOUSEBUTTONDOWN
                and e.button == 1
                and self.canvas.screen.get_rect().collidepoint(x, y)
            ):
                if x >= (self.ui.skip_x - 23) * S and y <= 95 * S:
                    self.handle("pause")
                elif self.ui.previous.collidepoint(x, y):
                    self.handle("left")
                else:
                    self.handle("fire")
            return
        if self.tactics:
            click = e.type == pg.MOUSEBUTTONDOWN and e.button == 1
            drag = e.type == pg.MOUSEMOTION and bool(getattr(e, "buttons", (0,))[0])
            if self.tactics.pointer(x / S, y / S, click, drag):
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
        if self.page == "dawn":
            self.dawn.handle(action)
            return
        if self.page in chair.PAGES and self.chair.handle(action):
            return
        if self.tactics:
            self.tactics.handle(action)
            return
        if self.page in ("trials", "trial_result") and self.trials.handle(action):
            return
        if self.page in ("elite", "elite_result") and self.elite.handle(action):
            return
        if self.page == "lost" and action == "right" and self.moment:
            self.open_replay(Replay.capture(self.game), moment=self.moment)
            return
        if action == "rewind" and self.page in ("lost", "analysis", "results", "practice_clear"):
            self.open_replay(Replay.capture(self.game), instant=self.game.outcome != "won")
            return
        if self.page in challenges.PAGES and self.challenges.handle(action):
            return
        if self.page in PAGES and self.academy.handle(action):
            return
        if self.page == "analysis":
            if action in ("fire", "focus", "pause"):
                self.goto("lost")
                self.selection = self.options().index(self.analysis_choice)
                self.page_time = 1
            return
        if self.page == "lost" and action == "focus":
            self.analysis_choice = self.options()[self.selection]
            self.analysis_echoes = self.next_echoes()
            self.goto("analysis")
            return
        if self.page == "brief" and (
            action == "rewind" or (not self.mission and action == "focus")
        ):
            self.academy.hub()
            if action == "rewind":
                # The shortcut itself must not rewind the first training pass.
                self.controls.held.clear()
                self.academy.guide()
            return
        if self.page == "log" and action in ("left", "right", "focus"):
            self.captain_log = not self.captain_log
            self.audio.ui()
            return
        if (
            self.page == "campaign"
            and self.options()[self.selection] == dawn.TITLE
            and action in ("left", "right")
        ):
            return
        if self.page in ("campaign", "brief") and action in ("left", "right"):
            self.settings.difficulty = (
                self.settings.difficulty + (1 if action == "right" else -1)
            ) % 3
            self.select_mission(self.mission)
            self.save_settings()
            self.audio.ui()
            return
        if self.page == "campaign" and self.selection <= self.progress.available:
            if action == "focus":
                self.select_mission(self.selection)
                self.captain_log = False
                self.goto("log")
                return
            if action == "rewind":
                self.select_mission(self.selection)
                if self.best:
                    self.activate("Best replay")
                return
        if self.page == "choice" and action == "focus":
            self.decision_selection = self.selection
            self.start_story("ask", "choice")
            return
        if self.page == "choice" and action == "pause":
            return
        if self.page == "story":
            if self.story.paused:
                return
            if action == "pause" or (
                action in ("fire", "left", "right")
                and self.story.step(-1 if action == "left" else 1, self.audio)
            ):
                self.end_story()
            return
        if self.page == "play":
            if action == "pause":
                self.goto("pause")
            return
        if self.transitioning:
            if self.page != "lost" or len(self.game.echoes) == 3 or self.rewinds_left == 0:
                self.end_transition()
                return
            # A quick save jumps straight to the next scene or flight. Don't
            # play the first few samples of a retry line on the way through.
            if action != "fire":
                self.end_transition()
        if action == "pause":
            self.back()
        elif action in ("up", "down"):
            self.selection = (self.selection + (1 if action == "down" else -1)) % len(
                self.options()
            )
            self.audio.ui()
        elif action in ("left", "right"):
            if self.page == "assists":
                self.adjust_assist(1 if action == "right" else -1)
            elif self.page == "settings":
                self.adjust(1 if action == "right" else -1)
            elif self.page == "bindings":
                self.pad_column = not self.pad_column
                self.audio.ui()
        elif action == "fire":
            self.audio.ui()
            self.activate(self.options()[self.selection])

    def back(self) -> None:
        if self.page == "log" or (self.page == "brief" and self.mission):
            self.goto("campaign", self.mission)
        elif self.page in ("brief", "won", "campaign"):
            self.goto("title")
        elif self.page == "chapters":
            self.goto("title")
            self.selection = self.options().index("Story scenes")
        elif self.page == "pause":
            self.goto("play")
        elif self.page == "lost" and self.academy.practice:
            self.academy.simulator()
        elif self.page == "lost":
            self.parent = "lost"
            self.goto("end")
        elif self.page == "end":
            self.goto(self.parent)
            self.page_time = 1
        elif self.page == "bindings":
            self.goto("settings", OPTIONS.index("Remap controls"))
        elif self.page == "assists":
            self.goto("settings", OPTIONS.index("Flight assists"))
        elif self.page == "diagnostics":
            self.goto("settings", OPTIONS.index("Diagnostics"))
        elif self.page == "settings":
            page = self.parent
            self.goto(page)
            self.selection = self.options().index("Settings")
        elif self.page == "title":
            self.selection = len(self.options()) - 1

    def activate(self, choice: str) -> None:
        if choice == dawn.TITLE and self.page in ("title", "campaign") and self.progress.endings:
            self.dawn = dawn.Dawn(self)
            self.dawn.board()
        elif self.page in chair.PAGES:
            self.chair.activate(choice)
        elif choice == chair.TITLE:
            self.chair.open()
        elif self.page in challenges.PAGES or choice in (
            "Restart run",
            "Leave run",
            "Use spare ship",
        ):
            self.challenges.activate(choice)
        elif choice == "Challenges":
            self.challenges.hub()
        elif choice == "Echo Trials":
            self.trials.open()
        elif self.page in ("trials", "trial_result") or choice in ("Reset trial", "Trial board"):
            self.trials.activate(choice)
        elif self.page in ("elite", "elite_result") or choice in (
            "Reset formation",
            "Elite briefing",
        ):
            self.elite.activate(choice)
        elif choice.startswith("Best ghost · "):
            self.pilot.ghost = not self.pilot.ghost
            self.set_reference(self.rival)
            self.save_pilot()
        elif self.page in PAGES or choice in (
            "Restart lesson",
            "Flight plan",
            "Reset practice",
            "Change encounter",
            "End practice",
            "End playtest",
        ):
            self.academy.activate(choice)
        elif choice == "Flight Academy":
            self.academy.hub(self.academy.drill.index if self.academy.drill else 0)
        elif choice == "Campaign":
            self.goto("campaign", self.mission if self.mission == CONVOY else self.progress.current)
        elif choice.startswith("Continue · ") or choice == "Replay Last Light":
            self.begin(self.progress.current)
        elif choice == "Replay Split Gate":
            self.begin(0)
        elif self.page == "campaign" and choice in MISSION_NAMES:
            self.begin(MISSION_NAMES.index(choice))
        elif self.page == "won" and choice == ESCORT.name:
            self.begin(CONVOY)
        elif self.page == "choice":
            self.ending = next(key for key, label in ENDINGS.items() if label == choice)
            # Keep the latest choice last even on a return to an older ending.
            if self.ending in self.progress.endings:
                self.progress.endings.remove(self.ending)
            self.progress.endings.append(self.ending)
            self.progress.cleared = len(MISSIONS)
            self.progress.memories[self.ending] = [
                self.progress.deaths,
                self.progress.rewinds,
                int(self.progress.answered),
            ]
            self.save_memory(self.ending)
            self.save_progress()
            if self.settings.story:
                self.start_story(self.ending, "won")
            else:
                self.goto("won")
                self.page_time = 1
        elif choice == "Next mission":
            self.begin(self.mission + 1)
        elif (choice == "Launch sortie" and not self.briefed) or choice == "How to play":
            if choice == "Launch sortie" and self.settings.story and "intro" not in self.seen:
                self.start_story("intro", "brief")
            else:
                self.goto("brief")
        elif choice in ("Launch flight", "Launch sortie", "New sortie", "Restart sortie"):
            self.abandon()
            self.flight_no = 0
            self.launch()
        elif choice == "Settings":
            self.parent = self.page
            self.goto("settings")
        elif self.page == "title" and choice == "Story scenes":
            self.goto("chapters")
        elif choice in CLIPS:
            self.start_story(CLIPS[choice], "chapters")
        elif choice == "Flight assists":
            self.goto("assists", 0 if self.parent == "title" else 3)
        elif choice == "Diagnostics":
            # A second confirm before the next draw must not grant consent.
            self.goto("diagnostics", 0 if self.guest or self.diagnostics.active else 1)
        elif choice == "Start diagnostics" and not self.guest:
            self.diagnostics.start()
            self.selection = 1
        elif choice == "Stop & save":
            self.diagnostics.stop()
            self.selection = 1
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
            self.abandon()
            self.goto("title")
        elif choice == "Quit":
            self.running = False
        elif choice in ("Review flight", "Best replay"):
            replay = self.latest if self.page == "won" else self.best
            assert replay
            self.open_replay(replay)
        elif self.page == "bindings":
            self.binding = True
        elif self.page == "settings":
            self.adjust(1)
        elif self.page == "assists":
            self.adjust_assist(1)
        elif self.page == "lost":
            echoes = self.next_echoes(choice)
            if self.academy.practice:
                self.launch(echoes)
                return
            if not self.mission and not self.game.echoes and echoes:
                if not self.progress.first_echo:
                    self.progress.first_echo = True
                    self.save_progress()
                if self.settings.story and "echo" not in self.seen:
                    self.pending_echoes = echoes
                    self.start_story("echo", "play")
                    return
            if (
                self.mission == 3
                and self.settings.story
                and self.radio.question_asked
                and "nine" not in self.seen
            ):
                self.pending_echoes = echoes
                self.progress.answered = True
                self.save_progress()
                self.start_story("nine", "play")
                return
            self.launch(echoes)

    def save_settings(self) -> None:
        try:
            self.settings.save(self.settings_path)
        except OSError:
            self.problem = "Could not save settings to disk."

    def adjust_assist(self, amount: int) -> None:
        # Lock campaign rules for the entire sortie, including retries and echoes.
        s = self.settings
        choice = ASSIST_MENU[self.selection]
        if choice == "High contrast":
            s.contrast = not s.contrast
        elif self.parent != "title" or choice == "Back":
            return
        elif choice == "Flight speed":
            s.speed = SPEEDS[(SPEEDS.index(s.speed) + amount) % len(SPEEDS)]
        elif choice == "Aim assist":
            s.aim = not s.aim
        elif choice == "Adaptive pace":
            s.adaptive = not s.adaptive
        if self.parent == "title":
            self.select_mission(self.mission)
        self.save_settings()
        self.audio.ui()

    def adjust(self, amount: int) -> None:
        if OPTIONS[self.selection] == "Adaptive hints":
            self.settings.hints = not self.settings.hints
        elif OPTIONS[self.selection] == "Auto fire":
            self.settings.auto_fire = not self.settings.auto_fire
        elif OPTIONS[self.selection] == "Story scenes":
            self.settings.story = not self.settings.story
            if not self.settings.story:
                self.audio.say(None)
        elif self.selection == len(LEVELS):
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

    def remember_practice(self, new: Replay) -> None:
        # Only retain two distinct approaches within the current profile session.
        wins = self.elite.practice_wins if new.elite else self.practice_wins
        prior = next((old for old in wins if compare.compatible(new, old)), None)
        wins[:] = [new, prior] if prior else [new]

    def open_replay(
        self, replay: Replay, *, instant: bool = False, moment: Moment | None = None
    ) -> None:
        self.playback = Playback(replay)
        self.tactics = Tactics(self, self.playback, instant=instant, moment=moment)

    def draw(self) -> pg.Surface:
        self.buttons.clear()
        self.ui.draw()
        return self.canvas.screen
