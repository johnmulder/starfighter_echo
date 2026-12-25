"""Exercise the same event and display paths as the desktop app, without a window."""

from collections.abc import Iterator
from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.controls import Settings
from echo.graphics import SIZE
from echo.replay import Replay
from echo.sim import HZ
from tests.test_sim import winning_game


@pytest.fixture(scope="module", autouse=True)
def desktop() -> Iterator[None]:
    with pytest.MonkeyPatch.context() as env:
        env.setenv("SDL_VIDEODRIVER", "dummy")
        env.setenv("SDL_AUDIODRIVER", "dummy")
        pg.mixer.pre_init(44100, -16, 2, 512)
        pg.init()
        pg.display.set_mode((1280, 720))
        yield
        pg.quit()


@pytest.fixture
def app(tmp_path: Path) -> App:
    return App(tmp_path)


def key(app: App, code: int, down: bool = True) -> None:
    app.event(pg.event.Event(pg.KEYDOWN if down else pg.KEYUP, key=code))


def tap(app: App, code: int) -> None:
    key(app, code)
    key(app, code, False)


def test_keyboard_only_sortie_and_playback(app: App) -> None:
    assert app.draw().get_size() == SIZE
    tap(app, pg.K_z)
    assert app.page == "brief"
    app.draw()
    key(app, pg.K_z)
    key(app, pg.K_LEFT)
    app.advance(125 / HZ)
    key(app, pg.K_LEFT, False)
    key(app, pg.K_x)
    app.advance(16)
    app.draw()
    assert app.game.lit == [True, False]
    key(app, pg.K_r)
    app.advance(0.6)
    assert app.page == "lost"
    for code in (pg.K_x, pg.K_z, pg.K_r):
        key(app, code, False)
    app.draw()
    # Skip the rewind and launch straight into the right lane.
    key(app, pg.K_z)
    key(app, pg.K_RIGHT)
    app.advance(125 / HZ)
    key(app, pg.K_RIGHT, False)
    key(app, pg.K_x)
    app.advance(1895 / HZ)
    app.draw()
    assert app.game.opened and app.flight_no == 2
    key(app, pg.K_x, False)
    key(app, pg.K_LEFT)
    app.advance(125 / HZ)
    key(app, pg.K_LEFT, False)
    key(app, pg.K_x)
    app.advance(12)
    key(app, pg.K_x, False)
    key(app, pg.K_z, False)
    assert app.game.outcome == "won"
    assert app.best and app.best == Replay.load(app.best_path)
    app.advance(1)
    app.draw()
    tap(app, pg.K_z)
    app.advance(3)
    pb = app.playback
    assert pb and pb.game.tick == 3 * HZ
    tap(app, pg.K_DOWN)
    tap(app, pg.K_DOWN)
    assert app.solo == 1
    tap(app, pg.K_LEFT)
    assert pb.game.tick < 3 * HZ and not app.playing
    app.draw()
    tap(app, pg.K_ESCAPE)
    tap(app, pg.K_ESCAPE)
    assert app.page == "title"
    app.advance(16)
    assert app.playback and app.playback.game.tick > 0
    app.draw()
    tap(app, pg.K_z)
    assert app.game.echoes == () and app.flight_no == 1


def test_pause_freezes_time_including_submenus(app: App) -> None:
    app.launch()
    key(app, pg.K_z)
    app.advance(1)
    app.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    assert app.page == "pause" and not app.controls.held
    app.draw()
    tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    app.advance(20)
    app.draw()
    assert app.game.tick == HZ
    tap(app, pg.K_ESCAPE)
    tap(app, pg.K_ESCAPE)
    app.advance(1 / 30)
    assert app.game.tick == HZ + 4


def test_holding_rewind_through_relaunch_does_not_end_new_recording(app: App) -> None:
    app.launch()
    key(app, pg.K_r)
    app.advance(0.6)
    assert app.page == "lost"
    tap(app, pg.K_z)
    app.advance(1)
    assert app.page == "play" and app.game.rewind == 0
    key(app, pg.K_r, False)
    key(app, pg.K_r)
    app.advance(0.6)
    assert app.page == "lost"


def test_full_slots_and_discard(app: App) -> None:
    app.launch()
    for _ in range(3):
        key(app, pg.K_r)
        app.advance(0.6)
        key(app, pg.K_r, False)
        tap(app, pg.K_z)
    original = app.game.echoes
    assert len(original) == 3
    for choice in (0, 2):
        key(app, pg.K_r)
        app.advance(0.6)
        key(app, pg.K_r, False)
        app.advance(1)
        app.draw()
        new = app.game.track
        for _ in range(choice):
            tap(app, pg.K_DOWN)
        tap(app, pg.K_z)
        assert app.game.echoes[0] is original[0]
        assert app.game.echoes[1] is (new if choice else original[1])
        assert app.game.echoes[2] is original[2]


def test_remap_swaps_conflicts_and_saves_mix(app: App) -> None:
    tap(app, pg.K_DOWN)
    tap(app, pg.K_DOWN)
    tap(app, pg.K_RETURN)
    tap(app, pg.K_LEFT)
    assert app.settings.music == 5
    for _ in range(6):
        tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    assert app.page == "bindings"
    app.draw()
    tap(app, pg.K_z)
    tap(app, pg.K_x)
    assert app.settings.label("up") == "X"
    assert app.settings.label("focus") == "UP"
    assert Settings.load(app.settings_path) == app.settings
    app.settings_path.write_text('{"keys":[1],"effects":-1}')
    assert Settings.load(app.settings_path) == Settings()


def test_controller_to_title_and_disconnect(app: App) -> None:
    def button(index: int) -> None:
        for kind in (pg.JOYBUTTONDOWN, pg.JOYBUTTONUP):
            app.event(pg.event.Event(kind, instance_id=1, button=index))

    button(0)
    button(0)
    app.event(pg.event.Event(pg.JOYHATMOTION, value=(-1, 1)))
    app.advance(1 / 30)
    assert app.game.pilot.x < 640 and app.game.pilot.y < 570
    app.event(pg.event.Event(pg.JOYDEVICEREMOVED, instance_id=1))
    assert app.page == "pause" and not app.controls.held
    button(7)
    assert app.page == "play"


def test_preserve_faster_replay(app: App) -> None:
    app.game = winning_game()
    app.finish()
    best = app.best
    app.game = winning_game(False)
    app.finish()
    assert app.best is best and not app.record
    assert Replay.load(app.best_path) == best
