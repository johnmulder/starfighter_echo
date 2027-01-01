"""Work both sides of every bridge decision using timed, single-key commands."""

import pytest

from echo.sim import BLACKOUT_PULSES, HZ, LIMIT
from echo.watch import COMMS, DECISION, EMERGENCY, LAST_LIGHT, NAV, TOLERANCE, WATCHES, Watch

# Ship seconds. Top up the idle circuit between the decision and the next order.
# A pair gives the destinations for the two different assignments.
SWITCHES: tuple[dict[float, int | tuple[int, int]], ...] = (
    {
        7: COMMS,
        14: EMERGENCY,
        22: NAV,
        29: (COMMS, EMERGENCY),
        34: (EMERGENCY, COMMS),
        37: NAV,
        43: EMERGENCY,
        49: COMMS,
    },
    {
        4: EMERGENCY,
        9: COMMS,
        21: NAV,
        29: (COMMS, EMERGENCY),
        35: EMERGENCY,
        41: NAV,
        47: COMMS,
        52: EMERGENCY,
        54: NAV,
    },
    {
        0.5: COMMS,
        4: NAV,
        9: EMERGENCY,
        16: COMMS,
        22: NAV,
        29: (EMERGENCY, COMMS),
        33.5: (COMMS, EMERGENCY),
        36: NAV,
        41: COMMS,
        46: EMERGENCY,
        51: NAV,
        55: EMERGENCY,
    },
    {
        7: COMMS,
        14: EMERGENCY,
        22: NAV,
        29: (COMMS, EMERGENCY),
        34: (EMERGENCY, COMMS),
        37: NAV,
        43: EMERGENCY,
        49: COMMS,
    },
    {
        7: COMMS,
        14: EMERGENCY,
        22: NAV,
        29: (COMMS, EMERGENCY),
        34: (EMERGENCY, COMMS),
        37: NAV,
        43: EMERGENCY,
        49: COMMS,
    },
)
CONFIRM = (
    (3, 11, 19, 32, 40, 46, 53),
    (2, 7, 19, 25, 32, 39, 44, 50, 56),
    (2.5, 7, 14, 19, 25, 32, 37, 44, 49, 53, 57),
    (2, 11, 19, 32, 40, 46, 53),
    (1, 9, 17, 32, 40, 46, 53),
)


def command(game: Watch, choice: int) -> str | None:
    """One command at the current ship tick. The caller handles the decision menu."""
    seconds = game.tick / HZ
    if game.index == LAST_LIGHT and game.scan and game.scan.first_shot:
        if seconds == game.scan.start / HZ - 1:
            return "focus"
        if game.tick == game.scan.start - HZ // 2:
            return "release"
    if game.index == 3:
        if seconds == 8.5:
            return "focus"
        if seconds == 8.6:
            return "release"
    if game.index == 1:
        if seconds in (12.5, 13.2, 14):
            return "focus"
        if seconds in (12.6, 13.4, 16):
            return "release"
    if seconds in CONFIRM[game.index]:
        return "fire"
    dest = SWITCHES[game.index].get(seconds)
    if isinstance(dest, tuple):
        dest = dest[choice]
    if dest is None or dest == game.selected:
        return None
    return "right" if dest == (game.selected + 1) % 3 else "left"


def play(index: int, choice: int = 0, *, until: int = LIMIT, skip: tuple[float, ...] = ()) -> Watch:
    game = Watch(index)
    held = False
    for _ in range(until):
        if game.status == "decision":
            game.decide(choice)
        if game.status != "running":
            break
        action = command(game, choice)
        if action in ("left", "right"):
            game.selected = (game.selected + (1 if action == "right" else -1)) % 3
        elif action == "fire" and game.tick / HZ not in skip:
            assert game.issue()
        elif action == "focus" and game.tick / HZ not in skip:
            assert game.flash()
            if index == LAST_LIGHT:
                assert game.guarded
            else:
                assert game.answered if index == 3 else game.lamp
            held = True
        elif action == "release":
            held = False
        game.step(held)
    return game


