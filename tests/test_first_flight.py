"""Run the guest handout's two-flight rescue with keyboard events and no deaths."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import Progress
from echo.controls import Settings
from echo.sim import HZ, REWIND, Shot
from echo.study import outcome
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
