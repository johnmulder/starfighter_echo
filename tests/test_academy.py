"""Reach the Academy from the title and leave it with the same campaign."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import MISSIONS, Progress
from echo.controls import Settings
from echo.reports import load_report, report_paths
from echo.sim import HZ, OPEN, REWIND, SYNC
from echo.training import CROSSING, SAVE
from tests.test_app import key, tap
from tests.test_campaign_flow import fly, launch
from tests.test_missions import campaign_inputs

pytestmark = pytest.mark.usefixtures("desktop")


def choose(app: App, name: str) -> None:
    index = app.options().index(name)
    for _ in range((index - app.selection) % len(app.options())):
        tap(app, pg.K_DOWN)
    app.draw()
    tap(app, pg.K_z)


def rewind(app: App) -> None:
    key(app, pg.K_r)
    app.advance(REWIND / HZ)
    key(app, pg.K_r, False)
    app.advance(0.6)


def test_lessons_hand_off_personal_track_and_only_save_training(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.activate("How to play")
    tap(a, pg.K_x)
    assert a.page == "academy"
    choose(a, "Flight controls")
    for i, side in enumerate((pg.K_LEFT, pg.K_LEFT, pg.K_RIGHT)):
        assert a.page == "play"
        key(a, side)
        key(a, pg.K_z)
        # Vary the saved path so the instructor's stock recording cannot pass.
        a.advance((CROSSING - 3) / HZ)
        key(a, side, False)
        key(a, pg.K_x)
        a.draw()
        if i == 1:
            a.advance(16)
            rewind(a)
        else:
            a.advance(20)
        for k in (pg.K_z, pg.K_x):
            key(a, k, False)
        assert a.page == "lesson_result" and a.academy.drill and a.academy.drill.passed
        if i == 0:
            choose(a, "Next lesson")
        if i == 1:
            recorded = a.game.track
            choose(a, "Save echo & link")
            assert a.game.echoes[0] is recorded
    assert a.game.opened and a.game.peak_sync == SYNC
    assert Settings.load(a.settings_path).lessons == [0, 1, 2]
    assert list(tmp_path.iterdir()) == [a.settings_path]
    choose(a, "Practice Split Gate")
    tap(a, pg.K_z)
    assert a.academy.practice and not a.academy.drill
    assert len(a.game.echoes) == 1
    tap(a, pg.K_ESCAPE)
    choose(a, "Change encounter")
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    assert a.page == "brief" and not a.mission


def test_lesson_pause_retry_and_demo_seek(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    choose(a, "Flight Academy")
    choose(a, "Record a wing")
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    a.advance(2)
    assert a.page == "pause" and not a.game.tick
    choose(a, "Restart lesson")
    rewind(a)
    assert a.page == "lesson_result" and not a.settings.lessons
    choose(a, "Retry lesson")
    tap(a, pg.K_ESCAPE)
    choose(a, "Flight Academy")
    choose(a, "Watch demonstration")
    demo = a.academy.demo
    assert demo and demo.paused
    a.advance(2)
    assert not demo.tick
    tap(a, pg.K_z)
    a.advance(SAVE / HZ - 1)
    assert not demo.game.echoes
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    assert demo.paused
    tap(a, pg.K_RIGHT)
    assert len(demo.game.echoes) == 1 and demo.game.tick == HZ
    tap(a, pg.K_LEFT)
    assert not demo.game.echoes and demo.paused
    tap(a, pg.K_z)
    a.advance((HZ + OPEN + SYNC) / HZ)
    a.draw()
    assert demo.game.opened and demo.game.echoes[0].cause == "rewind"
    a.advance(20)
    assert demo.paused and demo.game.outcome == "won"
    for cue in (0, *demo.cues):
        tap(a, pg.K_x)
        assert demo.paused and demo.tick == cue
        a.draw()
        if cue == SAVE + OPEN + SYNC // 2:
            assert 0 < demo.game.sync < SYNC
    tap(a, pg.K_z)
    assert not demo.tick and not demo.paused
    tap(a, pg.K_ESCAPE)
    assert not list(tmp_path.iterdir()) and a.page == "academy"


def test_all_prepared_encounters_are_winnable_without_writing_campaign(tmp_path: Path) -> None:
    a = App(tmp_path)
    choose(a, "Flight Academy")
    choose(a, "Practice simulator")
    for difficulty in (1, 2, 0):
        if difficulty != 1:
            tap(a, pg.K_RIGHT)
        for m in range(6):
            if m == 5:
                tap(a, pg.K_x)
                tap(a, pg.K_x)
            mission = min(m, 4)
            choose(a, MISSIONS[mission].name)
            g = a.game
            assert (g.mission, g.difficulty) == (mission, difficulty)
            assert a.rewinds_left is None and len(g.echoes) == (2 if mission == 2 else 1)
            assert g.silent_copy == (m == 5)
            while a.page == "play":
                c = campaign_inputs(mission, len(g.echoes), g.tick, difficulty, silent=m == 5)
                for code, down in (
                    (pg.K_LEFT, c.dx < 0),
                    (pg.K_RIGHT, c.dx > 0),
                    (pg.K_UP, c.dy < 0),
                    (pg.K_z, c.fire),
                    (pg.K_x, c.focus),
                ):
                    if down != (code in a.controls.held):
                        key(a, code, down)
                a.advance(1 / 60)
            for k in tuple(a.controls.held):
                assert isinstance(k, int)
                key(a, k, False)
            assert a.page == "practice_clear" and g.outcome == "won"
            a.draw()
            tap(a, pg.K_ESCAPE)
    assert a.settings.difficulty == 1 and a.progress == Progress()
    assert not a.seen and not list(tmp_path.iterdir())


def test_practice_analysis_hints_and_return_to_campaign(tmp_path: Path) -> None:
    a = App(tmp_path)
    choose(a, "Flight Academy")
    choose(a, "Practice simulator")
    tap(a, pg.K_x)
    choose(a, "Fracture")
    assert not a.game.echoes and a.rewinds_left is None
    rewind(a)
    assert not a.advice
    tap(a, pg.K_z)
    rewind(a)
    assert a.advice
    tap(a, pg.K_DOWN)
    tap(a, pg.K_x)
    assert a.page == "analysis" and a.analysis_choice == "Discard & fly"
    a.draw()
    tap(a, pg.K_ESCAPE)
    assert a.page == "lost" and a.selection == 1
    tap(a, pg.K_z)
    assert len(a.game.echoes) == 1
    tap(a, pg.K_ESCAPE)
    choose(a, "Reset practice")
    assert a.page == "play" and not a.game.echoes and not a.advice
    rewind(a)
    tap(a, pg.K_ESCAPE)
    assert a.page == "practice"
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    choose(a, "Settings")
    choose(a, "Adaptive hints")
    assert not Settings.load(a.settings_path).hints
    tap(a, pg.K_ESCAPE)
    choose(a, "Launch sortie")
    assert a.page == "story" and a.story.clip == "intro" and not a.academy.training
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_z)
    rewind(a)
    choose(a, "Discard & fly")
    rewind(a)
    assert not a.advice and a.progress.rewinds == 2


def test_guest_playtest_restores_owner_and_counts_only_live_campaign(tmp_path: Path) -> None:
    Progress(cleared=4, rewinds=9, answered=True).save(tmp_path / "campaign.json")
    Settings(difficulty=2, lessons=[1], auto_fire=True).save(tmp_path / "settings.json")
    before = {p: p.read_bytes() for p in tmp_path.iterdir()}
    a = App(tmp_path)
    choose(a, "Flight Academy")
    choose(a, "Playtests")
    assert not (tmp_path / "playtests").exists()
    choose(a, "Start guest session")
    guest = a.folder
    assert guest != tmp_path and a.progress == Progress() and a.settings == Settings()
    choose(a, "Flight Academy")
    choose(a, "Practice simulator")
    choose(a, "Split Gate")
    a.advance(1)
    tap(a, pg.K_ESCAPE)
    choose(a, "Change encounter")
    for _ in range(2):
        tap(a, pg.K_ESCAPE)
    launch(a, 0)
    fly(a, 0)
    assert a.progress.cleared == 1 and a.best
    tap(a, pg.K_ESCAPE)
    choose(a, "End playtest")
    choose(a, "Finish session")
    assert not guest.exists() and a.page == "reports"
    a.draw()
    assert a.folder == tmp_path and a.settings.auto_fire and a.progress.rewinds == 9
    assert not a.best and a.report is None
    assert {p: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == before
    report = a.academy.view
    assert report and len(report.flights) == 3
    practice, left, linked = report.flights
    assert practice.practice and practice.outcome == "incomplete" and practice.ticks == HZ
    assert left.usable_wing == "left" and not left.practice and left.academy_used
    assert linked.changed_wings and linked.link_tick and linked.outcome == "won"
    tap(a, pg.K_ESCAPE)
    choose(a, "Start guest session")
    a.launch()
    a.advance(0.5)
    a.event(pg.event.Event(pg.QUIT))
    files = report_paths(tmp_path / "playtests")
    assert len(files) == 2 and files[1] == report.path
    last = load_report(files[0])
    assert last and last.flights[0].ticks == HZ // 2 and not a.folder.exists()


def test_guest_failure_does_not_start_or_write_into_home(tmp_path: Path) -> None:
    (tmp_path / "playtests").write_text("unrelated file")
    a = App(tmp_path)
    choose(a, "Flight Academy")
    choose(a, "Playtests")
    choose(a, "Start guest session")
    assert a.problem and a.page == "playtests" and a.guest is None and a.folder == tmp_path
