"""Read reflected attacks through Marigold's glass, including on quiet flights."""

from unittest.mock import patch

import pygame as pg
import pytest

from echo import chair_view
from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import WHITE, Canvas, px
from echo.replay import Playback, Replay
from echo.scene import CRIMSON, reflection
from echo.sim import HZ, Game, Track
from tests.test_missions import campaign_clear, campaign_inputs

pytestmark = pytest.mark.usefixtures("desktop")


def _frame(camera: Cinema, game: Game, *, guarded: bool = False) -> bytes:
    chair_view.draw(camera, 4, game.tick / HZ, flight=game, guarded=guarded)
    view = camera.c.screen.subsurface(pg.Rect(px(0, 80), px(1280, 274)))
    return pg.image.tobytes(view, "RGB")


@pytest.mark.parametrize("silent", [False, True])
def test_lane_follows_the_actual_forecast_and_only_an_armed_copy_charges(silent: bool) -> None:
    playback = Playback(Replay.from_game(campaign_clear(4, silent=silent)))
    camera = Cinema(Canvas(), Settings(flashes=10))
    game = playback.seek(4 * HZ)
    (enemy,) = game.reflections
    x, y = chair_view._project(enemy.x, enemy.y)
    first = _frame(camera, game)
    screen = camera.c.screen
    assert (screen.get_at(px(x, 296))[:3] == CRIMSON) != silent
    assert (screen.get_at(px(x, y - 24))[:3] == CRIMSON) != silent
    camera.settings.flashes = 0
    assert (_frame(camera, game) == first) == silent
    camera.settings.contrast = True
    _frame(camera, game)
    assert (screen.get_at(px(x, 296))[:3] == WHITE) != silent
    with patch.object(chair_view, "reflection", wraps=reflection) as ship:
        _frame(camera, playback.seek(18 * HZ))
        ship.assert_called_once()
        _frame(camera, playback.seek(18 * HZ + 1))
        _frame(camera, playback.seek(playback.replay.duration))
        ship.assert_called_once()


def test_rounds_and_guides_survive_their_own_copy() -> None:
    source = Game(mission=4)
    for _ in range(4 * HZ + 1):
        source.step(campaign_inputs(4, 0, source.tick))
    track = source.track
    game = Game((Track(track.poses), track), mission=4)
    for _ in range(track.duration):
        game.step(campaign_inputs(4, 1, game.tick))
    assert [r.active for r in game.reflections] == [False, True]
    camera = Cinema(Canvas(), Settings())
    with patch.object(chair_view, "reflection", wraps=reflection) as ship:
        _frame(camera, game)
        assert ship.call_count == 2
        for _ in range(60):
            game.step(campaign_inputs(4, 1, game.tick))
        _frame(camera, game)
        assert ship.call_count == 2
    rounds = [s for s in game.bullets if s.owner == -3]
    assert len(rounds) == 3
    x, y = chair_view._project(rounds[-1].x, rounds[-1].y)
    lane, _ = chair_view._project(min(game.mirror_lanes), 0)
    screen = camera.c.screen
    assert screen.get_at(px(x, y))[:3] == WHITE
    assert screen.get_at(px(x, y - 4))[:3] == CRIMSON
    assert screen.get_at(px(lane, 253))[:3] == CRIMSON
    camera.settings.contrast = True
    _frame(camera, game)
    assert screen.get_at(px(lane, 253))[:3] == WHITE
    assert screen.get_at(px(x, y - 4))[:3] == CRIMSON


def test_shutters_cover_both_side_ports_without_obscuring_the_battle() -> None:
    playback = Playback(Replay.from_game(campaign_clear(4)))
    camera = Cinema(Canvas(), Settings(reduced=True))
    game = playback.seek(4 * HZ + 1)
    _frame(camera, game)
    screen = camera.c.screen
    original = screen.copy()
    _frame(camera, game, guarded=True)
    for edge in (0, 1220):
        port = pg.Rect(px(edge, 100), px(60, 128))
        assert pg.image.tobytes(screen.subsurface(port), "RGB") != pg.image.tobytes(
            original.subsurface(port), "RGB"
        )
    glass = pg.Rect(px(192, 80), px(896, 274))
    assert pg.image.tobytes(screen.subsurface(glass), "RGB") == pg.image.tobytes(
        original.subsurface(glass), "RGB"
    )


def test_reduced_motion_freezes_a_moving_copy_and_suppresses_muzzle_light() -> None:
    playback = Playback(Replay.from_game(campaign_clear(4)))
    camera = Cinema(Canvas(), Settings(reduced=True, flashes=10))
    _frame(camera, playback.seek(0))
    assert _frame(camera, playback.seek(1)) == _frame(camera, playback.seek(HZ))
    scan = _frame(camera, playback.seek(4 * HZ + 1))
    camera.settings.flashes = 0
    assert scan == _frame(camera, playback.seek(4 * HZ + 20))
    assert scan != _frame(camera, playback.seek(8 * HZ))
    _frame(camera, playback.seek(17 * HZ))
    _frame(camera, playback.seek(playback.replay.duration))
