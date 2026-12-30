"""Complete the assisted campaign on a laptop keyboard at a 60 Hz display rate."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import DIFFICULTIES, MISSIONS, Progress, best_file, budget
from echo.controls import Settings
from echo.replay import Replay
from echo.sim import HZ, LIMIT, RELAYS
from tests.test_app import key, tap
from tests.test_missions import campaign_inputs


def _fly_pass(app: App, flight: int) -> None:
    game = app.game
    keys = (pg.K_LEFT, pg.K_RIGHT, pg.K_UP, pg.K_z, pg.K_x, pg.K_r)
    previous = None
    for _ in range(LIMIT * 60 * 100 // (HZ * app.flight_speed)):
        c = campaign_inputs(game.mission, flight, game.tick, game.difficulty, silent=True)
        # Release the arrow a few frames early so an assisted pass actually uses aim.
        if app.settings.aim and flight == 0 and c.dx and game.pilot.x <= RELAYS[0][0] + 12:
            c = c._replace(dx=0, focus=True)
        if previous != c:
            firing = c.fire != app.settings.auto_fire
            for code, down in zip(keys, (c.dx < 0, c.dx > 0, c.dy < 0, firing, c.focus, c.rewind)):
                if down != (code in app.controls.held):
                    key(app, code, down)
            previous = c
        app.advance(1 / 60)
        if app.page != "play":
            break
    for code in keys:
        key(app, code, False)
    assert game.outcome in ("rewind", "won"), (game.mission, flight, game.tick, game.outcome)
    if flight == 0:
        assert any(c.dx and c.focus for c in game.inputs) == app.settings.aim


@pytest.mark.usefixtures("desktop")
@pytest.mark.parametrize("difficulty", range(3), ids=DIFFICULTIES)
def test_assisted_campaign_clears_within_budget(tmp_path: Path, difficulty: int) -> None:
    Settings(speed=60, difficulty=difficulty, story=False, reduced=True).save(
        tmp_path / "settings.json"
    )
    app = App(tmp_path)
    for mission in range(len(MISSIONS)):
        # Rotate the three assist profiles so each mission sees each profile once.
        speed = (60, 80, 100)[(mission + difficulty) % 3]
        app.settings.adaptive = speed == 80
        app.settings.speed = 100 if app.settings.adaptive else speed
        app.settings.aim = app.settings.auto_fire = speed == 100
        tap(app, pg.K_z)
        assert app.page == "brief" and app.mission == mission
        tap(app, pg.K_z)
        if app.settings.adaptive:
            for _ in range(2):
                app.advance(60)
                assert app.page == "lost" and app.game.outcome == "hit"
                tap(app, pg.K_DOWN)
                assert app.options()[app.selection] == "Discard & fly"
                tap(app, pg.K_z)
        allowance = budget(mission, difficulty)
        recordings = 2 if mission == 2 else 1
        for flight in range(recordings + 1):
            assert app.page == "play" and app.flight_speed == speed
            assert len(app.game.echoes) == flight
            if allowance is not None:
                assert app.rewinds_left == allowance - app.sortie_losses - flight >= 0
            _fly_pass(app, flight)
            if flight < recordings:
                assert app.game.outcome == "rewind"
                tap(app, pg.K_z)
        assert app.game.outcome == "won" and app.game.opened
        if mission == len(MISSIONS) - 1:
            assert app.page == "choice" and app.game.silent_copy
            tap(app, pg.K_z)
        assert app.page == "won" and Progress.load(app.progress_path).cleared == mission + 1
        assert not app.award and not app.pilot.missions
        assert not best_file(tmp_path, mission, difficulty).exists()
        saved = Replay.load_clear(best_file(tmp_path / "assisted", mission, difficulty))
        assert saved and saved[0] == app.latest
        assert saved[1].opened == app.game.opened and saved[1].stats == app.game.stats
        tap(app, pg.K_ESCAPE)
