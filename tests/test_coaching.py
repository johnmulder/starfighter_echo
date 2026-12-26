"""Check the player's next action against the available flights and actual hazard clock."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import TIMEOUTS, next_plan, plan_hint
from echo.dialogue import SCRIPT
from echo.sim import (
    CADENCE,
    CROSS_START,
    HZ,
    LIMIT,
    OPEN,
    RELAY_HOLD,
    SYNC,
    Game,
    Input,
    Pose,
    Shot,
    Track,
)
from tests.test_missions import campaign_inputs


def wing(name: str, start: int = OPEN) -> Track:
    return Track(hits=[(start + n * CADENCE, name) for n in range(6)])


def test_blackout_needs_a_live_crossing_even_after_a_successful_link() -> None:
    left = wing("left")
    game = Game([left], mission=1)
    game.tick = CROSS_START
    assert "RIGHT" in plan_hint(game)
    game.tick = game.cross_end
    assert "Missed the light" in plan_hint(game)
    game.crossed = True
    game.tick = 19 * HZ
    assert "Missed the link" in plan_hint(game)
    game.opened = OPEN + SYNC - 1
    lines = next_plan(game, (left, wing("right")), None)
    assert "right" in lines[1] and "center" not in " ".join(lines)


def test_graveyard_expiring_and_in_progress_links() -> None:
    game = Game([wing("left"), wing("right")], mission=2)
    assert "center" in plan_hint(game)
    game.tick = OPEN + 5 * CADENCE + RELAY_HOLD - 2
    assert "Missed" in plan_hint(game)
    game.sync = SYNC - 1
    assert "center" in plan_hint(game)
    game.tick += 1
    assert "Missed" in plan_hint(game)


@pytest.mark.usefixtures("desktop")
def test_preview_accounts_for_replacing_an_echo_in_a_full_squadron(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.select_mission(2)
    app.launch((wing("left"), wing("right", OPEN + HZ), Track()))
    app.game.track = wing("right")
    app.game.outcome = "rewind"
    app.finish()
    app.advance(1)
    # Discard the new recording or replace the only left echo. Neither can link.
    for selection in (0, 1):
        app.selection = selection
        app.draw()
        assert "Fly center" not in next_plan(app.game, app.next_echoes(), None)[1]
    # Replacing the late recording creates a half-second link.
    app.selection = 2
    app.draw()
    lines = next_plan(app.game, app.next_echoes(), None)
    assert "16.0" in lines[0] and "Fly center" in lines[1]


def test_fracture_wait_for_escorts_unless_the_node_was_destroyed() -> None:
    game = Game(mission=3)
    game.pilot = Pose(1057, 570)
    game.opened = OPEN + SYNC - 1
    game.tick = OPEN + SYNC
    assert "Hold the wing" in plan_hint(game)
    game.tick = 19 * HZ
    assert "Release Focus" in plan_hint(game)
    game.tick = OPEN + SYNC
    game.node_down = True
    assert "cross" in plan_hint(game)
    game.pilot = Pose()
    assert "turret" in plan_hint(game)


def test_last_light_warnings_follow_the_projectile_and_explain_the_hit() -> None:
    game = Game([wing("left")], mission=4)
    game.tick = 5 * HZ
    # The copy stopped firing at 4.75 s. Its shots are still in flight.
    game.bullets = [Shot(640, 500, 0, 320, -2)]
    assert "dodge" in plan_hint(game)
    game.bullets[0].y = 600
    assert "dodge" not in plan_hint(game)
    game.bullets[0].y = game.pilot.y
    game.step(Input())
    assert game.mirror_hit and "red copy" in next_plan(game, game.echoes, 3)[0]


def test_last_light_scan_hint_respects_auto_fire_and_silent_recordings() -> None:
    pilot = Game(mission=4)
    pilot.tick = 4 * HZ
    assert "Release Z" in plan_hint(pilot)
    assert "Hold SPACE" in plan_hint(pilot, fire="SPACE", auto=True)
    pilot = Game(mission=4)
    while pilot.outcome == "flying":
        pilot.step(campaign_inputs(4, 0, pilot.tick, silent=True))
    game = Game((pilot.track,), mission=4)
    game.tick = 4 * HZ
    assert "Silent" in plan_hint(game) and "dodge" not in plan_hint(game)


def test_final_flight_preserves_a_possible_link_and_offers_restart_otherwise() -> None:
    game = Game([Track()], mission=4)
    game.tick = 17 * HZ
    game.track = wing("left")
    assert "Restart sortie" in plan_hint(game, last=True)
    assert "cannot link" in next_plan(game, game.echoes, 1)[0]
    assert "cannot link" not in next_plan(game, (game.track,), 1)[0]
    viable = Game((game.track,), mission=4)
    assert "right" in plan_hint(viable, last=True)
    viable.tick = 19 * HZ
    assert "Restart sortie" in plan_hint(viable, last=True)
    viable.opened = OPEN + SYNC - 1
    assert "Restart" not in plan_hint(viable, last=True)


@pytest.mark.usefixtures("desktop")
def test_long_bindings_never_displace_muted_radio_captions(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.keys[4:] = [pg.K_LCTRL, pg.K_RCTRL, pg.K_RSHIFT, pg.K_BACKSPACE]
    app.settings.voice = 0
    app.mix()
    app.launch()
    line = SCRIPT["kit_opening"]
    with (
        patch.object(app.radio, "message", return_value=line),
        patch.object(app.canvas, "text", wraps=app.canvas.text) as text,
    ):
        app.draw()
        assert any(call.args[0] == line[1] for call in text.call_args_list)


@pytest.mark.usefixtures("desktop")
def test_timeout_has_the_mission_consequence_even_with_motion_off(tmp_path: Path) -> None:
    app = App(tmp_path)
    for index, message in enumerate(TIMEOUTS):
        app.select_mission(index)
        app.settings.reduced = False
        app.launch()
        app.game.tick = LIMIT
        app.game.outcome = "timeout"
        app.finish()
        with patch.object(app.canvas, "text", wraps=app.canvas.text) as text:
            app.draw()
            app.advance(1)
            app.settings.reduced = True
            app.draw()
            assert sum(call.args[0] == message for call in text.call_args_list) == (
                2 if index else 1
            )
