"""A plot is a reading of the Hunter's windup, never a change to the battle."""

import pytest

from echo.replay import Playback, Replay
from echo.sim import HUNTER_WINDUP, HZ, LIMIT, Game, Pose, Track, hunter_target
from echo.watch import FRACTURE, LOCKS, Watch, standard_fracture
from tests.test_watch import play


@pytest.mark.parametrize("at", LOCKS)
def test_each_plot_window_matches_a_live_attack(at: int) -> None:
    flight = standard_fracture()
    assert flight.outcome == "won" and flight.node_down
    cursor = Playback(Replay.from_game(flight))
    assert not cursor.seek(at - 1).hunter
    mark = cursor.seek(at).hunter
    assert mark and mark == hunter_target(flight.echoes, at)
    for tick in (at, at + HUNTER_WINDUP - 1):
        g = play(FRACTURE, until=tick, skip=(8.5,))
        assert g.next_lock == at and g.flash()
        assert g.answered_at == tick and not g.next_lock
        assert not g.flash() and not g.lamp
        assert g.power == play(FRACTURE, until=tick, skip=(8.5,)).power
    impact = cursor.seek(at + HUNTER_WINDUP).hunter
    assert impact and impact.active and impact.owner == mark.owner
    for tick in (at - 1, at + HUNTER_WINDUP):
        g = play(FRACTURE, until=tick, skip=(8.5,))
        assert not g.flash() and not g.answered


def test_no_mark_costs_only_the_watch_and_stars_still_reflect_orders() -> None:
    g = play(FRACTURE, skip=(8.5,))
    assert g.failure == "No strike plotted" and g.tick == LOCKS[-1] + HUNTER_WINDUP
    assert not g.next_lock and g.flight and g.flight.outcome == "won"
    assert play(FRACTURE, skip=(11,)).stars == 1
    assert play(FRACTURE, skip=(32,)).failure == "Open a private channel missed"
    last = play(FRACTURE, until=LIMIT - 1)
    last.power[1] = 25 * HZ
    last.step()
    assert last.stars == 2
    assert Watch(FRACTURE).flight is g.flight and not g.recorded


def test_course_uses_the_fixed_mark_even_after_the_echo_fades() -> None:
    lock = LOCKS[0]
    echo = Track([Pose(1080, 540)] * lock + [Pose(140, 540)])
    g = Watch(FRACTURE, Game([echo], mission=3))
    g.tick = lock + HZ
    assert g.flash() and g.course == "port" and "port" in g.orders[3].name
    actual = play(FRACTURE)
    assert actual.course == "starboard" and "starboard" in actual.orders[4].name
    missing = Watch(FRACTURE, Game(mission=3))
    missing.tick = lock
    assert not missing.flash() and not missing.answered
