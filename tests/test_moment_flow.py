"""Practice a failed maneuver through the campaign's keyboard controls."""

from copy import deepcopy
from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import Progress, budget
from echo.controls import Settings
from echo.convoy import CONVOY, Convoy
from echo.sim import CORE, CROSS_START, HZ
from tests.test_academy import choose, rewind
from tests.test_app import key, tap
from tests.test_challenges import clear_boss
from tests.test_coaching import screen
from tests.test_first_flight import _fire_under_wing
from tests.test_tactics import files

pytestmark = pytest.mark.usefixtures("desktop")


def test_guest_repeats_the_hit_then_dodges_and_keeps_the_real_retry(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.start_guest()
    a.settings.story = False
    tap(a, pg.K_z)
    tap(a, pg.K_z)
    a.advance(10)
    a.advance(1)
    source = a.game
    assert a.page == "lost" and source.outcome == "hit"
    assert a.report and len(a.report.flights) == 1
    assert "Practice this moment" in screen(a)
    tap(a, pg.K_DOWN)
    original = deepcopy(vars(source))
    owner, guest = files(tmp_path), files(a.folder)

    tap(a, pg.K_RIGHT)
    t = a.tactics
    assert t and t.moment and t.branch and a.page == "moment_ready"
    assert t.moment.at == source.tick and t.moment.start < source.tick < t.moment.end
    a.advance(30)
    assert t.branch.tick == t.moment.start
    assert t.branch.inputs == source.inputs[: t.moment.start]
    assert t.moment.cue in screen(a)
    tap(a, pg.K_z)
    a.advance(20)
    assert a.page == "take_result" and not t.passed
    assert "TRY AGAIN" in screen(a)
    assert t.branch.tick == source.tick and t.branch.outcome == "hit"
    choose(a, "Retry moment")
    key(a, pg.K_LEFT)
    a.advance(20)
    key(a, pg.K_LEFT, False)
    assert a.page == "take_result" and t.passed
    assert t.branch.tick == t.moment.end and t.branch.outcome == "flying"
    assert "GOAL MET" in screen(a)
    tap(a, pg.K_ESCAPE)
    assert a.page == "lost" and not a.transitioning and not a.tactics and not a.playback
    assert a.game is source and vars(source) == original and a.selection == 1
    assert a.progress == Progress(deaths=1) and a.sortie_losses == 1 and a.flight_no == 1
    assert not a.pilot.missions and not a.practice_wins and not a.latest and not a.award
    assert files(tmp_path) == owner and files(a.folder) == guest
    tap(a, pg.K_z)
    assert a.page == "play" and a.flight_no == 2 and not a.game.echoes
    assert len(a.report.flights) == 2 and not a.report.flights[-1].academy_used
    a.end_guest()


def test_assisted_clock_remaps_and_focus_loss_stay_local(tmp_path: Path) -> None:
    settings = Settings(speed=60, aim=True, auto_fire=True, hints=False, reduced=True)
    settings.bind(3, pg.K_d)
    settings.bind(6, pg.K_BACKSPACE)
    settings.save(tmp_path / "settings.json")
    a = App(tmp_path)
    a.launch()
    key(a, pg.K_z)  # Hold fire to stay silent with Auto fire on.
    a.advance(10)
    key(a, pg.K_z, False)
    tap(a, pg.K_RIGHT)
    assert a.page == "lost" and not a.tactics
    key(a, pg.K_d)
    t = a.tactics
    assert t and t.branch and t.moment and t.percent == 30 and not t.guidance
    start = t.moment.start
    ready = screen(a)
    assert t.moment.goal in ready and t.moment.cue not in ready
    tap(a, pg.K_LEFT)
    assert a.page == "moment_ready" and t.percent == 30
    key(a, pg.K_z)
    for _ in range(60):
        a.advance(1 / 60)
    key(a, pg.K_z, False)
    assert t.branch.tick == start + 30 * HZ // 100
    assert t.branch.pilot.x == CORE[0] and t.branch.inputs[-1].fire
    key(a, pg.K_d, False)
    key(a, pg.K_d)
    a.advance(1 / 6)
    key(a, pg.K_d, False)
    assert t.branch.pilot.x > CORE[0]
    key(a, pg.K_x)
    a.advance(1 / 12)
    assert t.branch.inputs[-1].dx == -1  # Focus aims back toward center.
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    paused = t.branch.tick
    a.advance(20)
    assert a.page == "take_pause" and t.branch.tick == paused and not a.controls.held
    assert "PRACTICE PAUSED" in screen(a)
    tap(a, pg.K_DOWN)
    tap(a, pg.K_DOWN)
    tap(a, pg.K_LEFT)
    assert t.percent == 60
    tap(a, pg.K_d)
    tap(a, pg.K_d)
    assert t.percent == 15
    tap(a, pg.K_DOWN)
    key(a, pg.K_d)
    assert t.guidance
    tap(a, pg.K_ESCAPE)
    assert not a.controls.held
    key(a, pg.K_d, False)
    assert a.page == "takeover" and t.branch.tick == paused
    key(a, pg.K_BACKSPACE)
    assert t.branch.tick == start
    a.advance(1)
    key(a, pg.K_BACKSPACE, False)
    assert t.branch.tick == start + 15 * HZ // 100 and not t.branch.rewind
    live = screen(a)
    assert t.moment.cue in live and "BACKSPACE" in live
    a.event(pg.event.Event(pg.JOYDEVICEREMOVED, instance_id=0))
    assert a.page == "take_pause"
    choose(a, "Resume")
    assert a.page == "takeover" and t.branch.tick == start + 15 * HZ // 100
    tap(a, pg.K_ESCAPE)
    choose(a, "Return to retry")
    assert a.page == "lost" and a.settings == settings and a.flight_speed == 60
    assert Settings.load(a.settings_path) == settings


def test_kestrel_hud_keeps_the_actual_hull_and_lane_goal(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.story = False
    a.settings.auto_fire = True
    a.select_mission(CONVOY)
    a.launch()
    key(a, pg.K_x)
    a.advance(60)
    key(a, pg.K_x, False)
    assert a.page == "lost" and a.game.outcome == "convoy"
    tap(a, pg.K_RIGHT)
    t = a.tactics
    assert t and t.moment and isinstance(t.branch, Convoy)
    tap(a, pg.K_z)
    hud = screen(a)
    assert t.moment.goal in hud and t.moment.cue in hud and "TAKEOVER" not in hud
    key(a, pg.K_LEFT)
    a.advance(2)
    key(a, pg.K_LEFT, False)
    a.advance(10)
    assert t.passed and t.branch.hull == t.branch.max_hull
    tap(a, pg.K_ESCAPE)
    assert isinstance(a.game, Convoy) and not a.game.hull and not a.progress.rescue


def test_correct_crossing_in_practice_then_win_with_original_left_echo(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.auto_fire = True
    a.progress.cleared = 1
    a.begin(1)
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_z)
    _fire_under_wing(a, pg.K_LEFT)
    rewind(a)
    key(a, pg.K_x, False)
    left = a.game.track
    tap(a, pg.K_z)
    a.advance(17)  # Wait in the middle through the entire long flash.
    rewind(a)
    assert a.game.echoes == (left,) and not a.game.crossed
    radio = deepcopy(vars(a.radio))
    tap(a, pg.K_RIGHT)
    t = a.tactics
    assert t and t.branch and t.branch.tick < CROSS_START
    tap(a, pg.K_z)
    a.advance((CROSS_START - t.branch.tick) / HZ * 100 / t.percent)
    key(a, pg.K_RIGHT)
    a.advance(5)
    key(a, pg.K_RIGHT, False)
    assert t.passed and t.branch.crossed
    tap(a, pg.K_ESCAPE)
    assert not a.game.crossed and a.progress.cleared == 1 and vars(a.radio) == radio
    choose(a, "Discard & fly")
    clear_boss(a)
    assert a.game.echoes[0] is left and a.progress.cleared == 2 and a.flight_no == 3


def test_practice_cannot_replace_an_echo_or_replenish_fracture_rewinds(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.story = False
    a.progress.cleared = 3
    a.begin(3)
    tap(a, pg.K_z)
    allowance = budget(3, a.settings.difficulty)
    assert allowance and allowance > 3
    for _ in range(3):
        rewind(a)
        tap(a, pg.K_z)
    assert len(a.game.echoes) == 3
    a.advance(15)
    a.advance(1)
    tap(a, pg.K_DOWN)
    tap(a, pg.K_DOWN)
    assert a.options()[a.selection] == "Replace echo 2"
    assert "Practice this moment" in screen(a)
    source = a.game
    planned = a.next_echoes()
    tap(a, pg.K_RIGHT)
    t = a.tactics
    assert t and t.branch and t.branch.echoes == source.echoes
    assert all(x is not y for x, y in zip(t.branch.echoes, source.echoes))
    tap(a, pg.K_ESCAPE)
    assert a.game is source and a.next_echoes() == planned and a.rewinds_left == allowance - 3
    tap(a, pg.K_z)
    assert a.game.echoes == planned and a.game.echoes[1] is source.track
    for _ in range(allowance - 4):
        rewind(a)
        tap(a, pg.K_z)
    a.advance(15)
    a.advance(1)
    assert a.page == "lost" and a.rewinds_left == 0
    tap(a, pg.K_RIGHT)
    tap(a, pg.K_z)
    a.advance(20)
    assert a.page == "take_result"
    choose(a, "Return to retry")
    assert a.page == "lost" and a.rewinds_left == 0
    assert a.options() == ("Restart sortie", "End sortie")


@pytest.mark.parametrize("academy", [False, True])
def test_useful_recording_and_simulator_keep_their_own_replay_controls(
    tmp_path: Path, academy: bool
) -> None:
    a = App(tmp_path)
    a.settings.story = False
    if academy:
        choose(a, "Flight Academy")
        choose(a, "Practice simulator")
        choose(a, "Split Gate")
        a.advance(10)
        a.advance(1)
    else:
        a.launch()
        a.advance(10)
        a.advance(1)
        assert a.moment
        choose(a, "Discard & fly")
        _fire_under_wing(a, pg.K_LEFT)
        rewind(a)
        key(a, pg.K_z, False)
        key(a, pg.K_x, False)
        assert a.game.track.relay_windows
    assert a.page == "lost" and "Practice this moment" not in screen(a)
    tap(a, pg.K_RIGHT)
    assert a.page == "lost" and not a.tactics
    tap(a, pg.K_r)
    assert a.page == "review" and a.tactics and not a.tactics.moment
    tap(a, pg.K_ESCAPE)
    assert a.page == "lost" and a.academy.practice == academy
