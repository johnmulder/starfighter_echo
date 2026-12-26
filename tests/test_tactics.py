"""Pilot-facing replay controls, training isolation and comparison from a fresh launch."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.challenges import DAILY, RUSH, SURVIVAL
from echo.graphics import px
from echo.replay import Replay
from echo.sim import HZ, OPEN, REWIND
from echo.tactics import BAR, CHART, ROWS
from echo.training import prepared
from tests.test_academy import choose
from tests.test_app import key, tap
from tests.test_challenges import clear_boss, hold
from tests.test_missions import campaign_clear, campaign_inputs

pytestmark = pytest.mark.usefixtures("desktop")


def files(folder: Path) -> dict[Path, bytes]:
    return {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_death_to_warning_to_dodge_and_exact_retry(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.launch()
    a.advance(10)
    a.advance(1)
    tap(a, pg.K_DOWN)
    source = a.game
    before = files(tmp_path)
    tap(a, pg.K_r)
    t = a.tactics
    assert t and a.page == "review" and t.tick == source.tick - 3 * HZ
    a.advance(1)
    assert t.tick == source.tick - 5 * HZ // 2
    a.advance(5)
    a.draw()
    assert not a.playing and vars(t.pb.game) == vars(source)
    tap(a, pg.K_x)
    a.draw()
    tap(a, pg.K_LEFT)
    warning = t.tick
    assert 0 < warning < source.tick and a.page == "timeline"
    tap(a, pg.K_RIGHT)
    assert t.tick == source.tick
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_LEFT)
    assert t.tick == source.tick - 1
    tap(a, pg.K_RIGHT)
    tap(a, pg.K_r)
    assert t.branch and t.branch.tick == source.tick - 1
    a.advance(1)
    assert a.page == "take_result"
    a.draw()
    tap(a, pg.K_ESCAPE)
    assert t.tick == source.tick
    t.scrub(source.tick - HZ)
    tap(a, pg.K_r)
    key(a, pg.K_RIGHT)
    a.advance(1)
    key(a, pg.K_RIGHT, False)
    assert a.page == "takeover" and t.branch.outcome == "flying"
    assert t.branch.tick == source.tick and t.branch.pilot != source.pilot
    a.draw()
    tap(a, pg.K_r)
    assert t.branch.tick == source.tick - HZ
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    a.advance(50)
    assert a.page == "take_pause" and t.branch.tick == source.tick - HZ
    choose(a, "Return to replay")
    assert t.tick == source.tick - HZ and not a.playing
    tap(a, pg.K_ESCAPE)
    assert a.page == "lost" and a.selection == 1 and not a.transitioning
    assert a.game is source and a.progress.deaths == 1 and a.flight_no == 1
    assert files(tmp_path) == before


def test_keyboard_speeds_pointer_markers_and_reduced_motion(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    a.settings.bind(5, pg.K_RCTRL)
    a.open_replay(Replay.from_game(campaign_clear(1)))
    t = a.tactics
    assert t
    a.advance(2)
    assert not t.tick and not a.playing
    tap(a, pg.K_RCTRL)
    tap(a, pg.K_DOWN)
    tap(a, pg.K_z)
    tap(a, pg.K_z)
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_z)
    a.advance(1)
    assert t.tick == HZ // 4
    key(a, pg.K_RIGHT)
    a.advance(0.1)
    assert t.tick == HZ // 4 + 1
    a.advance(0.2)
    key(a, pg.K_RIGHT, False)
    assert t.tick > HZ and not a.playing
    a.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=px(sum(BAR) / 2, 660)))
    assert abs(t.tick - t.duration / 2) <= 1
    a.event(pg.event.Event(pg.MOUSEMOTION, buttons=(1, 0, 0), pos=px(BAR[1], 660), rel=(10, 0)))
    assert t.tick == t.duration
    tap(a, pg.K_RCTRL)
    mark = next(m for m in t.timeline.marks if m.label == "Relays linked")
    x = CHART[0] + (CHART[1] - CHART[0]) * mark.tick / t.duration
    a.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=px(x, ROWS[mark.lane])))
    assert t.tick == mark.tick == t.pb.game.opened
    choose(a, "Squadron paths")
    assert t.paths and t.paths.tracks[0] == t.timeline.track
    tap(a, pg.K_DOWN)
    assert a.solo == 0
    a.draw()
    tap(a, pg.K_ESCAPE)
    assert a.page == "timeline" and a.solo == -1 and t.tick == mark.tick
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    assert a.page == "title" and not a.playback


def test_plan_uses_highlighted_full_slot_choice_without_committing_it(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.story = False
    a.settings.bind(6, pg.K_q)
    tracks = (*prepared(2, 1), *prepared(0, 1))
    a.launch(tracks)
    key(a, pg.K_q)
    a.advance(REWIND / HZ)
    key(a, pg.K_q, False)
    a.advance(1)
    assert a.page == "lost"
    for index in (0, 1, 2, 3, 4):
        a.selection = index
        planned = a.next_echoes()
        tap(a, pg.K_x)
        tap(a, pg.K_q)
        t = a.tactics
        assert t and t.paths and a.page == "paths"
        assert tuple(t.paths.tracks.values()) == planned
        a.draw()
        tap(a, pg.K_ESCAPE)
        assert a.page == "analysis"
        tap(a, pg.K_ESCAPE)
        assert a.page == "lost" and a.selection == index
        assert a.game.echoes == tracks and a.flight_no == 1


@pytest.mark.parametrize("mode", [RUSH, DAILY, SURVIVAL])
def test_instant_review_never_charges_a_challenge_or_spare(tmp_path: Path, mode: str) -> None:
    a = App(tmp_path)
    a.challenges.start(mode)
    a.advance(60)
    assert a.page == "results"
    ch = a.challenges
    state = ch.ticks, ch.spares, list(ch.splits), a.flight_no
    before = files(tmp_path)
    tap(a, pg.K_r)
    t = a.tactics
    assert t and t.pb.replay.outcome == "hit"
    tap(a, pg.K_r)
    a.draw()
    a.advance(20)
    a.draw()
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    assert a.page == "results" and (ch.ticks, ch.spares, ch.splits, a.flight_no) == state
    assert files(tmp_path) == before


@pytest.mark.parametrize("faster_second", [True, False])
def test_two_clears_survive_restart_and_hold_shorter_endpoint(
    tmp_path: Path, faster_second: bool
) -> None:
    a = App(tmp_path)
    a.settings.story = False
    for delay in (int(faster_second), int(not faster_second)):
        a.goto("title")
        a.launch(prepared(0, 1))
        clear_boss(a, delay=delay)
    assert a.record == faster_second
    before = files(tmp_path)
    b = App(tmp_path)
    choose(b, "Best replay")
    t = b.tactics
    assert t
    b.advance(1)
    tap(b, pg.K_x)
    choose(b, "Compare clears")
    assert t.right and t.left.replay.duration < t.right.replay.duration
    b.advance(t.left.replay.duration / HZ + 0.25)
    assert t.left.game.outcome == "won" and t.right.game.outcome == "flying" and b.playing
    b.draw()
    b.advance(2)
    assert not b.playing and t.right.game.outcome == "won"
    t.scrub(OPEN)
    assert t.left.game.tick == t.right.game.tick == OPEN
    tap(b, pg.K_ESCAPE)
    assert b.page == "timeline" and t.pb.game.tick == HZ
    assert files(tmp_path) == before


def test_two_successful_guest_takeovers_after_a_loss_compare_without_scoring(
    tmp_path: Path,
) -> None:
    a = App(tmp_path)
    a.start_guest()
    a.settings.story = False
    a.launch(prepared(0, 1))
    a.advance(8)
    a.advance(1)
    before = files(tmp_path)
    guest_files = files(a.folder)
    tap(a, pg.K_r)
    t = a.tactics
    assert t
    t.scrub(0)
    tap(a, pg.K_r)
    for delay in (0, 1):
        if delay:
            choose(a, "Retry takeover")
        g = t.branch
        assert g
        while a.page == "takeover":
            c = campaign_inputs(0, 1, g.tick)
            hold(a, c._replace(fire=c.fire and not 20 * HZ <= g.tick < (20 + delay) * HZ))
            a.advance(1 / HZ)
        for code in a.settings.keys:
            key(a, code, False)
        assert g.outcome == "won" and a.page == "take_result"
        choose(a, "Compare clears")
        if not delay:
            assert t.message and a.page == "take_result"
    assert a.page == "compare" and t.right
    a.advance(2 * t.duration / HZ)  # Retain the instant replay's half speed.
    assert t.left.game.outcome == t.right.game.outcome == "won"
    a.draw()
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    assert a.page == "lost" and a.game.outcome == "hit"
    assert not a.progress.cleared and not a.award and not a.latest
    assert files(a.folder) == guest_files and files(tmp_path) == before
    a.end_guest()
    assert not a.practice_wins and not a.tactics


@pytest.mark.parametrize("flight", [0, 1])
def test_first_time_pilot_can_fly_either_academy_demonstration_pass(
    tmp_path: Path, flight: int
) -> None:
    a = App(tmp_path)
    choose(a, "Flight Academy")
    choose(a, "Watch demonstration")
    demo = a.academy.demo
    assert demo
    a.advance(16.25 + 18 * flight)
    tick = demo.tick
    tap(a, pg.K_UP)
    t = a.tactics
    assert t and a.page == "timeline" and t.tick == demo.game.tick and demo.paused
    assert t.pb.game.track == demo.game.track
    tap(a, pg.K_r)
    a.advance(1)
    assert t.branch and len(t.branch.echoes) == flight
    if not flight:
        assert "save" not in a.ui.hint(t.branch).lower()
    tap(a, pg.K_ESCAPE)
    choose(a, "Return to replay")
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    assert a.page == "demo" and demo.paused and demo.tick == tick
    a.draw()
    assert not files(tmp_path)
