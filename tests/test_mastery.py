"""Protect the campaign boundary and fly each rehearsal with real inputs."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import Progress
from echo.convoy import CONVOY, LANES, Convoy
from echo.dialogue import SCRIPT
from echo.escort_lesson import escort_lane
from echo.mastery import Rehearsal, instruction, note
from echo.sim import (
    COPY_LENGTH,
    CROSS_START,
    HZ,
    LIMIT,
    NODE_LOCK,
    OPEN,
    REWIND,
    SYNC,
    Input,
    Pose,
    Track,
)
from echo.training import CROSSING, SAVE, prepared
from tests.test_academy import choose
from tests.test_app import key, tap
from tests.test_coaching import screen, wing
from tests.test_missions import campaign_inputs


def _fly(d: Rehearsal, ticks: int, controls: Input) -> None:
    for _ in range(ticks):
        d.step(controls)
        if d.done:
            break


def _keys(app: App, c: Input) -> None:
    for code, down in zip(
        app.settings.keys,
        (
            c.dy < 0,
            c.dy > 0,
            c.dx < 0,
            c.dx > 0,
            c.fire != app.settings.auto_fire,
            c.focus,
            c.rewind,
        ),
    ):
        if down != (code in app.controls.held):
            key(app, code, down)


@pytest.mark.usefixtures("desktop")
@pytest.mark.parametrize("mission", [1, 2, 3, 4, CONVOY])
def test_rehearse_and_launch_with_a_clean_campaign(tmp_path: Path, mission: int) -> None:
    owner = Progress(cleared=3, rewinds=4, deaths=2)
    owner.save(tmp_path / "campaign.json")
    app = App(tmp_path)
    app.start_guest()
    app.progress = Progress(cleared=5, endings=["burn"])
    app.settings.story = False
    app.settings.reduced = True
    app.settings.difficulty = 2
    app.settings.speed = 60
    app.settings.voice = 0
    app.settings.bind(6, pg.K_BACKSPACE)
    app.settings.bind(5, pg.K_LSHIFT)
    app.settings.auto_fire = mission in (1, 4, CONVOY)
    app.mix()
    app.begin(mission)
    assert app.page == "brief"
    key(app, pg.K_BACKSPACE)
    app.advance(0.1)
    assert app.game.tick == 12 and app.game.rewind == 0 and app.game.difficulty == 2
    key(app, pg.K_BACKSPACE, False)
    tap(app, pg.K_ESCAPE)
    assert "Flight plan" in app.options()
    choose(app, "Restart lesson")
    app.settings.story = True
    passes = 1 if mission == CONVOY else 3 if mission == 2 else 2
    saved: tuple[Track, ...] = ()
    for flight in range(passes):
        d = app.academy.drill
        assert isinstance(d, Rehearsal) and app.rewinds_left is None
        g = d.game
        assert g.mission == app.mission == mission and g.tick == 0
        if mission != CONVOY:
            assert g.echoes == saved
        assert f"GUIDED   /   {flight + 1} OF {passes}" in screen(app)
        if flight == passes - 1:
            app.advance(0.1)
            tap(app, pg.K_ESCAPE)
            choose(app, "Restart lesson")
            d = app.academy.drill
            assert isinstance(d, Rehearsal)
            assert d.game.echoes == g.echoes
            g = d.game
        while app.page == "play":
            if isinstance(g, Convoy):
                dx = LANES[escort_lane(g)] - g.pilot.x
                c = Input(
                    dx=0 if abs(dx) < 1 else (1 if dx > 0 else -1), fire=True, focus=abs(dx) < 1
                )
            else:
                c = campaign_inputs(mission, flight, g.tick, g.difficulty, silent=True)
            _keys(app, c)
            app.advance(1 / 60)
            if app.page == "play" and g.tick in (
                2 * HZ,
                4 * HZ,
                NODE_LOCK,
                CROSS_START,
                OPEN,
                17 * HZ,
            ):
                hud = screen(app)
                assert "SHIELD ON" in hud
                if line := d.message():
                    assert line[1] in hud
                if mission == 4 and flight == 0 and g.tick == 4 * HZ:
                    assert "Hold Z now" in hud
                if mission == 1 and flight and g.tick == CROSS_START:
                    assert "Release L SHIFT" in hud
        for code in app.settings.keys:
            key(app, code, False)
        assert app.page == "lesson_result" and d.passed, d.result
        result = screen(app)
        assert "TRAINING ONLY" in result
        if d.recording:
            assert "ECHO READY TO SAVE" in result
            assert g.outcome == "rewind"
            saved = (*saved, g.track)
            choose(app, "Save echo & fly")
        else:
            assert "REHEARSAL COMPLETE" in result
            assert g.outcome == "won"
            if mission == 3:
                assert g.node_down
            if mission == 4:
                assert g.silent_copy
            choose(app, "Flight plan")
    assert app.page == "brief" and app.mission == mission and app.flight_no == 0
    assert not app.academy.training and not app.pilot.missions and not app.best
    assert app.progress == Progress(cleared=5, endings=["burn"]) and not app.settings.lessons
    assert not list(app.folder.rglob("*.gz"))
    assert app.report and not app.report.flights and app.report.activities["lesson"] == passes + 2
    tap(app, pg.K_z)
    assert app.game.mission == mission and not app.game.echoes and not app.game.invulnerable
    assert app.flight_no == 1 and app.flight_speed == 60
    assert len(app.report.flights) == (0 if mission == CONVOY else 1)
    app.end_guest()
    assert app.progress == owner


@pytest.mark.usefixtures("desktop")
def test_graveyard_keep_or_replace_a_recording_and_exit(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.story = False
    app.select_mission(2)
    app.goto("brief")
    tap(app, pg.K_r)
    _keys(app, Input(dx=-1, fire=True))
    app.advance(CROSSING / HZ)
    _keys(app, Input(fire=True, focus=True))
    app.advance((SAVE - CROSSING) / HZ)
    assert "Hold R for 0.6 s" in screen(app)
    _keys(app, Input(rewind=True))
    app.advance(REWIND / HZ)
    _keys(app, Input())
    saved = app.game.track
    choose(app, "Save echo & fly")
    for option in ("Retry lesson", "Record again"):
        assert app.game.echoes == (saved,)
        _keys(app, Input(rewind=True))
        app.advance(REWIND / HZ)
        _keys(app, Input())
        result = screen(app)
        assert "TRY AGAIN" in result and "No sustained right" in result
        assert "Save echo & fly" not in app.options()
        choose(app, option)
    assert not app.game.echoes
    tap(app, pg.K_ESCAPE)
    choose(app, "Flight plan")
    assert app.page == "brief" and app.mission == 2 and not app.academy.training
    tap(app, pg.K_r)
    app.advance(LIMIT / HZ)
    assert "Time ran out" in screen(app)
    tap(app, pg.K_ESCAPE)
    assert app.page == "brief" and app.mission == 2


def test_graveyard_refuses_a_late_wing_and_requires_center_hits() -> None:
    d = Rehearsal(2, 1, (wing("left"),))
    _fly(d, CROSSING, Input(dx=1))
    _fly(d, OPEN, Input())
    _fly(d, HZ, Input(fire=True, focus=True))
    _fly(d, REWIND, Input(rewind=True))
    assert d.done and not d.passed and "together" in d.result
    # A real overlap still needs an explicit rewind, even after the left echo fades.
    d = Rehearsal(2, 1, (wing("left"),))
    _fly(d, CROSSING, Input(dx=1, fire=True))
    _fly(d, OPEN, Input(fire=True, focus=True))
    assert not d.done
    _fly(d, REWIND, Input(rewind=True))
    assert d.passed
    final = Rehearsal(2, 1, prepared(2, 1))
    assert final.message() == SCRIPT["kit_middle"]
    _fly(final, SAVE + HZ, Input())
    assert "turret" in final.result and not final.passed
    final = Rehearsal(2, 1, prepared(2, 1))
    _fly(final, 10 * HZ, Input(fire=True, focus=True))
    _fly(final, SAVE, Input())
    assert not final.game.turret_hp and "missed the overlap" in final.result


def test_blackout_requires_the_crossing_and_then_a_live_switch() -> None:
    left = prepared(1, 2)
    second = Rehearsal(1, 2, left)
    assert second.message() == SCRIPT["mara_cross"]
    _fly(second, CROSS_START, Input(dx=1))
    assert second.target == 640
    _fly(second, HZ, Input())
    assert "long light passed" in second.result and not second.game.crossed
    second = Rehearsal(1, 2, left)
    _fly(second, CROSS_START, Input())
    _fly(second, CROSSING, Input(dx=1))
    _fly(second, 5 * HZ, Input())
    assert second.game.crossed and "ran out of time" in second.result


def test_fracture_mark_and_last_light_scan_are_measured_from_actual_input() -> None:
    d = Rehearsal(3, 1)
    _fly(d, NODE_LOCK - 1, Input())
    assert not d.done
    d.step(Input())
    assert not d.passed and "missed the node" in d.result
    d.step(Input())
    assert d.game.tick == NODE_LOCK
    for tick in (4 * HZ - 1, 4 * HZ, 12 * HZ + COPY_LENGTH - 1, 12 * HZ + COPY_LENGTH):
        d = Rehearsal(4, 1)
        _fly(d, tick - 1, Input())
        d.step(Input(fire=True))
        assert d.done == (0 <= d.game.copy_age < COPY_LENGTH)
        if d.done:
            assert "Scanned shot" in d.result and not d.passed


@pytest.mark.usefixtures("desktop")
def test_guidance_tracks_the_current_lane_and_bound_keys(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.bind(2, pg.K_a)
    app.settings.bind(4, pg.K_SPACE)
    first = Rehearsal(3, 1)
    _fly(first, 2 * HZ, Input())
    assert "Fly A" in instruction(app.ui, first)[1]
    first.game.pilot = Pose(280, 570)
    assert "tap A" in instruction(app.ui, first)[1]
    first.game.pilot = Pose(223, 400)
    assert "Tap DOWN" in instruction(app.ui, first)[1]
    last = Rehearsal(4, 1)
    _fly(last, 3 * HZ, Input())
    assert "Release SPACE" in instruction(app.ui, last)[1]
    assert "scans" in note(last)
    final = Rehearsal(1, 1, prepared(1, 1))
    final.game.pilot = Pose(1000, 570)
    assert "RETURN LEFT" in instruction(app.ui, final)[0]
    final.game.pilot = Pose(810, 570)
    assert "WAIT FOR THE LONG LIGHT" in instruction(app.ui, final)[0]
    assert "Fly A" in instruction(app.ui, final)[1]
    final.game.pilot = Pose()
    for tick in range(OPEN + SYNC):
        final.step(campaign_inputs(1, 1, tick))
    assert final.game.opened and not final.done
    _fly(final, REWIND, Input(rewind=True))
    assert not final.passed and "final flight" in final.result
    final = Rehearsal(2, 1, prepared(2, 1))
    final.game.pilot = Pose(220, 570)
    assert "RETURN TO CENTER" in instruction(app.ui, final)[0]
    final.game.pilot = Pose()
    for tick in range(OPEN + SYNC):
        final.step(campaign_inputs(2, 2, tick))
    _fly(final, LIMIT, Input())
    assert "After the link" in final.result
    final = Rehearsal(4, 1, prepared(4, 1, silent=True))
    for tick in range(OPEN + SYNC):
        final.step(campaign_inputs(4, 1, tick, silent=True))
    assert final.game.opened
    _fly(final, CROSSING, Input(dx=-1, fire=True))
    assert instruction(app.ui, final)[0] == "TURRET"