@pytest.mark.parametrize("index", range(len(WATCHES)))
@pytest.mark.parametrize("choice", (0, 1))
def test_full_reserves_on_each_route(index: int, choice: int) -> None:
    g = play(index, choice)
    assert g.tick == LIMIT and g.status == "won" and g.stars == 3
    assert g.assignment == g.spec.paths[choice] and g.completed == len(g.spec.orders) + 1
    assert g.next_order is None and g.docked == (index == 2)
    assert g.pulses == (3 if index == 1 else 0) and not g.lamp
    assert all(35 <= g.level(i) <= 100 for i in range(3))
    g.step()
    assert g.tick == LIMIT and not g.issue() and not g.flash()


def test_decision_stops_the_clock_and_wires_only_one_spare_cell() -> None:
    g = play(0, until=DECISION)
    assert g.status == "decision" and not g.assignment and not g.issue()
    power = g.power.copy()
    g.step()
    assert g.tick == DECISION and g.power == power
    g.decide(0)
    g.decide(1)
    g.step()
    assert (
        g.choice == 0 and g.power[COMMS] == power[COMMS] and g.power[EMERGENCY] < power[EMERGENCY]
    )
    assert g.next_order == g.spec.paths[0].order
    missed = play(0, skip=(32,))
    assert missed.status == "lost" and missed.tick == g.spec.paths[0].order.end * HZ


def test_order_requires_right_circuit_enough_power_and_an_open_window() -> None:
    g = Watch(0)
    assert not g.issue()
    g.tick = HZ
    g.selected = COMMS
    power = g.power.copy()
    assert not g.issue() and g.power == power and "Navigation" in g.feedback
    g.selected = NAV
    g.power[NAV] = 20 * HZ
    assert not g.issue() and g.power[NAV] == 20 * HZ and "charging" in g.feedback
    for _ in range(HZ):
        g.step()
    assert g.issue() and g.level(NAV) == 16 and not g.issue()
    g.power[NAV] = 3
    g.selected = COMMS
    g.step()
    assert g.status == "lost" and "Navigation" in g.failure and g.hint and not g.stars


def test_routine_orders_cost_margin_and_final_reserves_affect_stars() -> None:
    assert play(0, skip=(3, 11)).stars == 1
    g = play(0, skip=(3, 11, 19))
    assert g.status == "lost" and g.missed == 3 and g.failure and g.hint
    g = play(0, until=LIMIT - 1)
    g.power[NAV] = 35 * HZ
    g.step()
    assert g.status == "won" and g.missed == 0 and g.stars == 2


def test_missing_a_critical_order_overrides_the_end_of_the_watch() -> None:
    g = play(0, skip=(53,))
    assert g.tick == LIMIT and g.status == "lost" and "Call Kit home" in g.failure
    assert not g.stars and g.hint


def test_lamp_does_not_auto_repeat_and_interrupted_hold_loses_contact() -> None:
    at, duration = BLACKOUT_PULSES[0]
    g = play(1, until=at - TOLERANCE - 1)
    assert g.signal and not g.flash()
    g.step()
    assert g.flash() and not g.flash()
    for _ in range(duration):
        g.step(True)
    assert not g.lamp
    while g.status == "running":
        g.step(True)
    assert g.pulses == 1 and g.tick == BLACKOUT_PULSES[1][0] + TOLERANCE + 1
    assert g.status == "lost" and "light" in g.failure and g.hint
    g = play(1, until=BLACKOUT_PULSES[2][0] + HZ)
    assert g.holding and g.lamp and not g.flash()
    g.step(False)
    assert g.status == "lost" and "short" in g.failure and g.hint


def test_winch_widens_window_but_never_docks_outside_the_bracket() -> None:
    narrow = play(2, 1, until=round(56.6 * HZ))
    wide = play(2, 0, until=narrow.tick)
    assert narrow.width < abs(narrow.marker) == abs(wide.marker) < wide.width
    assert not narrow.issue() and "center" in narrow.feedback and not narrow.docked
    assert wide.issue() and wide.docked
    late = play(2, skip=(57,))
    assert late.tick == LIMIT and late.status == "lost" and not late.docked
    assert "center" in late.hint
    assert play(2, skip=(37,)).status == "lost"
