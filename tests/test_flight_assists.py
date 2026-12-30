"""Campaign accessibility, recording boundaries and guest isolation."""

import json
from dataclasses import replace
from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import best_file
from echo.challenges import RUSH
from echo.controls import Settings, focus_aim
from echo.convoy import LANES, Convoy
from echo.replay import Replay
from echo.reports import load_report
from echo.sim import CORE, HZ, RELAYS, Game, Input, Pose, Track
from echo.study import outcome
from tests.test_academy import choose
from tests.test_app import key, tap
from tests.test_campaign_flow import fly, launch
from tests.test_coaching import screen

pytestmark = pytest.mark.usefixtures("desktop")


def change(app: App, option: str) -> None:
    choose(app, "Settings")
    choose(app, "Flight assists")
    choose(app, option)
    tap(app, pg.K_ESCAPE)
    tap(app, pg.K_ESCAPE)


def test_assisted_clear_replays_without_crediting_medals(tmp_path: Path) -> None:
    app = App(tmp_path)
    change(app, "Aim assist")
    assert app.settings.aim and app.campaign_folder == tmp_path / "assisted"
    launch(app, 0)
    fly(app, 0)
    assert "ASSISTED" in screen(app) and app.progress.cleared == 1
    assert not app.award and not app.pilot.missions
    assert not best_file(tmp_path, 0, 1).exists()
    replay = Replay.load(app.best_path)
    assert replay and replay == app.latest
    other = App(tmp_path)
    assert other.settings.aim and other.best == replay
    other.challenges.import_bests()
    assert not other.pilot.missions
    change(other, "Aim assist")
    assert not other.best and other.campaign_folder == tmp_path
    other.begin(0)
    tap(other, pg.K_ESCAPE)
    choose(other, "Launch flight")
    fly(other, 0)
    assert other.award and other.pilot.missions and Replay.load(other.best_path)
    assert Replay.load(app.best_path) == replay


def test_slow_motion_uses_real_hold_duration_and_locks_settings_during_pause(
    tmp_path: Path,
) -> None:
    app = App(tmp_path)
    choose(app, "Settings")
    choose(app, "Flight assists")
    tap(app, pg.K_LEFT)
    assert app.settings.speed == 80
    tap(app, pg.K_ESCAPE)
    tap(app, pg.K_ESCAPE)
    app.activate("How to play")
    assert "Rewind · hold 0.75 s" in screen(app)
    choose(app, "Launch flight")
    app.advance(1.25)
    assert app.game.tick == HZ and "ASSIST 80%" in screen(app)
    tap(app, pg.K_ESCAPE)
    choose(app, "Settings")
    choose(app, "Flight assists")
    assert "TITLE ONLY" in screen(app)
    choose(app, "Flight speed")
    choose(app, "Adaptive pace")
    assert not app.settings.adaptive and app.settings.speed == 80
    choose(app, "High contrast")
    assert app.settings.contrast
    for _ in range(3):
        tap(app, pg.K_ESCAPE)
    key(app, pg.K_r)
    app.advance(0.74)
    assert app.page == "play"
    app.advance(0.01)
    assert app.game.outcome == "rewind" and app.page == "lost"


def test_adaptive_pace_only_counts_actual_losses_and_resets(tmp_path: Path) -> None:
    app = App(tmp_path)
    change(app, "Adaptive pace")
    app.settings.reduced = True
    app.launch()
    key(app, pg.K_r)
    app.advance(0.6)
    key(app, pg.K_r, False)
    assert app.sortie_losses == 0 and app.next_speed == 100
    for speed in (100, 80, 80, 60, 60):
        choose(app, "Discard & fly")
        app.advance(60)
        assert app.game.outcome == "hit"
        assert app.next_speed == speed and f"NEXT FLIGHT {speed}%" in screen(app)
    choose(app, "End sortie")
    choose(app, "End sortie")
    app.launch()
    assert app.sortie_losses == 0 and app.flight_speed == 100


