"""Play from the title with desktop events and reload the resulting score."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.sim import HZ, SPEED
from echo.trials import TRIALS, Trial
from tests.test_academy import choose, rewind
from tests.test_app import key, tap
from tests.test_trials import solve

pytestmark = pytest.mark.usefixtures("desktop")


def test_keyboard_record_and_clear(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.difficulty = 2
    choose(a, "Echo Trials")
    tap(a, pg.K_x)
    assert a.trials.hint
    tap(a, pg.K_RIGHT)
    assert a.selection == 1 and not a.trials.hint
    tap(a, pg.K_DOWN)
    assert a.selection == 4
    tap(a, pg.K_UP)
    tap(a, pg.K_LEFT)
    tap(a, pg.K_z)
    for i, code in enumerate((pg.K_LEFT, pg.K_RIGHT)):
        assert isinstance(a.game, Trial)
        assert a.game.index == 0 and len(a.game.echoes) == i and a.rewinds_left is None
        key(a, code)
        distance = abs(TRIALS[0].waves[0].targets[i] - 640)
        a.advance(round(distance * HZ / SPEED) / HZ)
        key(a, code, False)
        key(a, pg.K_z)
        key(a, pg.K_x)
        a.advance(3)
        a.draw()
        key(a, pg.K_z, False)
        key(a, pg.K_x, False)
        if not i:
            rewind(a)
            assert a.page == "trial_result" and a.game.outcome == "rewind"
            choose(a, "Save echo & fly")
    assert a.page == "trial_result" and a.game.outcome == "won"
    assert a.trials.record and a.game.medal
    first = a.game.rank
    choose(a, "Next trial")
    assert a.page == "trials" and a.selection == 1
    tap(a, pg.K_ESCAPE)
    assert a.page == "title" and a.options()[a.selection] == "Echo Trials"
    assert list(tmp_path.iterdir()) == [a.trials.path(0).parent]
    a.load_profile(tmp_path)
    choose(a, "Echo Trials")
    assert a.trials.bests[0].rank == first
    tap(a, pg.K_r)
    assert a.page == "review"
    tap(a, pg.K_ESCAPE)
    assert a.page == "trials"
    assert not a.progress.cleared and a.progress.rewinds == 0 and not a.pilot.missions


def test_trial_replace_pause_and_reset(tmp_path: Path) -> None:
    a = App(tmp_path)
    choose(a, "Echo Trials")
    a.draw()
    a.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=a.buttons[0][0].center))
    a.advance(30)
    assert a.page == "trial_result" and a.game.outcome == "timeout"
    choose(a, "Save echo & fly")
    rewind(a)
    new = a.game.track
    tap(a, pg.K_r)
    a.draw()
    tap(a, pg.K_ESCAPE)
    assert a.page == "trial_result" and a.game.track is new
    choose(a, "Replace echo 1")
    assert a.game.echoes == (new,)
    rewind(a)
    choose(a, "Discard & fly")
    assert a.game.echoes == (new,)
    tap(a, pg.K_ESCAPE)
    choose(a, "Settings")
    tap(a, pg.K_ESCAPE)
    choose(a, "Reset trial")
    assert not a.game.echoes and a.flight_no == 1
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    assert a.page == "pause"
    choose(a, "Trial board")
    assert a.page == "trials"
    assert not any(tmp_path.iterdir())


def test_trial_best_is_verified_and_isolated(tmp_path: Path) -> None:
    a = App(tmp_path)
    choose(a, "Echo Trials")
    for i in range(len(TRIALS)):
        assert a.selection == i
        tap(a, pg.K_z)
        a.game = solve(i)
        a.finish()
        assert a.trials.record
        a.draw()
        if i < len(TRIALS) - 1:
            choose(a, "Next trial")
        else:
            assert "Next trial" not in a.options()
            choose(a, "Trial board")
    a.trials.fly(0)
    a.game = solve(0)
    a.finish()
    assert not a.trials.record
    a.trials.path(1).write_bytes(a.trials.path(0).read_bytes())
    a.trials.path(2).write_bytes(b"damaged")
    a.load_profile(tmp_path)
    choose(a, "Echo Trials")
    assert set(a.trials.bests) == set(range(len(TRIALS))) - {1, 2}
    tap(a, pg.K_ESCAPE)
    a.start_guest()
    choose(a, "Echo Trials")
    assert not a.trials.bests
    tap(a, pg.K_z)
    a.advance(30)
    assert not a.logging_flight
    a.end_guest()
    a.trials.open()
    assert a.trials.bests[0].medal == 3
