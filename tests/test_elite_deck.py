"""Fly Elite encounters through the desktop menus without changing campaign saves."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import MISSIONS, best_file
from echo.challenges import ELITE
from echo.elite import Elite
from echo.replay import Replay
from echo.sim import HZ, Input
from tests.test_academy import choose, rewind
from tests.test_app import key, tap
from tests.test_elite import clear, controls
from tests.test_missions import campaign_clear, campaign_inputs

pytestmark = pytest.mark.usefixtures("desktop")


def enter(a: App) -> None:
    choose(a, "Challenges")
    choose(a, ELITE)
    assert a.page == "elite"


def press(a: App, c: Input) -> None:
    pressed = (
        c.dy < 0,
        c.dy > 0,
        c.dx < 0,
        c.dx > 0,
        c.fire != a.settings.auto_fire,
        c.focus,
        c.rewind,
    )
    for code, down in zip(a.settings.keys, pressed):
        if (code in a.controls.held) != down:
            key(a, code, down)
    a.advance(1 / HZ)


def fly(a: App) -> None:
    g = a.game
    assert isinstance(g, Elite)
    while a.page == "play":
        press(a, controls(g))
        if g.tick in (4 * HZ, 13 * HZ, 17 * HZ, 22 * HZ):
            a.draw()
    for code in a.settings.keys:
        key(a, code, False)
    assert a.page == "elite_result" and g.outcome == "won"
    a.draw()


@pytest.mark.parametrize("level", range(3))
def test_keyboard_rematches_and_bests(tmp_path: Path, level: int) -> None:
    a = App(tmp_path)
    a.settings.auto_fire = level == 0
    a.settings.reduced = level == 2
    enter(a)
    if level != 1:
        tap(a, pg.K_LEFT if level == 0 else pg.K_RIGHT)
    assert a.elite.level == level and a.settings.difficulty == 1
    for m in range(len(MISSIONS)):
        assert a.page == "elite" and a.selection == m
        a.draw()
        tap(a, pg.K_z)
        assert a.page == "play" and a.rewinds_left is None and not a.challenges.mode
        assert len(a.game.echoes) == (2 if m == 2 else 1)
        fly(a)
        assert a.elite.record and a.flight_no == 1
        assert a.elite.best(m) == Replay.load(a.elite.path(m, level))
        if m < len(MISSIONS) - 1:
            choose(a, "Next encounter")
        else:
            assert "Next encounter" not in a.options()
            choose(a, "Review flight")
            assert a.playback and isinstance(a.playback.game, Elite)
            tap(a, pg.K_ESCAPE)
            choose(a, "Elite briefing")
    a.load_profile(tmp_path)
    enter(a)
    if level != 1:
        tap(a, pg.K_LEFT if level == 0 else pg.K_RIGHT)
    tap(a, pg.K_r)
    assert a.tactics and a.page == "review" and isinstance(a.tactics.pb.game, Elite)
    tap(a, pg.K_ESCAPE)
    assert a.page == "elite" and not a.progress.cleared and not a.pilot.missions
    assert list(tmp_path.iterdir()) == [tmp_path / "elite"]


def test_build_both_wings_from_scratch(tmp_path: Path) -> None:
    a = App(tmp_path)
    enter(a)
    tap(a, pg.K_x)
    choose(a, "The Graveyard")
    for wing in range(2):
        g = a.game
        assert isinstance(g, Elite) and len(g.echoes) == wing
        while a.page == "play":
            c = campaign_inputs(2, wing, g.tick)
            if any(u.aim and not u.owner and g.tick < u.arrive + HZ // 4 for u in g.units):
                c = c._replace(dy=1, focus=False)
            press(a, c)
        for code in a.settings.keys:
            key(a, code, False)
        assert g.outcome == "rewind"
        choose(a, "Save echo & fly")
        assert a.game.echoes[wing] is g.track
    fly(a)
    assert a.flight_no == 3 and a.elite.record
    assert a.elite.best(2) == Replay.from_game(a.game)


def test_custom_recordings_replacement_pause_and_exit(tmp_path: Path) -> None:
    a = App(tmp_path)
    enter(a)
    tap(a, pg.K_x)
    tap(a, pg.K_z)
    assert isinstance(a.game, Elite) and not a.game.echoes
    for i in range(3):
        rewind(a)
        assert a.game.outcome == "rewind"
        choose(a, "Save echo & fly")
        assert len(a.game.echoes) == i + 1
    rewind(a)
    track = a.game.track
    tap(a, pg.K_r)
    assert a.tactics and a.tactics.instant
    tap(a, pg.K_ESCAPE)
    choose(a, "Replace echo 2")
    assert a.game.echoes[1] is track
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    assert a.page == "pause"
    choose(a, "Settings")
    tap(a, pg.K_ESCAPE)
    choose(a, "Reset formation")
    assert not a.game.echoes and a.flight_no == 1
    tap(a, pg.K_ESCAPE)
    choose(a, "Elite briefing")
    tap(a, pg.K_x)
    tap(a, pg.K_z)
    a.advance(30)
    assert a.page == "elite_result" and a.game.outcome == "hit"
    old = a.game.echoes
    choose(a, "Discard & fly")
    assert a.game.echoes == old and a.flight_no == 2
    tap(a, pg.K_ESCAPE)
    choose(a, "Elite briefing")
    tap(a, pg.K_ESCAPE)
    assert a.page == "challenges" and a.options()[a.selection] == ELITE
    tap(a, pg.K_ESCAPE)
    assert a.page == "title" and not isinstance(a.game, Elite)
    assert not any(tmp_path.iterdir())


def test_ghost_and_profile_isolation(tmp_path: Path) -> None:
    a = App(tmp_path)
    source = Replay.from_game(clear(0, 1))
    path = a.elite.path(0, 1)
    source.save(path)
    a.load_profile(tmp_path)
    enter(a)
    a.pilot.ghost = True
    tap(a, pg.K_z)
    assert a.reference and a.rival == source and len(a.game.echoes) == 1
    fly(a)
    assert not a.elite.record
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    a.start_guest()
    enter(a)
    assert not a.elite.best(0)
    tap(a, pg.K_z)
    assert not a.rival and not a.logging_flight
    a.end_guest()
    assert a.elite.best(0) == source


def test_wrong_rules_and_corrupted_replays_do_not_unlock_or_migrate(tmp_path: Path) -> None:
    a = App(tmp_path)
    elite = Replay.from_game(clear(0, 1))
    elite.save(best_file(tmp_path, 0, 1))
    Replay.from_game(campaign_clear(0)).save(a.elite.path(0, 1))
    elite.save(a.elite.path(1, 1))
    a.elite.path(2, 1).write_bytes(b"missing data")
    a.load_profile(tmp_path)
    enter(a)
    assert a.best is None and not a.pilot.missions and not a.progress.cleared
    assert all(a.elite.best(i) is None for i in range(3))
    tap(a, pg.K_ESCAPE)
    choose(a, "Pilot record")
    tap(a, pg.K_z)
    assert a.page == "records"
