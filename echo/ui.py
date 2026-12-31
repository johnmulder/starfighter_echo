"""Flight deck, coaching, telemetry and replay controls."""

from math import sin
from typing import TYPE_CHECKING

import pygame as pg

from . import arena, chair, challenges, console, dawn, dawn_view, fleet, review, route, school
from .academy import PAGES
from .analysis import draw_analysis, flight_evidence
from .blackout import AT_LAMP
from .campaign import (
    DEADLINES,
    MISSIONS,
    RESOLUTIONS,
    ROUTES,
    TIMEOUTS,
    budget,
    coverage,
    danger_hint,
    interval,
    next_plan,
    plan_hint,
)
from .cinema import Cinema, art
from .controls import ACTIONS, LEVELS
from .convoy import CONVOY, Convoy
from .drills import draw_drill
from .elite import Elite
from .escort_art import MINT, draw_convoy, kestrel
from .flight_plan import draw_preview
from .graphics import DARK, DIM, ECHO, GOLD, LINE, ORANGE, TEAL, WHITE, px
from .sim import HZ, LIMIT, OPEN, REWIND, Game, Track, paired_window, sustained_relay
from .story import CHAPTERS, SIGNALS, TIMES
from .survival import Survival, clock, draw_survival
from .title import title
from .trial_art import draw_trial
from .trials import Trial

if TYPE_CHECKING:
    from .app import App


def stamp(tick: int) -> str:
    return f"{tick / HZ:05.2f}"


