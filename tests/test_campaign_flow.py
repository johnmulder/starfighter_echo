"""Exercise the playable campaign through menus and keyboard events."""

from pathlib import Path
from shutil import copyfile

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import ENDINGS, MISSIONS, Progress, budget
from echo.graphics import ASSETS
from echo.sim import HZ, LIMIT, REWIND
from tests.test_app import key, tap
from tests.test_missions import campaign_inputs


def launch(app: App, mission: int) -> None:
    app.activate("Campaign")
    assert app.page == "campaign" and app.selection == mission
    assert app.options()[:5] == tuple(m.name for m in MISSIONS)
    app.draw()
    tap(app, pg.K_z)
    assert app.page == "story" and app.story.clip == MISSIONS[mission].clip
    app.draw()
    tap(app, pg.K_ESCAPE)
    assert app.page == "brief"
    app.draw()
    tap(app, pg.K_z)
    assert app.page == "play" and app.game.mission == mission


def fly(app: App, mission: int) -> None:
    keys = (pg.K_LEFT, pg.K_RIGHT, pg.K_z, pg.K_x, pg.K_r)
    for flight in range(3 if mission == 2 else 2):
        assert app.page == "play" and len(app.game.echoes) == flight
        for tick in range(LIMIT):
            c = campaign_inputs(mission, flight, tick)
            firing = c.fire and not app.settings.auto_fire
            for code, pressed in zip(keys, (c.dx < 0, c.dx > 0, firing, c.focus, c.rewind)):
                if pressed != (code in app.controls.held):
                    key(app, code, pressed)
            app.advance(1 / HZ)
            if tick == 4 * HZ:
                app.draw()
            if app.page != "play":
                break
        for code in keys:
            key(app, code, False)
        if app.page == "lost":
            assert app.game.outcome == "rewind"
            app.advance(0.6)
            tap(app, pg.K_z)
            if mission == 0:
                assert app.page == "story" and app.story.clip == "echo"
                tap(app, pg.K_ESCAPE)
    assert app.game.outcome == "won"
    app.advance(0.8)
    if mission == 0:
        assert app.page == "story" and app.story.clip == "home"
        tap(app, pg.K_ESCAPE)
    assert app.page == ("choice" if mission == 4 else "won")


def exhaust_rewinds(app: App) -> None:
    count = budget(app.game.mission, app.game.difficulty)
    assert count
    for attempt in range(count + 1):
        key(app, pg.K_r)
        app.advance(REWIND / HZ)
        key(app, pg.K_r, False)
        app.advance(0.6)
        assert app.page == "lost"
        assert (app.options()[0] == "Restart sortie") == (attempt == count)
        tap(app, pg.K_z)
    assert app.page == "play" and app.flight_no == 1 and not app.game.echoes


@pytest.mark.usefixtures("desktop")
def test_campaign_from_fresh_profile_through_both_endings(tmp_path: Path) -> None:
    app = App(tmp_path)
    assert app.progress.cleared == 0
    for mission in range(4):
        launch(app, mission)
        if mission == 3:
            exhaust_rewinds(app)
        fly(app, mission)
        assert app.progress.cleared == mission + 1
        tap(app, pg.K_ESCAPE)
        assert app.page == "title"

    for ending in ("burn", "keep"):
        app = App(tmp_path)
        assert app.progress.current == 4
        launch(app, 4)
        fly(app, 4)
        app.draw()
        for _ in range(app.options().index(ENDINGS[ending])):
            tap(app, pg.K_DOWN)
        tap(app, pg.K_z)
        assert app.page == "story" and app.story.clip == ending
        app.draw()
        tap(app, pg.K_ESCAPE)
        assert app.page == "won" and app.progress.cleared == 5
        assert ending in app.progress.endings
        tap(app, pg.K_ESCAPE)
        assert app.page == "title"
    assert set(App(tmp_path).progress.endings) == set(ENDINGS)


@pytest.mark.usefixtures("desktop")
def test_board_replay_log_and_legacy_unlock_across_difficulties(tmp_path: Path) -> None:
    copyfile(ASSETS / "story" / "approach.gz", tmp_path / "split-gate.gz")
    app = App(tmp_path)
    tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    assert app.page == "campaign" and app.selection == 1
    tap(app, pg.K_DOWN)
    for code in (pg.K_z, pg.K_x, pg.K_r):
        tap(app, code)
        assert app.page == "campaign"
    tap(app, pg.K_UP)
    tap(app, pg.K_x)
    assert app.page == "log" and app.mission == 1
    app.draw()
    tap(app, pg.K_ESCAPE)
    assert app.page == "campaign" and app.selection == 1
    tap(app, pg.K_LEFT)
    app = App(tmp_path)
    assert app.progress.current == 1 and app.settings.difficulty == 0
    app.activate("Campaign")
    tap(app, pg.K_UP)
    tap(app, pg.K_r)
    assert app.page == "campaign" and not app.best
    tap(app, pg.K_RIGHT)
    tap(app, pg.K_r)
    assert app.page == "review" and app.playback
    app.advance(3)
    tap(app, pg.K_LEFT)
    assert app.playback.game.tick < 3 * HZ
    tap(app, pg.K_ESCAPE)
    assert app.page == "campaign" and not app.selection


@pytest.mark.usefixtures("desktop")
def test_no_story_still_has_decision_and_automatic_fire(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.activate("Settings")
    for option in ("Story scenes", "Auto fire"):
        app.selection = app.options().index(option)
        tap(app, pg.K_z)
    app = App(tmp_path)
    assert app.settings.auto_fire and not app.settings.story
    app.progress.cleared = 4
    app.activate("Campaign")
    tap(app, pg.K_z)
    assert app.page == "brief"
    tap(app, pg.K_z)
    fly(app, 4)
    tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    assert app.page == "won" and app.ending == "keep"
    app.activate("Main menu")
    tap(app, pg.K_z)
    assert app.page == "play" and app.mission == 0 and not app.ending


@pytest.mark.usefixtures("desktop")
def test_next_mission_and_last_light_memory(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.progress.cleared = 3
    launch(app, 3)
    fly(app, 3)
    tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    assert app.page == "story" and app.story.clip == "lastlight"
    assert app.story.lines[-1] == "kit_homeward"
    for count, response in ((1, "kit_end"), (4, "kit_many")):
        tap(app, pg.K_ESCAPE)
        tap(app, pg.K_ESCAPE)
        app.progress.deaths = count
        tap(app, pg.K_z)
        assert app.story.lines[-1] == response


@pytest.mark.parametrize(
    "raw", ["{", "[]", '{"cleared": 6}', '{"cleared": 5}', '{"endings":["keep"]}', '{"deaths":-1}']
)
def test_invalid_progress_never_unlocks_later_missions(tmp_path: Path, raw: str) -> None:
    path = tmp_path / "campaign.json"
    path.write_text(raw)
    assert Progress.load(path) == Progress()
