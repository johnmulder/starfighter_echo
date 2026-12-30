"""Check hints against the selected formation and hazard timing."""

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
    RELAYS,
    REWIND,
    SYNC,
    Game,
    Input,
    Pose,
    Shot,
    Track,
)
from tests.test_academy import choose
from tests.test_app import key, tap
from tests.test_missions import campaign_inputs


def wing(name: str, start: int = OPEN) -> Track:
    return Track(hits=[(start + n * CADENCE, name) for n in range(6)])


def screen(app: App) -> str:
    with patch.object(app.canvas, "text", wraps=app.canvas.text) as text:
        app.draw()
    return "\n".join(call.args[0] for call in text.call_args_list)


@pytest.mark.usefixtures("desktop")
def test_split_gate_distinguishes_one_light_from_a_complete_link(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.launch()
    g = app.game
    g.tick = OPEN - 1
    g.track.poses = [g.pilot] * g.tick
    g.shots = [Shot(*RELAYS[0], 0, 0, 0)]
    g.step(Input())
    one = screen(app)
    assert "LEFT  /  LIT" in one and "RIGHT  /  FIRE" in one
    assert "LINKED" not in one and "ARMOR OPEN" not in one
    for _ in range(SYNC - 1):
        g.shots = [Shot(x, y, 0, 0, 0) for x, y in RELAYS]
        g.step(Input())
    almost = screen(app)
    assert g.sync == 59 and g.opened is None and "ARMOR OPEN" not in almost
    assert "Both lit." in almost and "SYNC  98%" in almost
    g.step(Input())
    assert g.opened == g.tick and "ARMOR OPEN" in screen(app)


@pytest.mark.usefixtures("desktop")
@pytest.mark.parametrize(
    ("fire", "reason"),
    [(False, "You fired no shots."), (True, "Your flight ended before the relays opened.")],
)
def test_short_rewind_explains_the_miss(tmp_path: Path, fire: bool, reason: str) -> None:
    app = App(tmp_path)
    app.settings.reduced = True
    app.launch()
    key(app, pg.K_z, fire)
    key(app, pg.K_r)
    app.advance(REWIND / HZ)
    key(app, pg.K_z, False)
    key(app, pg.K_r, False)
    retry = screen(app)
    assert reason in retry and "Discard & fly keeps the slot free." in retry
    assert "Press DOWN." in retry
    assert "REWOUND" in retry and "PILOT DOWN" not in retry
    tap(app, pg.K_DOWN)
    assert "Start again with all slots free." in screen(app)
    tap(app, pg.K_z)
    assert app.page == "play" and not app.game.echoes


def test_use_a_later_reachable_wing_instead_of_promising_an_impossible_crossing() -> None:
    game = Game((wing("left"), wing("right", OPEN + HZ)))
    game.pilot = Pose(RELAYS[0][0], 570)
    game.tick = OPEN
    assert "Fire at the left relay" in plan_hint(game, guide=True)
    game.tick = OPEN + HZ + 5 * CADENCE + RELAY_HOLD - SYNC - 1
    assert "Fire at the left relay" in plan_hint(game, guide=True)
    game.tick += 1
    assert "Link missed. Hold R for 0.75 s" in plan_hint(game, guide=True, speed=80)
    game.sync = 1
    assert "Both lit" in plan_hint(game, guide=True)


@pytest.mark.usefixtures("desktop")
def test_retry_explains_why_two_useful_recordings_cannot_link(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.reduced = True
    app.launch()
    g = app.game
    g.tick = OPEN + 3 * HZ
    g.echoes = (wing("left"),)
    g.track.hits = wing("right", OPEN + 2 * HZ).hits
    g.outcome = "rewind"
    app.finish()
    retry = screen(app)
    assert "Your echo takes left. You take right." in retry
    assert "The relays need more time together." in retry


@pytest.mark.usefixtures("desktop")
def test_first_flight_can_start_on_the_right_and_recover_from_the_edge(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.launch()
    for code in (pg.K_z, pg.K_RIGHT, pg.K_x):
        key(app, code)
    app.advance(0.4)
    assert "Release Focus. Fly right" in app.ui.hint(app.game)
    key(app, pg.K_x, False)
    app.advance(0.9)
    assert "Hold Focus under RIGHT" in app.ui.hint(app.game)
    app.advance(0.5)
    assert "Past the relay. Fly left" in app.ui.hint(app.game)
    app.settings.hints = False
    assert "Past the relay" not in app.ui.hint(app.game)
    app.settings.hints = True
    app.progress.cleared = 1
    assert "Past the relay" not in app.ui.hint(app.game)


@pytest.mark.usefixtures("desktop")
@pytest.mark.parametrize("auto", [False, True])
def test_overshoot_correct_and_record_on_remapped_keys(tmp_path: Path, auto: bool) -> None:
    app = App(tmp_path)
    app.settings.story = False
    app.settings.auto_fire = auto
    app.settings.keys[4:7] = [pg.K_SPACE, pg.K_LSHIFT, pg.K_BACKSPACE]
    app.launch()
    key(app, pg.K_SPACE, auto)
    app.advance(1 / HZ)
    assert ("Release SPACE" if auto else "Hold SPACE") in app.ui.hint(app.game)
    key(app, pg.K_SPACE, not auto)
    key(app, pg.K_LEFT)
    app.advance(1.2)
    key(app, pg.K_LEFT, False)
    assert "nudge right" in app.ui.hint(app.game)
    key(app, pg.K_LSHIFT)
    key(app, pg.K_RIGHT)
    app.advance(0.4)
    key(app, pg.K_RIGHT, False)
    assert "On target" in app.ui.hint(app.game)
    app.advance((OPEN - app.game.tick) / HZ)
    assert "Keep firing to record" in app.ui.hint(app.game)
    app.advance(1)
    assert "Wing recorded" in app.ui.hint(app.game)
    app.advance(1.1)
    assert "Hold BACKSPACE" in app.ui.hint(app.game)
    key(app, pg.K_BACKSPACE)
    app.advance(REWIND / HZ)
    for code in (pg.K_SPACE, pg.K_LSHIFT, pg.K_BACKSPACE):
        key(app, code, False)
    app.advance(1)
    assert app.page == "lost" and app.game.track.relay_windows[0][2] == "left"
    assert "keeps the slot free" not in screen(app)
    tap(app, pg.K_DOWN)
    assert "Save this flight to keep the left relay" in screen(app)
    tap(app, pg.K_UP)
    tap(app, pg.K_SPACE)
    assert len(app.game.echoes) == 1
    key(app, pg.K_SPACE, not auto)
    key(app, pg.K_RIGHT)
    app.advance(1.2)
    assert "nudge left" in app.ui.hint(app.game)


@pytest.mark.usefixtures("desktop")
@pytest.mark.parametrize("difficulty,change", [(0, None), (1, pg.K_a), (2, pg.K_d)])
def test_repeated_hits_offer_help_without_changing_the_sortie(
    tmp_path: Path, difficulty: int, change: int | None
) -> None:
    app = App(tmp_path)
    app.settings.difficulty = difficulty
    app.settings.keys[2:4] = [pg.K_a, pg.K_d]
    app.settings.reduced = True
    app.launch()
    app.advance(60)
    first = screen(app)
    assert "keeps the slot free" in first and "for Story" not in first
    assert "You can rewind before a hit. Hold R for 0.6 s." in first
    choose(app, "Discard & fly")
    app.advance(60)
    assert app.game.outcome == "hit" and app.advice
    second = screen(app)
    assert app.settings.difficulty == difficulty and not app.game.echoes
    app.settings.hints = False
    muted = screen(app)
    assert "keeps the slot free" not in muted and "for Story" not in muted
    if change is None:
        assert "Flight Academy" in second and "for Story" not in second
        return
    assert f"press {pg.key.name(change).upper()} for Story" in second
    choose(app, "End sortie")
    choose(app, "End sortie")
    choose(app, "Campaign")
    tap(app, change)
    assert app.settings.difficulty == 0


@pytest.mark.usefixtures("desktop")
def test_long_bindings_fit_the_flight_plan(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.keys[2:] = [
        pg.K_LCTRL,
        pg.K_RCTRL,
        pg.K_RSHIFT,
        pg.K_BACKSPACE,
        pg.K_LSHIFT,
        pg.K_CAPSLOCK,
    ]
    app.goto("brief")
    with patch.object(app.canvas, "text", wraps=app.canvas.text) as text:
        app.draw()
    labels = {call.args[0]: call for call in text.call_args_list}
    assert any(t.startswith("Focus") for t in labels)
    assert any(t.startswith("Rewind") and "0.6 s" in t for t in labels)
    assert "LEFT CTRL / RIGHT CTRL" in labels and "BACKSPACE" in labels
    assert labels["Difficulty"].args[2] != labels["Launch"].args[2]
    back = labels["Back"]
    assert app.canvas.text(*back.args, **back.kwargs) < 1280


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
