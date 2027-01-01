"""Read the Hunter's fixed mark and the node’s fate from Marigold’s window."""

from unittest.mock import patch

import pygame as pg
import pytest

from echo import chair_view
from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import GOLD, ORANGE, TEAL, WHITE, Canvas, px
from echo.replay import Playback, Replay
from echo.sim import (
    HUNTER_START,
    HUNTER_STRIKE,
    HUNTER_WINDUP,
    HZ,
    NODE,
    NODE_LOCK,
    Game,
    Pose,
    Track,
)
from tests.test_missions import campaign_clear, campaign_inputs

pytestmark = pytest.mark.usefixtures("desktop")


def unbroken_node() -> Game:
    """Clear Fracture after drawing the second strike just outside the node."""
    first = Game(mission=3)
    while first.outcome == "flying":
        tick = first.tick
        controls = campaign_inputs(3, 0, tick)
        if NODE_LOCK - 30 <= tick < NODE_LOCK + 30:
            controls = controls._replace(dx=1 if tick < NODE_LOCK else -1, focus=False)
        first.step(controls)
    game = Game([first.track], mission=3)
    while game.outcome == "flying":
        game.step(campaign_inputs(3, 1, game.tick))
    assert game.outcome == "won" and not game.node_down
    return game


def _frame(camera: Cinema, game: Game, plotted: int | None = None) -> int:
    chair_view.draw(camera, 3, game.tick / HZ, flight=game, plotted=plotted)
    view = camera.c.screen.subsurface(pg.Rect(px(0, 80), px(1280, 274)))
    return hash(pg.image.tobytes(view, "RGB"))


def _advance(game: Game, tick: int) -> None:
    for _ in range(game.tick, tick):
        game.step(campaign_inputs(3, 1, game.tick))
    assert game.tick == tick


def test_hunter_locks_once_then_the_echo_moves_and_fades() -> None:
    track = Track([Pose(600, 500)] * HUNTER_START + [Pose(600 + 3 * i, 500) for i in range(80)])
    game = Game([track], mission=3)
    camera = Cinema(Canvas(), Settings(flashes=0))
    screen = camera.c.screen
    x, y = chair_view._project(600, 500)
    _advance(game, HUNTER_START)
    _frame(camera, game)
    assert screen.get_at(px(x + 53, y))[:3] == ORANGE
    _advance(game, track.duration - 1)
    _frame(camera, game)
    assert screen.get_at(px(x + 53, y))[:3] == GOLD
    with patch.object(chair_view, "ghost") as ghost:
        _advance(game, HUNTER_START + HUNTER_WINDUP)
        _frame(camera, game)
        assert screen.get_at(px(x + 53, y))[:3] == WHITE
        assert screen.get_at(px(x, y))[:3] == WHITE
        _advance(game, game.tick + HUNTER_STRIKE)
        _frame(camera, game)
        assert screen.get_at(px(x + 53, y))[:3] != WHITE
        ghost.assert_not_called()


def test_echo_id_and_plotted_check_belong_only_to_the_selected_lock() -> None:
    tracks = [Track([Pose(x, 500)] * (15 * HZ)) for x in (390, 560, 810)]
    game = Game(tracks, mission=3)
    camera = Cinema(Canvas(), Settings())
    for owner, lock in enumerate((3 * HZ, 8 * HZ, 13 * HZ), 1):
        _advance(game, lock + HUNTER_WINDUP - 1)
        with patch.object(camera.c, "mono", wraps=camera.c.mono) as labels:
            unmarked = _frame(camera, game)
            assert labels.call_args.args[0] == f"E{owner}"
        assert unmarked == _frame(camera, game, lock - 1)
        assert unmarked == _frame(camera, game, game.tick + 1)
        marked = _frame(camera, game, lock)
        assert unmarked != marked == _frame(camera, game, game.tick)
        _advance(game, game.tick + 1)
        assert _frame(camera, game, game.tick) == _frame(camera, game) != _frame(camera, game, lock)


@pytest.mark.parametrize("down", [True, False])
def test_node_changes_on_the_real_second_strike(down: bool) -> None:
    flight = campaign_clear(3) if down else unbroken_node()
    replay = Playback(Replay.from_game(flight))
    camera = Cinema(Canvas(), Settings(flashes=10))
    hit = NODE_LOCK + HUNTER_WINDUP
    with patch.object(camera.c, "mono", wraps=camera.c.mono) as labels:
        _frame(camera, replay.seek(hit - 1))
        assert labels.call_args_list[0].args[0] == "NODE"
        impact = _frame(camera, replay.seek(hit))
        assert labels.call_args_list[2].args[0] == ("NODE HIT" if down else "NODE INTACT")
    camera.settings.flashes = 0
    assert impact != _frame(camera, replay.game)
    _frame(camera, replay.seek(hit + HUNTER_STRIKE))
    x, y = chair_view._project(*NODE)
    assert camera.c.screen.get_at(px(x - 21, y - 36))[:3] == (TEAL if down else GOLD)
    _frame(camera, replay.seek(flight.tick))


def test_reduced_motion_holds_poses_and_disables_the_strike_flash() -> None:
    camera = Cinema(Canvas(), Settings(reduced=True))
    replay = Playback(Replay.from_game(campaign_clear(3)))
    _frame(camera, replay.seek(1))
    start = _frame(camera, replay.seek(HUNTER_START))
    assert _frame(camera, replay.seek(HUNTER_START + 40)) == start
    assert _frame(camera, replay.seek(HUNTER_START + HUNTER_WINDUP // 2)) != start
    hit = NODE_LOCK + HUNTER_WINDUP
    strike = _frame(camera, replay.seek(hit))
    camera.settings.flashes = 0
    assert _frame(camera, replay.seek(hit + HUNTER_STRIKE - 1)) == strike
    assert _frame(camera, replay.seek(20 * HZ)) == _frame(camera, replay.seek(24 * HZ))
