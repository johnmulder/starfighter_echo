"""Bridge responses use actual successful flights and half-open tick windows."""

import pytest

from echo.blackout import crossing_tick
from echo.convoy import LIFETIME
from echo.sim import BLACKOUT_PULSES, CROSS_START, HZ, Game, Input
from echo.training import CROSSING, prepared
from echo.watch import CONTACT, EMERGENCY, Watch
from tests.test_blackout import delayed_clear
from tests.test_convoy import clear_convoy, solo_convoy
from tests.test_missions import campaign_clear, campaign_inputs


def shifted(offset: int, difficulty: int) -> Game:
    game = Game(prepared(1, difficulty), mission=1, difficulty=difficulty)
    while game.outcome == "flying":
        t = game.tick
        move = int(CROSS_START + offset <= t < CROSS_START + offset + CROSSING)
        if 2020 <= t < 2020 + CROSSING:
            move = -1
        dy = campaign_inputs(1, 1, t, difficulty).dy
        game.step(Input(move, dy, True, not (move or dy)))
    assert game.outcome == "won"
    return game


def two_short(flight: Game) -> Watch:
    watch = Watch(1, flight)
    for _ in range(2 * HZ):
        watch.step()
    assert watch.issue()
    watch.selected = EMERGENCY
    for _ in range(5 * HZ):
        watch.step()
    assert watch.issue()
    for at, _ in BLACKOUT_PULSES[:2]:
        for _ in range(at - watch.tick):
            watch.step()
        assert watch.flash()
    return watch


@pytest.mark.parametrize(("offset", "difficulty"), [(-66, 1), (160, 0), (50, 2)])
def test_recorded_long_signal_covers_real_maneuver(offset: int, difficulty: int) -> None:
    flight = shifted(offset, difficulty)
    watch = two_short(flight)
    assert watch.crossing == CROSS_START + 66 + offset == crossing_tick(flight)
    for _ in range(watch.last_press - watch.tick):
        watch.step()
    assert watch.flash()
    for _ in range(flight.cross_end - 1 - watch.tick):
        watch.step(True)
    assert watch.lamp and watch.holding and watch.pulses == 2
    watch.step(True)
    assert watch.pulses == 3 and not watch.lamp
    assert flight.opened
    for _ in range(flight.opened - 1 - watch.tick):
        watch.step()
    assert watch.jammed
    watch.step()
    assert not watch.jammed and watch.status == "running"


def test_early_crossing_and_cut_short_hold_cost_only_the_watch() -> None:
    early = shifted(-66, 1)
    watch = two_short(early)
    for _ in range(CROSS_START - watch.tick):
        watch.step()
    assert watch.failure == "Kit crossed in the dark" and not watch.flash()
    assert early.outcome == "won"
    slow = shifted(160, 0)
    watch = two_short(slow)
    for _ in range(CROSS_START - watch.tick):
        watch.step()
    assert watch.flash()
    for _ in range(sum(BLACKOUT_PULSES[-1]) - watch.tick):
        watch.step(True)
    watch.step(False)
    assert watch.failure == "Long flash cut short" and slow.outcome == "won"


def test_late_link_does_not_extend_slow_time_or_open_the_radio_early() -> None:
    flight = delayed_clear()
    watch = Watch(1, flight)
    watch.tick = CONTACT
    assert watch.jammed and not watch.signal
    assert flight.opened and watch.contact == flight.opened > 17 * HZ
    assert watch.orders[2].name == "Check the intercom"


@pytest.mark.parametrize("kind", ["link", "clean", "damage"])
def test_optional_signal_is_a_single_action_with_no_scoring_effect(kind: str) -> None:
    if kind == "link":
        flight = campaign_clear(0)
        assert flight.opened
        watch = Watch(0, flight)
        start = flight.opened
        end = start + 3 * HZ
    else:
        escort = clear_convoy(1) if kind == "clean" else solo_convoy()
        watch = Watch(2, escort)
        if kind == "clean":
            start = 37 * HZ + LIFETIME[1]
            end = start + 3 * HZ
        else:
            end, lane = escort.missed[0]
            assert lane == 2 and watch.response and "Right" in watch.response.prompt
            start = end - LIFETIME[1]
    assert watch.response
    for tick in (start - 1, end):
        watch.tick = tick
        assert not watch.can_respond and not watch.flash()
    watch.tick = start
    assert watch.can_respond
    watch.tick = end - 1
    assert watch.flash() and watch.answered and watch.lamp
    assert not watch.flash()
    assert watch.completed == watch.missed == watch.pulses == 0
    assert watch.power == [80 * HZ] * 3
