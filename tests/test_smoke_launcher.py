"""The startup check must fly a real rescue and fail visibly if interrupted."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

import run
from echo.app import App
from echo.replay import Replay


@pytest.fixture
def window(desktop: None) -> pg.Surface:
    screen = pg.display.get_surface()
    assert screen is not None
    return screen


def test_smoke_reloads_a_keyboard_clear_without_waiting_for_wall_time(
    tmp_path: Path, window: pg.Surface
) -> None:
    app = App(tmp_path)
    with (
        patch.object(run, "sleep", side_effect=AssertionError("smoke test slept")),
        patch.object(app, "event", wraps=app.event) as events,
    ):
        run._loop(app, window, True)
    keys = {e.key for call in events.call_args_list if (e := call.args[0]).type == pg.KEYDOWN}
    assert {pg.K_LEFT, pg.K_RIGHT, pg.K_z, pg.K_x, pg.K_r} <= keys
    loaded = Replay.load_clear(app.best_path)
    assert loaded and loaded[0] == app.best
    _, game = loaded
    assert game.mission == 0 and game.difficulty == 1 and game.opened
    (echo,) = game.echoes
    assert echo.cause == "rewind" and echo.volleys
    assert app.page == "watch"  # The remaining launch checks ran too.


def test_smoke_rejects_a_win_that_only_exists_in_memory(tmp_path: Path, window: pg.Surface) -> None:
    app = App(tmp_path)
    with patch.object(Replay, "save"), pytest.raises(RuntimeError, match="best replay"):
        run._loop(app, window, True)


@pytest.mark.parametrize("close", [pg.QUIT, pg.WINDOWCLOSE])
def test_smoke_rejects_a_closed_window_mid_flight(
    tmp_path: Path, window: pg.Surface, close: int
) -> None:
    app = App(tmp_path)

    def close_after_launch() -> None:
        if app.page == "play":
            pg.event.post(pg.event.Event(close))

    with (
        patch.object(pg.display, "flip", side_effect=close_after_launch),
        pytest.raises(RuntimeError, match="interrupted"),
    ):
        run._loop(app, window, True)
    assert app.page == "play" and app.game.tick and not app.best_path.exists()