class Interface:
    def __init__(self, app: "App"):
        self.a = app
        self.c = app.canvas
        self.key = app.controls.label
        self.cinema = Cinema(self.c, app.settings)
        self.skip_x = 1103
        self.previous = pg.Rect()

    def draw(self) -> None:
        a, c = self.a, self.c
        page = a.page
        if a.tactics:
            review.draw(self, a.tactics)
            return
        if page == "dawn":
            dawn_view.draw(self)
        elif page in chair.PAGES:
            console.draw(self)
        elif page in challenges.PAGES:
            arena.draw(self)
        elif page in PAGES:
            school.draw(self)
        elif page in ("trials", "trial_result"):
            a.trials.draw(self)
        elif page in ("elite", "elite_result"):
            a.elite.draw(self)
        elif page == "analysis":
            draw_analysis(self)
        elif page == "title":
            self.home()
        elif page == "story":
            self.cutscene()
        elif page == "chapters":
            self.chapters()
        elif page == "campaign":
            route.campaign(self)
        elif page == "choice":
            route.choice(self)
        elif page == "log":
            route.log(self)
        elif page == "play":
            if a.academy.drill:
                draw_drill(self, a.academy.drill)
            elif isinstance(a.game, Trial):
                a.scene.flight(a.game)
                draw_trial(self, a.game)
            elif isinstance(a.game, Survival):
                a.scene.flight(a.game)
                draw_survival(self, a.game)
            elif isinstance(a.game, Convoy):
                a.scene.flight(a.game, reference=a.reference)
                draw_convoy(self, a.game)
            else:
                a.scene.flight(a.game, reference=a.reference)
                self.hud(a.game)
        elif page in ("won", "lost"):
            won = page == "won"
            if a.transitioning:
                a.scene.flight(a.game, ending=a.page_time, rewind=not won)
                if (
                    not a.academy.practice
                    and a.settings.story
                    and a.game.outcome == "timeout"
                    and a.radio.loss[1]
                ):
                    speaker, text = a.radio.loss
                    c.shade(220, DARK, 0, 671, 1280, 49)
                    c.mono(speaker, 24, 695, GOLD, 14)
                    c.text(text, 90, 695, 17, WHITE)
            else:
                if won and not isinstance(a.game, Convoy):
                    a.scene.aftermath(a.game, a.page_time)
                else:
                    a.scene.background(a.game.tick / HZ, mission=a.mission)
                c.shade(218)
                if won and isinstance(a.game, Convoy):
                    self.rescue(a.game)
                elif won:
                    self.debrief()
                else:
                    self.retry()
        elif page == "brief":
            self.brief()
        elif page in ("settings", "bindings"):
            self.settings()
        elif page == "assists":
            self.assists()
        elif page == "diagnostics":
            self.diagnostics()
        else:
            a.scene.flight(a.game)
            c.shade(207)
            if page == "pause":
                title = a.challenges.mode.upper() or f"FLIGHT {a.flight_no:02}"
                elapsed = stamp(a.game.tick) + " s"
                if isinstance(a.game, Survival):
                    elapsed = clock(a.game.elapsed)
                elif a.challenges.mode == challenges.RUSH:
                    elapsed = clock(a.challenges.ticks + a.game.tick)
                c.heading(f"{title}   /   {elapsed}", "PAUSED", 100, 135)
                self.menu(95, 291, 330)
                self.legend(624, 150)
                if a.challenges.mode:
                    c.text("Rewind is disabled during challenges.", 624, 498, 19, GOLD)
                    c.text("Restarting or leaving forfeits this run.", 624, 530, 19, DIM)
                elif isinstance(a.game, Trial):
                    c.mono(a.game.spec.name.upper(), 624, 498, TEAL, 15)
                    c.text(a.game.spec.goal, 624, 530, 19, max_w=565)
                    c.text("Resetting or leaving clears your formation.", 624, 566, 18, DIM)
                elif isinstance(a.game, Elite):
                    c.mono("ELITE   /   " + a.game.squad.name.upper(), 624, 498, TEAL, 15)
                    c.text(a.game.squad.counter, 624, 530, 19, max_w=565)
                    c.text("Reset restores your starting formation.", 624, 566, 18, DIM)
                self.footer()
            elif page == "end":
                c.heading(ROUTES[a.mission].name.upper(), "END SORTIE?", 370, 201)
                c.text("This clears the current squadron. Your best replay is safe.", 370, 312, 21)
                self.menu(366, 397, 375)
        if a.problem and page not in ("play", "review"):
            c.text(a.problem, 1190, 685, 16, GOLD, align="right")

    def menu(self, x: int, y: int, w: int = 329, step: int = 52) -> None:
        c, a = self.c, self.a
        for i, choice in enumerate(a.options()):
            center = y + step * i
            selected = i == a.selection
            h = max(11, step // 2 - 4)
            a.buttons.append((pg.Rect(px(x, center - h), px(w, 2 * h)), i))
            if selected:
                c.poly(
                    [
                        (x, center + h),
                        (x + 10, center - h),
                        (x + w, center - h),
                        (x + w - 10, center + h),
                    ],
                    ORANGE,
                )
                c.poly([(x + 21, center - 6), (x + 30, center), (x + 21, center + 6)], DARK)
                for n in (0, 6):
                    c.line(
                        (x + w - 24 - n, center - h + 6),
                        (x + w - 31 - n, center + h - 6),
                        (216, 67, 33),
                        2,
                    )
            else:
                c.line((x + 21, center), (x + 29, center), DIM, 1.6)
            c.text(
                choice.upper(),
                x + 45,
                center,
                19,
                DARK if selected else WHITE,
                "display",
                tracking=1.3,
                max_w=w - 92,
            )

    def footer(self, back: bool = False) -> None:
        c = self.c
        c.line((76, 631), (1205, 631), LINE)
        x = c.key(self.key("up") + " / " + self.key("down"), 79, 664, "Navigate")
        x = c.key(self.key("fire"), x, 664, "Select")
        if back:
            c.key(self.key("pause"), x, 664, "Back")

    def home(self) -> None:
        a, c = self.a, self.c
        if a.playback:
            a.scene.flight(a.playback.game)
            c.shade(167)
            c.mono(
                "BEST REPLAY    /    " + stamp(a.playback.game.tick) + " s",
                1203,
                64,
                TEAL,
                15,
                "right",
            )
        else:
            a.scene.background(a.page_time, True)
        title(c)
        count = len(a.options())
        self.menu(
            74, 346 if count < 7 else 328, 403 if count > 6 else 320, min(44, 282 // (count - 1))
        )
        c.mono(
            f"CAMPAIGN   /   {a.progress.cleared} OF {len(MISSIONS)} CLEARED",
            1204,
            64 if not a.playback else 90,
            WHITE,
            14,
            "right",
        )
        self.footer()
        if a.report:
            c.mono("GUEST PLAYTEST    /    LOCAL REPORT ON", 1204, 664, GOLD, 14, "right")
        elif a.options()[a.selection] == "Flight Academy":
            c.mono("LESSONS   /   SIMULATOR   /   PLAYTESTS", 1204, 664, TEAL, 14, "right")
        elif a.options()[a.selection] == "Challenges":
            c.mono("DAILY   /   BOSS RUSH   /   SURVIVAL   /   ELITE", 1204, 664, TEAL, 14, "right")
        elif a.options()[a.selection] == "Echo Trials":
            c.mono("12 TACTICAL PUZZLES   /   UNLIMITED RETRIES", 1204, 664, TEAL, 14, "right")
        elif a.options()[a.selection] == chair.TITLE:
            c.mono("PLAY AS MARA   /   THREE BRIDGE WATCHES", 1204, 664, GOLD, 14, "right")
        elif a.options()[a.selection] == dawn.TITLE:
            c.mono("EPILOGUE   /   BOARD MARIGOLD", 1204, 664, GOLD, 14, "right")
        elif a.best:
            tag = "ORIGINAL RULES" if a.best.legacy else "BEST CLEAR"
            if a.settings.assisted:
                tag = "ASSISTED BEST"
            c.mono("SPLIT GATE   /   " + tag, 1001, 665, TEAL, 13, "right")
            c.text(stamp(a.best.duration) + " s", 1204, 664, 24, WHITE, "display", "right")
        else:
            index = 0 if a.options()[a.selection] == "Replay Split Gate" else a.progress.current
            c.mono(
                f"{index + 1:02}  /  {MISSIONS[index].name.upper()}",
                1204,
                664,
                WHITE,
                16,
                "right",
                3,
            )

    def _intercom(self, level: int) -> None:
        c = self.c
        c.box(60, 549, 144, 144, console.PANEL)
        c.box(60, 549, 144, 144, LINE, 1)
        c.box(70, 559, 124, 91, DARK)
        c.line((74, 604), (190, 604), LINE)
        for i, peak in enumerate((1, 2, 4, 3, 6, 9, 5, 3, 7, 11, 6, 4, 7, 4, 2, 3, 1)):
            h = peak * (1 + 0.4 * level)
            c.box(74 + 7 * i, 604 - h, 4, 2 * h, TEAL)
        c.mono("INTERCOM", 132, 671, WHITE, 14, "center", 2)

    def cutscene(self) -> None:
        a, c = self.a, self.c
        story = a.story
        clip = story.clip
        self.cinema.draw(
            clip,
            story.scene_time,
            story.tracks,
            story.side,
            deaths=story.deaths,
            rewinds=story.rewinds,
            sample=a.audio.voices.get(story.spoken) if story.spoken else None,
            times=None if story.lead else story.times,
            crossing=story.crossing,
        )
        if not a.settings.reduced and story.duration - story.elapsed < 0.48:
            c.shade(round(255 * (1 - (story.duration - story.elapsed) / 0.48)))
        index = tuple(CHAPTERS).index(clip)
        c.box(0, 0, 1280, 64, DARK)
        c.stripes(57, 32, ORANGE, h=12)
        c.mono(f"{index + 1:02}   /   {CHAPTERS[clip].upper()}", 95, 32, WHITE, 15, tracking=2)
        if story.crossing:
            source = "SAMPLE FLIGHT" if story.crossing.example else "FLIGHT RECORDER"
            c.mono(source, 640, 32, DIM, 14, "center", 2)
        skip = self.key("pause")
        self.skip_x = 1103 - max(0, len(skip) - 3) * 9
        c.key(skip, self.skip_x, 32, "Skip scene")

        speaker, message = story.line
        color = GOLD if speaker == "MARA" else TEAL
        level = 0 if a.settings.reduced else a.audio.voice_level
        c.box(0, 523, 1280, 197, DARK)
        c.box(0, 523, 1280, 1, LINE)
        if speaker == "SOL":
            role = "ENGINEER  /  MARIGOLD"
            self._intercom(level)
        else:
            role = "CAPTAIN  /  MARIGOLD" if speaker == "MARA" else "PILOT  /  ECHO"
            if clip == "intro":
                role = (
                    "KIT’S SISTER  /  CAPTAIN OF MARIGOLD"
                    if speaker == "MARA"
                    else "YOU  /  ECHO PILOT"
                )
            c.img(art(speaker.lower()), 132, 621)
        if story.crossing:
            if story.beat < 4:
                role = "MARIGOLD  /  CABIN INTERCOM" if story.beat == 3 else "MARIGOLD  /  BRIDGE"
            elif story.beat == 4:
                role = "ECHO 07  /  COCKPIT"
            if story.spoken is None:
                message = ""
                if story.beat == 3:
                    role = "MARIGOLD  /  BOW LAMP"
                if story.beat == 4:
                    c.mono("[ RADIO SILENCE ]", 236, 617, DIM, 15, tracking=2)
        c.box(53, 549, 4, 144, color)
        c.text(speaker, 236, 564, 23, color, "display", tracking=2)
        c.mono(role, 343, 565, DIM, 14, tracking=1)
        # Let the wing light answer first. The pattern stays legible with flashes or sound off.
        if (
            (clip in ("home", "burn", "docking") and story.beat == 3)
            or (clip == "intro" and story.beat == 0)
            or (clip == "blackout" and 2 <= story.beat < 4)
            or (clip == "both" and AT_LAMP <= story.elapsed < story.times[5])
        ):
            for i, (at, length) in enumerate(SIGNALS[clip]):
                lit = a.settings.reduced or story.elapsed >= at
                c.box(945 + i * 44, 563, 76 if length > 1 else 23, 6, GOLD if lit else LINE)
            if clip == "home" and story.spoken is None:
                message = ""
                c.mono("LISTENING", 236, 617, DIM, 15, tracking=2)
                c.line((365, 617), (665, 617), LINE)
        for i, line in enumerate(message.splitlines()):
            c.text(line, 236, 609 + i * 32, 26, WHITE, max_w=934)
        if clip == "home" and (3.46 <= story.elapsed < 5 or 8.94 <= story.elapsed < story.times[2]):
            c.mono("[ STATIC ]", 1145, 565, DIM, 14, "right")
        for i in range(5):
            h = 4 + i * 3
            c.box(1175 + 8 * i, 575 - h, 4, h, color if i < level else LINE)
        previous = self.key("left")
        next_key = self.key("fire")
        x_start = 937 - (max(0, len(previous) - 4) + len(next_key) - 1) * 9
        step = min(76, (x_start - 256) // len(story.lines))
        for i, (start, end) in enumerate(zip(story.times, story.times[1:])):
            x = 236 + step * i
            c.box(x, 685, step - 6, 3, LINE)
            progress = max(0.0, min(1.0, (story.elapsed - start) / (end - start)))
            if a.settings.reduced:
                progress = float(i <= story.beat)
            if progress:
                c.box(x, 685, (step - 6) * progress, 3, color)
        x_end = c.key(previous, x_start, 685, "Previous")
        self.previous = pg.Rect(px(x_start - 12, 659), px(x_end - x_start, 52))
        c.key(next_key, x_end, 685, "Next" if story.beat + 1 < len(story.lines) else "Continue")

    def chapters(self) -> None:
        a, c = self.a, self.c
        index = min(a.selection, len(a.progress.chapters) - 1)
        clip = a.progress.chapters[index]
        # Keep each preview inside one shot, even at the extremes of its loop.
        t = {
            "intro": 2.8,
            "echo": 6.6,
            "home": 22.2,
            "blackout": 21.8,
            "both": 8.4,
            "recorder": 2.0,
            "fracture": 1.35,
            "lastlight": 2.75,
            "ask": 17.0,
        }.get(clip, 2.1)
        if not a.settings.reduced:
            t += 0.85 * sin(a.page_time * 0.83)
        self.cinema.draw(clip, t)
        frame = c.screen.subsurface(pg.Rect(px(0, 64), px(1280, 458)))
        preview = pg.transform.smoothscale(frame, px(700, 250))
        a.scene.background(a.page_time)
        c.shade(206)
        c.heading("CAMPAIGN   /   TRANSMISSIONS", "STORY SCENES", 82, 85)
        count = len(a.options())
        step = min(62, 430 // count)
        self.menu(78, 384 - step * (count - 1) // 2, 390, step)
        c.img(preview, 851, 372)
        c.mono(
            f"{tuple(CHAPTERS).index(clip) + 1:02}   /   {CHAPTERS[clip].upper()}",
            501,
            527,
            TEAL,
            15,
        )
        duration = "31–32 s" if clip == "both" else f"{TIMES[clip][-1]:.0f} s"
        c.mono(duration, 1200, 527, WHITE, 15, "right")
        self.footer(True)

    def legend(self, x: int, y: int, compact: bool = False) -> None:
        a, c = self.a, self.c
        if not compact:
            c.mono("FLIGHT CONTROLS", x, y, TEAL, 15, tracking=2)
        movement = (
            "Arrows"
            if a.settings.keys[:4] == [pg.K_UP, pg.K_DOWN, pg.K_LEFT, pg.K_RIGHT]
            else " / ".join(self.key(k) for k in ACTIONS[:4])
        )
        if a.controls.pad:
            movement = " / ".join(self.key(k) for k in ACTIONS[:4])
        speed = a.settings.speed if compact else a.flight_speed if a.campaign_flight else 100
        actions = (
            (movement, "Move"),
            (
                self.key("fire"),
                "Hold to stop auto fire" if a.settings.auto_fire else "Hold to fire",
            ),
            (self.key("focus"), "Focus · hold to slow and aim"),
            (
                self.key("rewind"),
                "Rewind unavailable"
                if a.challenges.mode
                else f"Rewind · hold {REWIND / HZ * 100 / speed:g} s",
            ),
            (self.key("pause"), "Pause"),
        )
        for i, (key, instruction) in enumerate(actions):
            yy = y + i * 32 if compact else y + 51 + i * 54
            line = yy - (16 if compact else 26)
            c.line((x, line), (x + 470, line), LINE)
            c.text(instruction, x, yy, 18 if compact else 19, max_w=228)
            c.text(
                key.upper(),
                x + 465,
                yy,
                16 if compact else 17,
                TEAL,
                "mono",
                "right",
                max_w=390 if i == 0 else 231,
            )

    def brief(self) -> None:
        a, c = self.a, self.c
        m = ROUTES[a.mission]
        a.scene.background(a.page_time, mission=a.mission)
        c.shade(193)
        label = "FLASHBACK" if a.mission == CONVOY else f"MISSION 0{a.mission + 1}"
        c.heading(f"{label}   /   FLIGHT PLAN", m.name.upper())
        if not a.mission:
            c.text(m.purpose, 87, 169, 21, max_w=1100)
            c.text(
                "Destroy the carrier before it fires. You have 60 seconds per flight.",
                87,
                202,
                20,
                GOLD,
                max_w=605,
            )
        else:
            c.text(m.purpose, 87, 179, 21, max_w=1100)
        total = budget(a.mission, a.settings.difficulty)
        mode = f"ASSISTED {a.settings.speed}%   /   " if a.settings.assisted else ""
        c.mono(
            mode + "60 SECONDS   /   " + (f"{total} REWINDS" if total else "UNLIMITED REWINDS"),
            1190,
            103,
            TEAL,
            15,
            "right",
        )
        for i, (heading, action, tip) in enumerate(m.steps):
            y = 260 + 115 * i
            c.mono(f"0{i + 1}", 87, y, ORANGE, 21)
            c.text(heading.upper(), 139, y, 21, WHITE, "display", tracking=1)
            c.text(action, 139, y + 30, 18, DIM, max_w=555)
            tip = tip.format(rewind=self.key("rewind"))
            c.text(tip, 139, y + 54, 18, TEAL if not a.mission and i == 0 else DIM, max_w=555)
        draw_preview(c, a.page_time, a.settings.reduced, a.mission)
        if a.mission == CONVOY:
            c.mono("KESTREL", 724, 204, MINT, 14, tracking=2)
            c.mono("AFTER THE GRAVEYARD", 1194, 204, DIM, 13, "right")
        elif a.mission:
            c.mono(m.target.upper(), 724, 204, fleet.ACCENTS[a.mission], 14, tracking=2)
            c.mono(fleet.PATTERNS[a.mission].upper() + " AFTER LINK", 1194, 204, DIM, 13, "right")
        self.legend(724, 402, compact=True)
        route.difficulty(self, 87, 590)
        end = c.key(self.key("rewind"), 724, 590, "Guided flight")
        if not a.mission:
            c.key(self.key("focus"), end, 590, "Flight Academy")
        self.menu(80, 650, 353, 60)
        x = c.key(self.key("fire"), 724, 650, "Launch")
        c.key(self.key("pause"), x, 650, "Back")

    def diagnostics(self) -> None:
        a, c = self.a, self.c
        d = a.diagnostics
        a.scene.background(a.page_time)
        c.shade(203)
        c.heading("FLIGHT DECK   /   LOCAL ONLY", "DIAGNOSTICS", 180, 64)
        if a.guest:
            c.text("Diagnostics are off during guest playtests.", 180, 225, 23, GOLD)
        else:
            c.mono("RECORDING" if d.active else "OFF", 180, 196, TEAL, 19)
            for i, line in enumerate(
                (
                    "Save flight frame times as totals, plus the game version and operating system.",
                    "If the game crashes, include the error type, game modules and line numbers.",
                    "No keys, names or saves. Nothing is sent. Delete files under diagnostics in your pilot folder.",
                    "Recording stops when you stop it, quit or start a guest session.",
                )
            ):
                c.text(line, 180, 242 + 35 * i, 21, WHITE, max_w=930)
            stats = f"{d.fps:.1f} FPS    /    {d.frames} FRAMES    /    {d.slow} OVER 50 MS"
            c.text(d.status or stats, 180, 415, 20, GOLD)
        self.menu(175, 495, 395)
        self.footer(True)

    def assists(self) -> None:
        a, c = self.a, self.c
        s = a.settings
        a.scene.background(a.page_time)
        c.shade(209)
        c.heading("FLIGHT DECK   /   ACCESSIBILITY", "FLIGHT ASSISTS")
        self.menu(80, 218, 338, 74)
        rows = (
            (f"{s.speed}%", "Slow the action. The flight clock and your echoes slow with you."),
            (
                "ON" if s.aim else "OFF",
                "Hold Focus and fire near a target lane. Stop steering to line up.",
            ),
            (
                "ON" if s.adaptive else "OFF",
                "After two losses to damage, slow the next flight. Minimum speed is 60%.",
            ),
            (
                "ON" if s.contrast else "OFF",
                "Outline incoming fire in every mode. Contrast alone keeps scores eligible.",
            ),
        )
        for i, (value, description) in enumerate(rows):
            y = 218 + 74 * i
            locked = a.parent != "title" and i < 3
            c.mono("TITLE ONLY" if locked else value, 545, y, DIM if locked else TEAL, 14, "right")
            c.text(description, 572, y, 19, WHITE if a.selection == i else DIM, max_w=618)
        c.line((80, 548), (1196, 548), LINE)
        if a.parent != "title":
            note = "Choose speed, aim and adaptive pace from the title screen before a sortie."
        else:
            note = "Speed, aim and adaptive pace apply to campaign flights only."
        c.text(note, 86, 574, 20, WHITE)
        c.text(
            "Assisted clears advance the story and save separate bests. No grades or medals.",
            86,
            605,
            19,
            GOLD,
        )
        self.footer(True)
        c.key(self.key("left") + " / " + self.key("right"), 856, 664, "Adjust")

    def settings(self) -> None:
        a, c = self.a, self.c
        bindings = a.page == "bindings"
        a.scene.background(a.page_time)
        c.shade(203)
        c.heading("FLIGHT DECK", "CONTROLS" if bindings else "SETTINGS", 230, 58)
        if bindings:
            c.mono("KEYBOARD", 682, 152, TEAL, 14, "center")
            c.mono("CONTROLLER", 919, 152, TEAL, 14, "center")
        for i, choice in enumerate(a.options()):
            y = 191 + i * 43 if bindings else 158 + i * 34
            selected = i == a.selection
            a.buttons.append((pg.Rect(px(228, y - 17), px(825, 34)), i))
            if selected:
                c.box(228, y - 17, 825, 35, (20, 45, 60))
                c.box(228, y - 17, 4, 35, ORANGE)
            c.text(choice, 256, y, 21, WHITE if selected else DIM)
            if bindings and i < len(ACTIONS):
                for pad, x in ((False, 682), (True, 919)):
                    focus = selected and a.pad_column == pad
                    key = a.settings.label(ACTIONS[i], pad)
                    if focus:
                        c.box(x - 100, y - 16, 200, 32, ORANGE)
                    c.text(
                        "PRESS INPUT" if focus and a.binding else key,
                        x,
                        y,
                        16,
                        DARK if focus else WHITE,
                        "mono",
                        "center",
                        max_w=192,
                    )
            elif not bindings:
                if i < len(LEVELS):
                    value = getattr(a.settings, LEVELS[i])
                    for bar in range(10):
                        c.box(690 + bar * 25, y - 5, 20, 10, TEAL if bar < value else LINE)
                    c.mono(f"{value * 10}%", 1015, y, WHITE, 16, "right")
                elif i == len(LEVELS):
                    c.mono("ON" if a.settings.reduced else "OFF", 1015, y, TEAL, 16, "right")
                elif choice in ("Story scenes", "Auto fire", "Adaptive hints"):
                    on = {
                        "Story scenes": a.settings.story,
                        "Auto fire": a.settings.auto_fire,
                        "Adaptive hints": a.settings.hints,
                    }[choice]
                    c.mono("ON" if on else "OFF", 1015, y, TEAL, 16, "right")
                elif choice == "Diagnostics":
                    c.mono(
                        "ON  >" if a.diagnostics.active else "OFF  >", 1015, y, TEAL, 16, "right"
                    )
                elif choice == "Flight assists":
                    c.mono(
                        "ASSISTED  >" if a.settings.assisted else ">", 1015, y, TEAL, 16, "right"
                    )
                elif choice == "Remap controls":
                    c.mono(">", 1015, y, TEAL, 18, "right")
        c.line((228, 620), (1053, 620), LINE)
        if a.binding:
            c.text(
                "Press a new control to bind. Conflicts swap. Press Esc to cancel.",
                230,
                660,
                18,
                GOLD,
            )
        else:
            end = c.key(
                self.key("left") + " / " + self.key("right"),
                230,
                658,
                "Device" if bindings else "Adjust",
            )
            end = c.key(self.key("fire"), end, 658, "Select")
            c.key(self.key("pause"), end, 658, "Back")

    def _guide(self, g: Game) -> bool:
        a = self.a
        return (
            g.mission < len(MISSIONS)
            and (g.mission != 0 or not a.progress.cleared)
            and a.settings.hints
            and a.campaign_flight
            and not a.tactics
        )

    def hint(self, g: Game) -> str:
        ch = self.a.challenges
        if isinstance(g, Elite) and not g.beam:
            for unit in g.units:
                if unit.aim and unit.owner == 0:
                    return "Pincer locked on you. Dodge off the marked lines."
            if g.mission == 1 and g.mines and not g.crossed and g.tick < g.cross_end:
                return "Clear the mine or cross right after the blast."
            if g.opened and any(u.cover for u in g.units):
                return "Shoot the generator to the right of the shield."
        if ch.mode and not self.a.tactics and not g.opened:
            expired = not coverage(g.echoes, g.tick + 1 - g.sync)
            if expired or (g.mission == 1 and not g.crossed and g.tick >= g.cross_end):
                if ch.spares:
                    return "Missed link. Pause to use a spare ship."
                return "Missed link. Pause and restart the run."
        if (
            g.barrage
            and not (g.flank_danger or g.beam or g.hunter or g.mirror_lanes)
            and any(abs(lane.x_at(g.pilot.y) - g.pilot.x) < 24 for lane in g.barrage)
        ):
            return "Wing guns! Move between the dashed lines."
        if (practice := self.a.tactics) and practice.moment:
            return danger_hint(g) or (practice.moment.hint(g) if practice.guidance else "")
        return plan_hint(
            g,
            last=self.a.tactics is None and self.a.rewinds_left == 0,
            fire=self.key("fire"),
            auto=self.a.settings.auto_fire,
            takeover=self.a.tactics is not None,
            guide=self._guide(g),
            rewind=self.key("rewind"),
            speed=self.a.flight_speed,
            key=self.key,
        )

    def moment_status(self) -> str:
        practice = self.a.tactics
        assert practice and practice.moment
        return f"PRACTICE  /  {practice.percent}%  /  END {practice.moment.end / HZ:.2f} s"

    def moment_controls(self, g: Game) -> None:
        c = self.c
        end = c.key(self.key("rewind"), 23, 695, "Retry moment")
        end = c.key(self.key("pause"), end, 695, "Pause")
        if cue := self.hint(g):
            c.text(cue, end, 695, 18, GOLD, max_w=898 - end)

    def hud(self, g: Game) -> None:
        c = self.c
        c.shade(220, DARK, 0, 0, 1280, 64)
        c.box(0, 63, 1280, 1, LINE)
        c.box(0, 63, 1280 * g.tick / LIMIT, 1, ORANGE)
        c.text(stamp(g.tick), 23, 30, 31, GOLD if g.tick > 50 * HZ else WHITE, "display")
        c.mono("/ 60s", 150, 34, DIM, 14)
        c.box(219, 16, 1, 32, LINE)
        mode = "PRACTICE" if self.a.academy.practice else f"0{g.mission + 1}"
        status = f"{mode}  /  FLIGHT {self.a.flight_no:02}"
        ch = self.a.challenges
        practice = self.a.tactics
        if isinstance(g, Elite):
            tag = "TAKEOVER  /  UNSCORED" if practice else f"ELITE {g.mission + 1:02}"
            status = f"{tag}  /  {g.phase.upper()}"
        elif practice and practice.moment:
            status = self.moment_status()
        elif practice:
            status = f"TAKEOVER  /  {MISSIONS[g.mission].name.upper()}  /  UNSCORED"
        elif ch.mode == challenges.DAILY:
            status = f"DAILY  /  {MISSIONS[g.mission].name.upper()}"
        elif ch.mode == challenges.RUSH:
            status = f"BOSS {g.mission + 1}/5  /  {ch.spares} SPARE  /  {clock(ch.ticks + g.tick)}"
        elif self.a.settings.assisted and self.a.campaign_flight and not ch.mode:
            status += f"  /  ASSIST {self.a.flight_speed}%"
        if self.a.reference and not practice:
            status += f"  /  PB {stamp(self.a.reference.duration)}"
        if g.difficulty == 0:
            status += f"  /  SHIELD {g.shields}"
        if self.a.rewinds_left is not None and not practice:
            left = self.a.rewinds_left
            status += (
                "  /  FINAL FLIGHT"
                if not left
                else "  /  LAST REWIND"
                if left == 1
                else f"  /  {left} REWINDS"
            )
        if g.jammed:
            status += "  /  JAMMED"
        color = GOLD if g.jammed or self.a.rewinds_left in (0, 1) else TEAL
        c.text(status, 239, 20, 12, color, "mono", tracking=1, max_w=456)
        hint = practice.moment.goal if practice and practice.moment else self.hint(g)
        c.text(hint, 239, 42, 18, GOLD if g.beam or g.mirror_lanes else WHITE, max_w=456)
        for i in range(3):
            x = 720 + i * 184
            tr = g.echoes[i] if i < len(g.echoes) else None
            col = ECHO[i + 1] if tr and g.tick < tr.duration else DIM
            c.stripes(x, 23, col, i + 1, 8)
            c.mono(f"E{i + 1}", x + 22, 23, col, 13)
            c.box(x, 41, 159, 3, LINE)
            if tr:
                route = sustained_relay(tr)
                side = route[1][0].upper() + "   " if route else ""
                c.mono(f"{side}{tr.duration / HZ:.1f} s", x + 158, 23, col, 13, "right")
                c.box(x, 41, 159 * tr.duration / LIMIT, 3, col)
                for marker in {
                    int(tick * 159 / LIMIT) for tick, kind in tr.hits if kind in ("left", "right")
                }:
                    c.box(x + marker, 38, 1, 9, GOLD)
            else:
                c.mono("EMPTY", x + 158, 23, (111, 137, 158), 12, "right")
            c.box(x + 159 * g.tick / LIMIT, 36, 1, 13, WHITE)
        c.shade(213, DARK, 0, 671, 1280, 49)
        call = (
            self.a.radio.message(g)
            if not practice
            and self.a.settings.story
            and not self.a.academy.practice
            and not isinstance(g, Elite)
            else None
        )
        # During a transmission, reserve the entire left and center for captions.
        # Even long remapped key names cannot push the text off the display.
        end = 23.0
        if practice and practice.moment:
            self.moment_controls(g)
        elif practice:
            end = c.key(self.key("rewind"), 23, 695, "Retry from takeover")
            end = c.key(self.key("pause"), end, 695, "Pause / leave")
        elif ch.mode:
            if ch.mode == challenges.DAILY:
                daily = ch.daily
                c.mono(
                    "DAILY   /   " + daily.status(g).upper(),
                    24,
                    695,
                    TEAL if daily.meets_goal(g) else GOLD,
                    15,
                )
            else:
                c.mono(f"RUSH   /   {MISSIONS[g.mission].name.upper()}", 24, 695, TEAL, 15)
            c.key(self.key("pause"), 476, 695, "Pause")
        elif call:
            speaker, text = call
            c.mono(speaker, 24, 695, GOLD if speaker == "MARA" else TEAL, 15)
            c.text(text, 88, 695, 19, WHITE, max_w=802)
        else:
            for key, txt in (
                ("fire", "Hold to stop" if self.a.settings.auto_fire else "Fire"),
                ("focus", "Focus"),
                ("rewind", "End flight" if self.a.rewinds_left == 0 else "Hold to rewind"),
                ("pause", "Pause"),
            ):
                end = c.key(self.key(key), end, 695, txt)
        if isinstance(g, Elite) and g.threat:
            c.text(
                g.threat, (end + 880) / 2, 695, 16, GOLD, "mono", "center", max_w=max(90, 880 - end)
            )
        if g.beam:
            status = (
                "DODGE THE SWEEP" if g.beam.active else f"BEAM IN {2 * (1 - g.beam.charge):.1f} s"
            )
            c.mono(status, 1255, 695, GOLD, 16, "right")
        elif g.barrage:
            seconds = min(lane.remaining for lane in g.barrage) / HZ
            c.mono(
                f"{fleet.PATTERNS[g.mission].upper()}   /   {seconds:.2f} s",
                1255,
                695,
                GOLD,
                15,
                "right",
            )
        elif g.tick > 50 * HZ:
            c.mono(
                f"{DEADLINES[g.mission]}   /   {(LIMIT - g.tick) / HZ:.1f} s",
                1255,
                695,
                ORANGE,
                16,
                "right",
            )
        elif g.opened:
            c.mono("ARMOR OPEN   /   CORE " + str(g.core_hp) + " HP", 1255, 695, TEAL, 14, "right")
        else:
            c.mono(
                MISSIONS[g.mission].name.upper()
                + "   /   "
                + (
                    ("LINK ALL THREE" if g.mission == 2 else "LINK RELAYS")
                    if g.tick >= OPEN
                    else "RELAYS AT 16 s"
                ),
                1255,
                695,
                DIM,
                14,
                "right",
            )

    def _track(self, tr: Track | None, idx: int, y: int, selected: bool) -> None:
        c = self.c
        x = 688
        color = ECHO[idx]
        if selected:
            c.box(x - 10, y - 6, 511, 91, (22, 39, 52))
            c.box(x - 10, y - 6, 4, 91, ORANGE)
        c.box(x, y, 135, 77, (7, 19, 32))
        c.box(x, y, 135, 77, LINE, 1)
        c.mono("NEW" if not idx else f"ECHO {idx}", x + 160, y + 19, color, 16)
        if not tr:
            c.mono("EMPTY", x + 470, y + 19, DIM, 14, "right")
            return
        points = [px(x + p.x * 0.105, y + p.y * 0.105) for p in tr.poses[::4]]
        if len(points) > 1:
            pg.draw.aalines(c.screen, color, False, points)
        if tr.poses:
            p = tr.poses[-1]
            c.diamond(x + p.x * 0.105, y + p.y * 0.105, 3, color)
        c.mono(stamp(tr.duration) + " s", x + 470, y + 19, WHITE, 16, "right")
        hits = dict[str, int]()
        for tick, kind in tr.hits:
            hits.setdefault(kind, tick)
        tags = [f"{key.upper()} {value / HZ:.1f}s" for key, value in hits.items() if key != "kill"]
        kills = sum(1 for _, kind in tr.hits if kind == "kill")
        tag = "    ".join(tags) if tags else f"Fighters down  /  {kills}"
        if wing := coverage((tr,)):
            tag = f"{wing[2].upper()}  /  {interval(*wing[:2])}"
        c.text(tag, x + 160, y + 54, 16, DIM, "mono", max_w=320)

    def retry(self) -> None:
        a, c = self.a, self.c
        g = a.game
        reason = {
            "hit": "COPY STRIKE"
            if g.mirror_hit
            else "WING BARRAGE"
            if g.fatal_source == "barrage"
            else "PILOT DOWN",
            "strike": "HUNTER STRIKE",
            "beam": "BEAM STRIKE",
            "rewind": "REWOUND",
            "convoy": "KESTREL LOST",
        }
        title = TIMEOUTS[g.mission] if g.outcome == "timeout" else reason[g.outcome]
        header = f"FLIGHT {a.flight_no:02}    /    {stamp(g.tick)} s"
        if a.campaign_flight and a.settings.assisted and a.rewinds_left != 0:
            header += f"   /   NEXT FLIGHT {a.next_speed}%"
        c.heading(header, title, 86, 96)
        if a.options()[a.selection] == "End practice":
            lines = ("Return to the practice simulator.", "Your campaign progress stays unchanged.")
        elif a.options()[a.selection] == "End sortie":
            lines = (
                "End this sortie and clear the squadron.",
                "Your best flight and campaign progress are safe.",
            )
        else:
            lines = next_plan(g, a.next_echoes(), a.rewinds_left)
        for i, line in enumerate(lines):
            c.text(line, 88, 222 + 32 * i, 21, WHITE if not i else TEAL, max_w=550)
        if tip := a.advice:
            c.text(tip, 88, 292, 17, GOLD, max_w=560)
        full = len(g.echoes) == 3
        c.mono(
            "LAST REWIND   /   FINAL FLIGHT NEXT"
            if a.rewinds_left == 1
            else f"REWINDS LEFT   /   {a.rewinds_left}"
            if a.rewinds_left is not None
            else "SLOTS FULL   /   REPLACE OR DISCARD"
            if full
            else "SQUADRON   /   NEXT FLIGHT",
            688,
            112,
            TEAL,
            15,
        )
        for i in range(3):
            tr = g.echoes[i] if i < len(g.echoes) else None
            new = not full and i == len(g.echoes) and a.rewinds_left != 0
            self._track(
                g.track if new else tr,
                i + 1,
                164 + 111 * i,
                a.selection == i + 1 and a.rewinds_left != 0 if full else new and a.selection == 0,
            )
        if full:
            self._track(g.track, 0, 510, a.selection == 0 and a.rewinds_left != 0)
        elif self._guide(g) and a.selection < 2 and a.rewinds_left != 0 and not g.opened:
            evidence, detail = flight_evidence(g)
            c.text(evidence, 688, 529, 19, DIM, max_w=510)
            if not g.mission and a.selection == 1:
                detail = (
                    "Keep your saved echoes." if g.echoes else "Start again with all slots free."
                )
            elif not g.mission and not g.track.relay_windows:
                detail = f"Press {self.key('down')}. Discard & fly keeps the slot free."
            c.text(detail, 688, 559, 19, DIM, max_w=510)
        else:
            c.text("Your echo repeats your movement and shots.", 688, 529, 19, DIM)
            c.text("Shots keep flying after your echo fades.", 688, 559, 19, DIM)
        if not full and not g.mission and self._guide(g):
            if tip and g.difficulty and g.outcome in ("hit", "beam"):
                change = self.key("left" if g.difficulty == 1 else "right")
                extra = f"For two shields, end sortie. In Campaign, press {change} for Story."
            elif tip:
                extra = "For guided practice, end sortie and open Flight Academy."
            elif not g.echoes and g.outcome in ("hit", "beam"):
                hold = REWIND / HZ * 100 / a.next_speed
                extra = f"You can rewind before a hit. Hold {self.key('rewind')} for {hold:g} s."
            elif (
                a.selection == 0
                and g.track.relay_windows
                and not g.opened
                and coverage(g.echoes)
                and not paired_window((*g.echoes, g.track))
            ):
                extra = f"Press {self.key('down')} for Discard & fly. Keep your saved echo."
            else:
                extra = ""
            if extra:
                c.text(extra, 688, 608, 17, GOLD, max_w=510)
        self.menu(80, 342, 394, 53)
        if not a.academy.practice and a.settings.story and a.radio.loss[1]:
            speaker, message = a.radio.loss
            y = 610 if full else 543
            if speaker == "MARA":
                c.mono("MARA  /  LAST TRANSMISSION", 88, y - 17, GOLD, 13)
            else:
                c.mono("KIT  /  FLIGHT LOG", 88, y - 17, TEAL, 13)
            c.text(message, 88, min(y + 6, 609), 18, WHITE, max_w=540)
        if a.moment:
            c.line((44, 631), (1236, 631), LINE)
            review.key_row(
                self,
                [
                    ("up down", "Navigate"),
                    ("fire", "Select"),
                    ("right", "Practice this moment"),
                    ("focus", "Flight analysis"),
                    ("rewind", "Slow replay"),
                ],
                664,
                accent="right",
            )
        else:
            self.footer()
            end = c.key(self.key("focus"), 713, 664, "Flight analysis")
            c.key(self.key("rewind"), end, 664, "Slow replay")

    def debrief(self) -> None:
        a, c = self.a, self.c
        g = a.game
        m = MISSIONS[g.mission]
        c.heading(m.result.upper() + "   /   86 SAFE", m.target.upper() + " DESTROYED", 87, 89)
        if a.ending:
            c.text(RESOLUTIONS[a.ending], 90, 192, 20, GOLD)
        if a.award:
            c.mono("GRADE", 363, 240, TEAL, 15)
            c.text(a.award.grade, 362, 297, 55, GOLD, "display")
            formation = "2 ECHOES" if g.mission == 2 else "1 ECHO"
            criteria = ("CLEAR BY 35 s", "CLEAR BY 28 s", "LINK BY 17.5 s", formation)
            for n, (yes, goal) in enumerate(zip(a.award.marks, criteria, strict=True)):
                y = 243 + n * 33
                c.diamond(448, y, 6, GOLD if yes else DIM, 0 if yes else 2)
                c.mono(goal, 465, y, WHITE if yes else DIM, 13)
            medals = "   /   ".join(
                ("NEW " if m in a.award.new_medals else "") + m.upper() for m in a.award.medals
            )
            c.text(
                medals or "NO MEDALS THIS FLIGHT", 1195, 188, 16, TEAL, "mono", "right", max_w=545
            )
            if a.unlocked:
                c.mono(f"NEW IN HANGAR   /   {a.unlocked.upper()}", 1195, 113, GOLD, 15, "right")
            else:
                c.mono(
                    f"{a.pilot.title.upper()}   /   {a.pilot.total} OF 15 MEDALS",
                    1195,
                    113,
                    GOLD,
                    15,
                    "right",
                )
            if a.rival:
                delta = (g.tick - a.rival.duration) / HZ
                c.mono(
                    f"{delta:+.2f} s  VS PRIOR BEST",
                    1195,
                    600,
                    TEAL if delta <= 0 else DIM,
                    14,
                    "right",
                )
        if a.settings.assisted:
            c.mono("ASSISTED   /   NO MEDALS", 1195, 113, GOLD, 15, "right")
        c.mono("NEW BEST" if a.record else "CLEAR TIME", 92, 240, TEAL, 15)
        c.text(stamp(g.tick) + " s", 88, 297, 55, WHITE, "display")
        slots = "1 ECHO" if len(g.echoes) == 1 else f"{len(g.echoes)} ECHOES"
        flights = "1 FLIGHT" if a.flight_no == 1 else f"{a.flight_no} FLIGHTS"
        c.mono(f"{flights}    /    {slots}", 92, 359, DIM, 14)
        self.menu(85, 424, 397, 47 if len(a.options()) > 4 else 53)
        for x, text in (
            (621, "SHIP"),
            (781, "KILLS"),
            (875, "RELAY"),
            (978, "TURRET"),
            (1090, "CORE"),
        ):
            c.mono(text, x, 242, TEAL, 14)
        for i, stats in enumerate(g.stats):
            y = 297 + i * 61
            c.line((620, y - 31), (1185, y - 31), LINE)
            c.text("PILOT" if i == 0 else f"ECHO {i}", 622, y, 19, ECHO[i], "display")
            for x, n in (
                (781, stats.kills),
                (875, stats.left + stats.right),
                (978, stats.turret),
                (1090, stats.core),
            ):
                c.mono(str(n), x, y, WHITE, 20)
        c.text("Relay, turret and core columns count hits.", 622, 561, 17, DIM)
        self.footer(True)

    def rescue(self, g: Convoy) -> None:
        a, c = self.a, self.c
        c.heading("THE CONVOY   /   12 RETURNED   /   86 SAFE", "KESTREL DOCKED", 87, 89)
        c.mono("NEW BEST" if a.record else "HULL REMAINING", 90, 214, MINT, 16, tracking=2)
        c.text(f"{g.hull} / {g.max_hull}", 87, 274, 54, WHITE, "display")
        for i in range(g.max_hull):
            c.box(92 + i * 52, 323, 47, 9, MINT if i < g.hull else LINE)
        rule = "Assisted record" if a.settings.assisted else "Best hull wins"
        c.text(f"{rule}. Fewer echoes break ties.", 90, 368, 18, DIM)
        if a.best:
            c.mono(
                f"BEST   /   {a.best.hull} HULL   /   {len(a.best.echoes)} ECHOES",
                1192,
                104,
                MINT,
                15,
                "right",
            )
        self.menu(85, 427, 397, 53)
        t = 0 if a.settings.reduced else a.page_time
        kestrel(c, 888, 226 + 4 * sin(t), 2.9, t)
        c.mono("FLIGHT", 602, 370, TEAL, 14)
        c.mono("KILLS", 1190, 370, TEAL, 14, "right")
        for i, track in enumerate((g.track, *g.echoes)):
            y = 408 + i * 53
            c.mono("PILOT" if not i else f"ECHO {i}", 602, y, ECHO[i], 16)
            c.box(705, y - 3, 323, 6, LINE)
            x = 705 + 323 * track.duration / LIMIT
            c.box(705, y - 3, x - 705, 6, ECHO[i])
            c.diamond(x, y, 6, ECHO[i])
            c.mono(f"{track.duration / HZ:.1f} s", 1112, y, WHITE, 15, "right")
            c.mono(str(g.stats[i].kills), 1190, y, WHITE, 17, "right")
        self.footer(True)
