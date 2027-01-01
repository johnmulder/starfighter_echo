"""The forward glass follows the campaign recorder, independently of Mara’s controls."""

from unittest.mock import patch

import pygame as pg
import pytest

from echo import chair_view
from echo.blackout import crossing_tick
from echo.cinema import Cinema
from echo.controls import Settings
from echo.convoy import route
from echo.escort_art import MINT
from echo.graphics import GOLD, LINE, ORANGE, TEAL, WHITE, Canvas, px
from echo.replay import Playback, Replay
from echo.scene import ghost
from echo.sim import BEAM_START, BEAM_WINDUP, HZ, LIMIT, Game, Input
from tests.test_blackout import delayed_clear
from tests.test_convoy import clear_convoy, solo_convoy
from tests.test_missions import campaign_clear

pytestmark = pytest.mark.usefixtures("desktop")


def _frame(camera: Cinema, replay: Playback, tick: int, *, lamp: bool = False) -> int:
    flight = replay.seek(tick)
    chair_view.draw(
        camera,
        min(2, flight.mission),
        tick / HZ,
        lamp=lamp,
        flight=flight,
        choice=0 if tick >= 28 * HZ else -1,
        docked=tick == LIMIT,
    )
    view = camera.c.screen.subsurface(pg.Rect(px(0, 80), px(1280, 274)))
    return hash(pg.image.tobytes(pg.transform.smoothscale(view, (640, 137)), "RGB"))


def test_blackout_crossing_and_late_link_follow_the_recording() -> None:
    game = delayed_clear()
    replay = Playback(Replay.from_game(game))
    camera = Cinema(Canvas(), Settings(flashes=0))
    screen = camera.c.screen
    crossed = crossing_tick(game)
    assert crossed and game.opened
    before = _frame(camera, replay, crossed - 1, lamp=True)
    assert screen.get_at(px(772, 214))[:3] == GOLD
    assert screen.get_at(px(640, 308))[:3] == WHITE
    _frame(camera, replay, crossed, lamp=True)
    assert screen.get_at(px(772, 214))[:3] == TEAL
    # The pilot marker sits at the live cockpit, even on an unusually late turn.
    for tick in (crossed, crossed + 39, game.opened - 1):
        _frame(camera, replay, tick)
        pos = game.track.poses[tick - 1]
        assert screen.get_at(px(640 + (pos.x - 640) * 0.6, 196 + (pos.y - 249) * 0.21))[:3] == WHITE
    assert screen.get_at(px(640, 142))[:3] != WHITE
    _frame(camera, replay, game.opened)
    assert screen.get_at(px(640, 142))[:3] == WHITE
    assert _frame(camera, replay, crossed - 1, lamp=True) == before
    camera.settings.reduced = True
    assert _frame(camera, replay, crossed - 1) != _frame(camera, replay, crossed)
    assert _frame(camera, replay, crossed) == _frame(camera, replay, crossed + 39)


def test_split_gate_uses_actual_beam_and_ends_the_trace_on_clear() -> None:
    # Leave the turret alive long enough for a sweep on the winning pass.
    game = Game(campaign_clear(0, 0).echoes, difficulty=0)
    while game.outcome == "flying":
        dx = 1 if game.tick < 125 else -1 if 2330 <= game.tick < 2455 else 0
        game.step(Input(dx=dx, fire=True, focus=not dx))
    assert game.outcome == "won" and game.opened
    replay = Playback(Replay.from_game(game))
    camera = Cinema(Canvas(), Settings(contrast=True))
    _frame(camera, replay, 0)
    _frame(camera, replay, game.opened + 2 * HZ)
    assert camera.c.screen.get_at(px(472, 223))[:3] == (159, 66, 33)
    _frame(camera, replay, BEAM_START)
    assert camera.c.screen.get_at(px(640, 218))[:3] == ORANGE
    _frame(camera, replay, BEAM_START + BEAM_WINDUP)
    assert camera.c.screen.get_at(px(640, 218))[:3] == WHITE
    with patch.object(chair_view, "_formation", wraps=chair_view._formation) as formation:
        _frame(camera, replay, game.tick - 1)
        assert formation.call_count == 1
        assert _frame(camera, replay, game.tick) != _frame(camera, replay, LIMIT - 1)
        camera.settings.reduced = True
        assert _frame(camera, replay, game.tick) == _frame(camera, replay, LIMIT - 1)
        assert formation.call_count == 1


def test_all_escort_banks_and_fades_match_the_recording() -> None:
    game = clear_convoy(2)
    replay = Playback(Replay.from_game(game))
    camera = Cinema(Canvas(), Settings())
    with patch.object(chair_view, "ghost", wraps=ghost) as outline:
        for tick in (19, 29 * HZ + 10, *(track.duration for track in game.echoes)):
            outline.reset_mock()
            _frame(camera, replay, tick)
            expected = [
                (3 + round(3 * track.poses[tick - 1].bank), slot)
                for slot, track in enumerate(game.echoes, 1)
                if tick < track.duration
            ]
            assert [call.args for call in outline.call_args_list] == expected[::-1]
    assert _frame(camera, replay, LIMIT - 1) != _frame(camera, replay, LIMIT)
    camera.settings.reduced = True
    assert _frame(camera, replay, 0) != _frame(camera, replay, 2 * HZ)
    assert _frame(camera, replay, LIMIT - 1) != _frame(camera, replay, LIMIT)


def test_solo_kestrel_shows_dive_and_actual_hull_impact() -> None:
    game = solo_convoy()
    replay = Playback(Replay.from_game(game))
    camera = Cinema(Canvas(), Settings())
    tick = game.missed[0][0]
    with patch.object(chair_view, "ghost") as outline:
        for offset, color in ((-1, MINT), (0, ORANGE), (HZ, MINT)):
            _frame(camera, replay, tick + offset)
            x, y = chair_view._project(*route(tick + offset), True)
            assert camera.c.screen.get_at(px(x - 30, y + 36))[:3] == color
            assert camera.c.screen.get_at(px(x + 26, y + 36))[:3] == (LINE if offset >= 0 else MINT)
        outline.assert_not_called()
    camera.settings.reduced = True
    assert _frame(camera, replay, tick - 24) == _frame(camera, replay, tick - 1)
    assert _frame(camera, replay, tick - 1) != _frame(camera, replay, tick)