@pytest.mark.parametrize(("speed", "frames"), [(60, 60), (80, 45), (100, 36)])
def test_rewind_registers_on_the_displayed_frame(tmp_path: Path, speed: int, frames: int) -> None:
    Settings(speed=speed).save(tmp_path / "settings.json")
    app = App(tmp_path)
    app.launch()
    key(app, pg.K_r)
    for _ in range(frames - 1):
        app.advance(1 / 60)
    assert app.game.outcome == "flying"
    app.advance(1 / 60)
    assert app.game.outcome == "rewind"


def test_full_squadron_leaves_room_for_the_last_transmission(tmp_path: Path) -> None:
    app = App(tmp_path)
    change(app, "Adaptive pace")
    app.settings.reduced = True
    app.launch((Track(), Track(), Track()))
    app.advance(60)
    retry = screen(app)
    assert "SLOTS FULL" in retry and app.radio.loss[1] in retry
    assert any("FLIGHT 01" in line and "NEXT FLIGHT 100%" in line for line in retry.splitlines())


def test_assists_never_change_challenge_or_lesson_clock(tmp_path: Path) -> None:
    Settings(speed=60, aim=True, adaptive=True).save(tmp_path / "settings.json")
    app = App(tmp_path)
    app.launch()
    app.advance(1)
    assert app.game.tick == 72
    app.goto("title")
    app.activate("How to play")
    tap(app, pg.K_r)
    app.advance(1)
    assert app.game.tick == HZ
    tap(app, pg.K_ESCAPE)
    choose(app, "Flight plan")
    tap(app, pg.K_ESCAPE)
    choose(app, "Challenges")
    choose(app, RUSH)
    app.advance(1)
    assert app.game.tick == HZ and "ASSIST" not in screen(app)


def test_guest_assisted_launch_is_flagged_without_touching_the_owner(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.start_guest()
    change(app, "High contrast")
    assert not app.settings.assisted
    change(app, "Flight speed")
    app.launch()
    assert app.report
    path = app.report.path
    app.end_guest()
    report = load_report(path)
    assert report and report.flights[0].assisted and outcome(report) == "assisted"
    assert app.settings == Settings()
    data = json.loads(path.read_text())
    data["flights"][0]["assisted"] = 1
    path.write_text(json.dumps(data))
    assert load_report(path) is None
    del data["flights"][0]["assisted"]
    path.write_text(json.dumps(data))
    legacy = load_report(path)
    assert legacy and not legacy.flights[0].assisted


def test_focus_help_never_overrides_steering_or_chases_a_closed_lane() -> None:
    aiming = Input(fire=True, focus=True)
    game = Game()
    game.pilot = Pose(x=RELAYS[0][0] - 45)
    assert focus_aim(game, aiming).dx == 1
    for manual in (
        Input(),
        Input(fire=True),
        Input(focus=True),
        aiming._replace(dx=-1),
        aiming._replace(dy=1),
    ):
        assert focus_aim(game, manual) == manual
    for _ in range(45):
        game.step(focus_aim(game, aiming))
    assert game.inputs[0].dx == 1 and not game.inputs[-1].dx
    assert abs(game.pilot.x - RELAYS[0][0]) <= 0.7
    game.opened = game.tick
    game.pilot = Pose(x=RELAYS[0][0] + 25)
    assert focus_aim(game, aiming) == aiming
    game.pilot = Pose(x=CORE[0] + 32)
    assert focus_aim(game, aiming).dx == -1
    game.pilot = Pose(x=CORE[0] + 70)
    assert focus_aim(game, aiming) == aiming
    escort = Convoy()
    escort.pilot = Pose(x=LANES[0] - 40)
    assert focus_aim(escort, aiming).dx == 1


@pytest.mark.parametrize(
    "setting", [{"speed": 80.0}, {"speed": 0}, {"aim": 1}, {"adaptive": "off"}, {"contrast": []}]
)
def test_invalid_assists_are_rejected(tmp_path: Path, setting: dict[str, object]) -> None:
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"music": 0, **setting}))
    assert Settings.load(path) == Settings()
    path.write_text('{"music": 0}')
    assert Settings.load(path) == replace(Settings(), music=0)
