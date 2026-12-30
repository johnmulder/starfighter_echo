"""Run the optional two-pass rehearsal without consuming campaign launches."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import Progress
from echo.sim import HZ, REWIND
from tests.test_academy import choose
from tests.test_app import key, tap
from tests.test_coaching import screen
from tests.test_first_flight import _fire_under_wing

pytestmark = pytest.mark.usefixtures("desktop")


def test_guide_protects_guest_and_uses_their_own_recording(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.start_guest()
    app.settings.story = False
    app.settings.reduced = True
    app.settings.auto_fire = True
    app.settings.bind(6, pg.K_BACKSPACE)
    choose(app, "Launch sortie")
    assert "Guided flight" in screen(app)
    key(app, pg.K_BACKSPACE)
    app.advance(1)
    assert app.game.tick == HZ and not app.game.rewind
    key(app, pg.K_BACKSPACE, False)
    tap(app, pg.K_ESCAPE)
    choose(app, "Restart lesson")
    _fire_under_wing(app, pg.K_LEFT)
    key(app, pg.K_BACKSPACE)
    app.advance(REWIND / HZ)
    key(app, pg.K_BACKSPACE, False)
    key(app, pg.K_x, False)
    saved = app.game.track
    assert app.page == "lesson_result"
    assert "ECHO READY TO SAVE" in screen(app)
    choose(app, "Save echo & fly")
    app.advance(30)
    assert app.page == "lesson_result" and not app.game.opened
    choose(app, "Retry lesson")
    assert app.game.echoes[0] is saved
    _fire_under_wing(app, pg.K_RIGHT)
    assert app.game.opened and app.page == "play"
    key(app, pg.K_x, False)
    key(app, pg.K_LEFT)
    app.advance(1.05)
    key(app, pg.K_LEFT, False)
    key(app, pg.K_x)
    app.advance(12)
    key(app, pg.K_x, False)
    assert app.game.outcome == "won" and app.page == "lesson_result"
    assert "REHEARSAL COMPLETE" in screen(app)
    assert app.options()[0] == "Flight plan"
    choose(app, "Flight plan")
    assert app.page == "brief" and not app.academy.training and not app.academy.recording
    assert app.progress == Progress() and not app.best and not app.settings.lessons
    assert app.report and not app.report.flights and app.report.activities["lesson"]
    choose(app, "Launch flight")
    assert app.flight_no == 1 and not app.game.echoes and not app.game.invulnerable
    assert len(app.report.flights) == 1 and app.report.flights[0].academy_used
    app.end_guest()


def test_guide_can_be_left_before_or_after_rewinding(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.activate("How to play")
    tap(app, pg.K_r)
    tap(app, pg.K_ESCAPE)
    choose(app, "Flight plan")
    assert app.page == "brief"
    tap(app, pg.K_r)
    key(app, pg.K_r)
    app.advance(REWIND / HZ)
    key(app, pg.K_r, False)
    assert app.page == "lesson_result" and "Save echo & fly" not in app.options()
    tap(app, pg.K_ESCAPE)
    assert app.page == "brief" and app.flight_no == 0
    tap(app, pg.K_z)
    assert app.page == "play" and not app.academy.training
