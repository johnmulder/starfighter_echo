"""Drive campaign advice with real recorded poses, volleys and relay windows."""

from pathlib import Path

import pygame as pg
import pytest

from echo.analysis import flight_evidence
from echo.app import App
from echo.campaign import next_plan, plan_hint
from echo.sim import (
    CROSS_START,
    HZ,
    LIMIT,
    NODE_LOCK,
    OPEN,
    SYNC,
    Game,
    Input,
    Pose,
    hunter_target,
    mirror_bursts,
)
from echo.training import prepared
from tests.test_coaching import screen, wing
from tests.test_missions import campaign_inputs


@pytest.mark.usefixtures("desktop")
def test_blackout_catches_an_early_crossing_and_uses_bound_controls(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.story = False
    app.settings.reduced = True
    app.settings.keys[2:4] = [pg.K_a, pg.K_d]
    app.settings.keys[5] = pg.K_LSHIFT
    app.select_mission(1)
    echo = prepared(1, 1)
    app.launch(echo)
    g = app.game
    for _ in range(CROSS_START):
        g.step(campaign_inputs(0, 1, g.tick))
    assert "Past the line. Use A" in screen(app)
    while g.outcome == "flying":
        g.step(Input(fire=True, focus=True, rewind=g.tick >= OPEN))
    assert g.stats[0].right and not g.crossed
    app.finish()
    assert "past the line before the long light" in screen(app)
    app.settings.hints = False
    assert "past the line before the long light" not in screen(app)
    app.launch(echo)
    g = app.game
    for _ in range(CROSS_START):
        g.step(campaign_inputs(1, 1, g.tick))
    assert "L SHIFT" not in app.ui.hint(g)
    app.settings.hints = True
    assert "Release L SHIFT and fly D" in app.ui.hint(g)
    while g.outcome == "flying":
        g.step(campaign_inputs(1, 1, g.tick))
    assert g.crossed and g.outcome == "won"


def test_blackout_distinguishes_waiting_too_long_from_starting_on_the_right() -> None:
    g = Game(prepared(1, 1), mission=1)
    for _ in range(g.cross_end - 1):
        g.step(Input(fire=True, focus=True))
    assert "Missed the light" in plan_hint(g, guide=True)
    assert "Take control before" in plan_hint(g, takeover=True)
    assert "cross the line to the right" in flight_evidence(g)[1]


def test_blackout_separates_a_valid_crossing_from_the_switch_hold() -> None:
    g = Game(prepared(1, 1), mission=1)
    for _ in range(OPEN):
        g.step(campaign_inputs(1, 1, g.tick)._replace(fire=g.tick < CROSS_START))
    assert g.crossed and "No shots hit right" in flight_evidence(g)[0]
    for _ in range(HZ // 2):
        g.step(Input(fire=True, focus=True))
    assert not g.opened and "on cue and hit the right switch" in flight_evidence(g)[0]


@pytest.mark.parametrize("center", ["blocked", "idle", "brief", "held"])
def test_graveyard_reads_the_actual_center_condition(center: str) -> None:
    g = Game(prepared(2, 1), mission=2)
    g.invulnerable = LIMIT
    g.pilot = Pose(880, 570)
    assert "Fly LEFT to center" in plan_hint(g, guide=True)
    g.pilot = Pose(600, 570)
    assert "Tap RIGHT" in plan_hint(g, guide=True)
    g.pilot = Pose()
    assert "Break the center turret" in plan_hint(g, guide=True)
    for _ in range(OPEN + HZ):
        fire = center == "held" or (center != "blocked" and g.tick < 13 * HZ)
        if center == "brief" and g.tick == OPEN - HZ // 4:
            fire = True
        g.step(Input(fire=fire, focus=True))
        if center == "held" and g.sync == SYNC - 1:
            assert "All three lit" in plan_hint(g, guide=True)
    evidence = flight_evidence(g)
    if center == "blocked":
        assert g.turret_hp and "turret blocked" in evidence[0]
    elif center == "idle":
        assert not g.turret_hp and "own shots" in evidence[1]
    elif center == "brief":
        assert 0 < g.peak_sync < SYNC and "three-way link" in evidence[0]
    else:
        assert g.opened and "Armor opened" in evidence[0]


def test_graveyard_no_save_prompt_for_a_duplicate_or_late_wing() -> None:
    g = Game((wing("left"),), mission=2)
    g.tick = OPEN + 3 * HZ
    g.track = wing("left")
    assert "left wing twice" in flight_evidence(g)[0]
    g.track = wing("right", OPEN + HZ)
    assert "more time together" in flight_evidence(g)[0]
    assert "Overlap missed. Hold SPACE" in plan_hint(g, guide=True, rewind="SPACE")
    g.track = wing("right")
    assert "Wings aligned" in plan_hint(g, guide=True)


def test_fracture_forecasts_the_target_in_the_selected_formation() -> None:
    on_node = prepared(3, 1)[0]
    g = Game(mission=3)
    while g.outcome == "flying":
        t = g.tick
        inputs = campaign_inputs(3, 0, t)
        if NODE_LOCK - 30 <= t < NODE_LOCK + 30:
            inputs = inputs._replace(dx=1 if t < NODE_LOCK else -1, focus=False)
        g.step(inputs)
        if g.tick == NODE_LOCK:
            assert "Node missed" in plan_hint(g, guide=True)
    assert "missed the node" in flight_evidence(g)[1]
    assert "Echo 1 draws fire" in next_plan(g, (on_node,), 5)[0]
    tracks = (on_node, g.track)
    assert "Echo 2 misses the node" in next_plan(g, tracks, 5)[0]
    assert hunter_target(tracks, NODE_LOCK - 1) is None
    for echoes, hit in ((tracks, False), (tracks[::-1], True)):
        flight = Game(echoes, mission=3)
        for _ in range(10 * HZ):
            flight.step(campaign_inputs(3, 1, flight.tick))
            if flight.tick == NODE_LOCK:
                assert flight.hunter and flight.hunter.owner == 2
                assert ("Strike aimed at the node" in plan_hint(flight, guide=True)) == hit
                flight.pilot = Pose(flight.hunter.x, flight.hunter.y)
                assert "Leave the marked circle" in plan_hint(flight, guide=True)
                flight.pilot = flight.track.poses[-1]
        assert flight.node_down == hit


def test_fracture_checks_both_axes_of_the_recorded_position() -> None:
    g = Game(mission=3)
    g.tick = 5 * HZ
    g.pilot = Pose(223, 350)
    assert "Use DOWN" in plan_hint(g, guide=True)
    g.pilot = Pose(223, 570)
    assert "On the node" in plan_hint(g, guide=True)
    g.track = prepared(3, 1)[0]
    g.tick = NODE_LOCK
    assert "Node lined up" in plan_hint(g, guide=True)
    assert "over the tracking node" in flight_evidence(g)[1]


@pytest.mark.parametrize("silent", [False, True])
def test_last_light_uses_copied_volleys_and_preserves_mixed_formations(silent: bool) -> None:
    g = Game(mission=4)
    while g.outcome == "flying":
        g.step(campaign_inputs(4, 0, g.tick, silent=silent))
        if g.tick == 12 * HZ:
            hint = plan_hint(g, guide=True, auto=True, fire="SPACE")
            assert "Hold SPACE" in hint and ("Copy armed" in hint) != silent
    report = flight_evidence(g)[1]
    bursts = mirror_bursts(g.track)
    assert ("Silent formation" in next_plan(g, (g.track,), 4)[1]) == silent
    if silent:
        assert not bursts and "no shots during a scan" in report
        armed = prepared(4, 1)
        assert "Silent" not in next_plan(g, (*armed, g.track), 4)[1]
    else:
        first = min(bursts)
        assert f"{first / HZ:.2f} s" in report
        live = Game([g.track], mission=4)
        for _ in range(first):
            live.step(campaign_inputs(4, 1, live.tick))
        assert any(e.kind == "mirror" and e.x == bursts[first] for e in live.events)
