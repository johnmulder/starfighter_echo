"""Run the guest handout's two-flight rescue with keyboard events and no deaths."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import Progress, plan_hint
from echo.controls import Settings
from echo.sim import BEAM_START, CORE, HZ, OPEN, REWIND, SPEED, SYNC, Game, Input, Pose, Shot
from echo.study import outcome
from echo.training import CROSSING, prepared
from tests.test_academy import choose
from tests.test_app import key, tap
from tests.test_coaching import screen


def _watch(app: App, clip: str) -> None:
    assert app.page == "story" and app.story.clip == clip
    app.draw()
    app.advance(app.story.duration)


def _fire_under_wing(app: App, direction: int) -> None:
    assert app.page == "play" and not app.game.tick
    if not app.settings.auto_fire:
        key(app, pg.K_z)
    key(app, direction)
    app.advance(1.05)
    key(app, direction, False)
    key(app, pg.K_x)
    app.advance(18 - 1.05)
    app.draw()


@pytest.mark.usefixtures("desktop")
@pytest.mark.parametrize(
    ("side", "mode"),
    [("left", "default"), ("right", "muted-reduced"), ("left", "no-scenes")],
)
def test_two_pass_guest_rescue(tmp_path: Path, side: str, mode: str) -> None:
    owner = Progress(cleared=2, deaths=4, rewinds=7)
    owner.save(tmp_path / "campaign.json")
    Settings(difficulty=2).save(tmp_path / "settings.json")
    app = App(tmp_path)
    choose(app, "Flight Academy")
    choose(app, "Playtests")
    choose(app, "Start guest session")
    guest = app.folder
    assert guest != tmp_path and app.progress == Progress()
    rewind = pg.K_r
    if mode == "muted-reduced":
        choose(app, "Settings")
        choose(app, "Voice")
        for _ in range(10):
            tap(app, pg.K_LEFT)
        choose(app, "Reduced motion")
        tap(app, pg.K_ESCAPE)
        assert app.settings.reduced and not app.audio.voice
    elif mode == "no-scenes":
        choose(app, "Settings")
        choose(app, "Story scenes")
        choose(app, "Auto fire")
        choose(app, "Remap controls")
        choose(app, "Rewind")
        rewind = pg.K_BACKSPACE
        tap(app, rewind)
        tap(app, pg.K_ESCAPE)
        tap(app, pg.K_ESCAPE)
        assert app.settings.auto_fire and not app.settings.story

    choose(app, "Launch sortie")
    if mode != "no-scenes":
        _watch(app, "intro")
    assert app.page == "brief" and app.options() == ("Launch flight",)
    assert "Fire from launch and fly right." in screen(app)
    choose(app, "Launch flight")
    first, other = (pg.K_LEFT, pg.K_RIGHT) if side == "left" else (pg.K_RIGHT, pg.K_LEFT)
    _fire_under_wing(app, first)
    assert app.game.opened is None and app.game.lit.count(True) == 1
    expected = f"{side.capitalize()} ready. Hold {pg.key.name(rewind).upper()} for 0.6 s"
    assert expected in app.ui.hint(app.game)
    key(app, rewind)
    app.advance(REWIND / HZ)
    for code in (pg.K_z, pg.K_x, rewind):
        key(app, code, False)
    assert app.page == "lost" and app.game.outcome == "rewind"
    app.advance(0.6)
    recorded = app.game.track
    target = "right" if side == "left" else "left"
    retry = screen(app)
    assert f"Your echo takes {side}. You take {target}." in retry
    assert f"Fire from launch. Keep {target} lit 16.0–" in retry
    choose(app, "Save echo & fly")
    if mode != "no-scenes":
        assert app.story.side == side and not app.story.lead
        _watch(app, "echo")
    assert app.game.echoes == (recorded,)
    _fire_under_wing(app, other)
    link_tick = app.game.opened
    assert link_tick
    key(app, pg.K_x, False)
    key(app, first)
    app.advance(1.05)
    key(app, first, False)
    key(app, pg.K_x)
    app.advance(12)
    key(app, pg.K_z, False)
    key(app, pg.K_x, False)
    assert app.game.outcome == "won"
    if app.transitioning:
        app.advance(0.8)
    if mode != "no-scenes":
        _watch(app, "home")
    assert app.page == "won" and app.progress.cleared == 1
    assert app.progress.rewinds == 1 and app.progress.deaths == 0

    tap(app, pg.K_ESCAPE)
    choose(app, "End playtest")
    choose(app, "Finish session")
    assert app.page == "reports" and app.folder == tmp_path and not guest.exists()
    assert app.progress == owner and app.settings == Settings(difficulty=2)
    report = app.academy.view
    assert report and outcome(report) == "linked"
    saved, won = report.flights
    assert saved.outcome == "rewind" and saved.usable_wing == side
    assert won.changed_wings and won.link_tick == link_tick and won.outcome == "won"
    assert all(f.difficulty == "Arcade" and not f.academy_used for f in report.flights)


@pytest.mark.usefixtures("desktop")
@pytest.mark.parametrize(("offset", "correction"), [(40, pg.K_a), (-40, pg.K_d)])
def test_recover_from_missing_the_turret(tmp_path: Path, offset: int, correction: int) -> None:
    app = App(tmp_path)
    app.settings.keys[2:4] = [pg.K_a, pg.K_d]
    app.settings.keys[5] = pg.K_LSHIFT
    app.launch(prepared(0, 1))
    g = app.game
    key(app, pg.K_z)
    key(app, pg.K_d)
    app.advance(CROSSING / HZ)
    key(app, pg.K_d, False)
    key(app, pg.K_LSHIFT)
    app.advance((OPEN + SYNC - 1 - CROSSING) / HZ)
    assert g.opened
    key(app, pg.K_LSHIFT, False)
    key(app, pg.K_a)
    app.advance(CROSSING / HZ - offset / SPEED)
    key(app, pg.K_a, False)
    assert g.pilot.x == pytest.approx(CORE[0] + offset)
    cue = f"Tap {pg.key.name(correction).upper()} to line up with the turret."
    assert f"Hold L SHIFT. {cue}" in screen(app)
    key(app, pg.K_LSHIFT)
    app.advance(0.5)
    hp = g.turret_hp
    app.advance(0.5)
    assert g.turret_hp == hp > 0 and app.ui.hint(g) == cue
    app.settings.hints = False
    assert cue not in screen(app)
    app.settings.hints = True
    key(app, correction)
    app.advance(0.25)
    key(app, correction, False)
    assert app.ui.hint(g) == "Focus fire on the turret."
    app.advance(12)
    assert g.outcome == "won"


@pytest.mark.usefixtures("desktop")
@pytest.mark.parametrize("late", [False, True])
def test_missed_link_keeps_the_original_wing_for_a_third_launch(tmp_path: Path, late: bool) -> None:
    app = App(tmp_path)
    app.settings.story = False
    app.settings.reduced = True
    app.settings.bind(6, pg.K_BACKSPACE)
    app.settings.bind(1, pg.K_s)
    app.launch()

    def end_pass() -> None:
        key(app, pg.K_BACKSPACE)
        app.advance(REWIND / HZ)
        for code in (pg.K_z, pg.K_x, pg.K_BACKSPACE):
            key(app, code, False)
        assert app.page == "lost"

    _fire_under_wing(app, pg.K_LEFT)
    end_pass()
    original = app.game.track
    tap(app, pg.K_z)
    assert app.game.echoes == (original,)

    def cross_right(at: float) -> None:
        key(app, pg.K_z)
        app.advance(at)
        key(app, pg.K_RIGHT)
        app.advance(1.05)
        key(app, pg.K_RIGHT, False)
        key(app, pg.K_x)
        app.advance(18.8 - at - 1.05)
        assert 0 < app.game.sync < SYNC

    if late:
        cross_right(17.4)
        assert "Link missed" in app.ui.hint(app.game)
        app.advance(1.65)
        assert 0 < app.game.peak_sync < SYNC
        evidence = "The relays need more time together."
    else:
        _fire_under_wing(app, pg.K_LEFT)
        assert "Link missed" in app.ui.hint(app.game)
        app.advance(1.7)
        evidence = "You and your echo both held the left relay."
    assert "Link missed. Hold BACKSPACE for 0.6 s" in screen(app)
    app.settings.hints = False
    assert "Link missed. Hold" not in screen(app)
    app.settings.hints = True
    end_pass()
    retry = screen(app)
    assert evidence in retry and "Press S for Discard & fly" in retry
    tap(app, pg.K_s)
    assert "Keep your saved echoes." in screen(app)
    tap(app, pg.K_z)
    assert app.game.echoes == (original,)
    cross_right(17.2)
    assert "Both lit" in app.ui.hint(app.game)
    app.advance(0.5)
    assert app.game.opened and app.flight_no == 3 and app.progress.deaths == 0


def test_beam_warning_takes_priority_over_center_correction() -> None:
    g = Game()
    g.pilot = Pose(CORE[0] + 40, 570)
    g.opened = OPEN + SYNC - 1
    g.tick = BEAM_START - 1
    g.step(Input())
    assert "Beam locked" in plan_hint(g, guide=True)
    g.turret_hp = 0
    g.step(Input())
    assert "Tap LEFT to line up with the core." in plan_hint(g, guide=True)


@pytest.mark.usefixtures("desktop")
def test_hit_preserves_a_useful_wing_and_gets_the_loss_reaction(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.launch()
    _fire_under_wing(app, pg.K_RIGHT)
    g = app.game
    g.bullets.append(Shot(g.pilot.x, g.pilot.y, 0, 0, -1))
    app.advance(1)
    assert g.outcome == "hit" and app.progress.deaths == 1
    app.advance(1)
    assert "Your echo takes right. You take left." in screen(app)
    key(app, pg.K_z, False)
    key(app, pg.K_x, False)
    choose(app, "Save echo & fly")
    assert app.story.clip == "echo" and app.story.side == "right" and app.story.lead
    _watch(app, "echo")
    assert app.game.echoes == (g.track,)
