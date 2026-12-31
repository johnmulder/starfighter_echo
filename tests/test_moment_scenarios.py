"""Reproduce the error and correct it from the same checkpoint using flight controls."""

from collections.abc import Callable

import pytest

from echo.convoy import LANES, Convoy
from echo.moments import diagnose
from echo.replay import Playback, Replay
from echo.sim import BEAM_START, CORE, CROSS_START, HZ, RELAYS, Game, Input, paired_window
from echo.training import prepared
from tests.test_missions import campaign_inputs

LEFT, RIGHT = (x for x, _ in RELAYS)
CENTER = CORE[0]


def _aim(g: Game, x: int) -> Input:
    gap = x - g.pilot.x
    move = 0 if abs(gap) < 2 else (1 if gap > 0 else -1)
    return Input(dx=move, fire=True, focus=not move)


def _stay(g: Game, x: int) -> None:
    while g.outcome == "flying":
        g.step(_aim(g, x))


def _correct(g: Game, target: Callable[[Game], int]) -> Game:
    moment = diagnose(g)
    assert moment and 0 <= moment.start < moment.at <= g.tick
    pb = Playback(Replay.capture(g))
    pb.seek(moment.start)
    for changed in (False, True):
        branch = pb.fork()
        assert branch.tick == moment.start
        assert moment.evaluate(branch) is None
        while branch.outcome == "flying" and branch.tick < moment.end:
            controls = _aim(branch, target(branch)) if changed else g.inputs[branch.tick]
            branch.step(controls)
            if (passed := moment.evaluate(branch)) is not None:
                break
        else:
            pytest.fail("The exercise never resolved")
        assert passed == changed
    return branch


def test_first_recording_can_succeed_with_empty_slots() -> None:
    g = Game()
    _stay(g, CENTER)
    assert g.outcome == "timeout" and not g.track.relay_windows
    corrected = _correct(g, lambda _: LEFT)
    assert corrected.track.relay_windows and not corrected.opened


def test_blackout_return_from_the_wrong_side_before_the_long_light() -> None:
    g = Game(prepared(1, 1), mission=1)
    _stay(g, RIGHT)
    assert g.stats[0].right and not g.crossed
    corrected = _correct(g, lambda b: CENTER if b.tick < CROSS_START else RIGHT)
    assert corrected.crossed and corrected.tick < g.cross_end


def test_split_gate_repeated_left_wing_takes_priority_over_a_later_beam() -> None:
    g = Game(prepared(0, 1))
    _stay(g, LEFT)
    assert g.outcome == "beam" and not g.opened and g.stats[0].left
    corrected = _correct(g, lambda _: RIGHT)
    assert corrected.opened and corrected.tick < BEAM_START


def test_a_gap_in_echo_fire_does_not_close_the_last_opportunity() -> None:
    first = Game()
    while first.outcome == "flying":
        first.step(_aim(first, LEFT)._replace(fire=not 17 * HZ <= first.tick < 18 * HZ))
    windows = first.track.relay_windows
    assert len(windows) >= 2
    for rewind_at in (17, 23):
        g = Game((first.track,))
        while g.outcome == "flying":
            g.step(_aim(g, CENTER)._replace(rewind=g.tick >= rewind_at * HZ))
        assert g.outcome == "rewind"
        if rewind_at == 17:
            assert windows[0][1] < g.tick < windows[1][0]
            assert diagnose(g) is None
        else:
            assert g.tick > windows[-1][1]
            moment = diagnose(g)
            assert moment and moment.task == "link"


def test_graveyard_requires_two_recordings_then_live_center_fire() -> None:
    wings = prepared(2, 1)
    second = Game(wings[:1], mission=2)
    _stay(second, LEFT)
    recorded = _correct(second, lambda _: RIGHT)
    assert not recorded.opened and paired_window((*recorded.echoes, recorded.track))

    final = Game(wings, mission=2)
    _stay(final, LEFT)
    assert final.turret_hp and not final.opened
    linked = _correct(final, lambda _: CENTER)
    assert not linked.turret_hp and linked.opened


def test_after_link_dodge_the_beam_that_killed_the_original_pilot() -> None:
    g = Game(prepared(0, 1))
    _stay(g, RIGHT)
    assert g.opened and g.outcome == "beam"
    corrected = _correct(g, lambda b: RIGHT if b.tick <= BEAM_START else CENTER)
    assert corrected.opened == g.opened and corrected.tick == g.tick + HZ


def test_timeout_requires_more_damage_than_the_original_attack() -> None:
    g = Game(prepared(0, 1))
    # Clear the turret, shelter at the left edge, then attack the core too late.
    while g.tick < 21 * HZ and g.outcome == "flying":
        g.step(campaign_inputs(0, 1, g.tick))
    while g.outcome == "flying":
        g.step(_aim(g, 32 if g.tick < 54 * HZ else CENTER))
    assert g.outcome == "timeout" and g.opened and g.core_hp > 0
    corrected = _correct(g, lambda b: 32 if b.tick < 53 * HZ else CENTER)
    assert corrected.core_hp < g.core_hp


def test_fracture_leave_the_position_the_hunter_marks() -> None:
    g = Game(prepared(3, 1), mission=3)
    while g.outcome == "flying":
        g.step(campaign_inputs(3, 0, g.tick))
    assert g.outcome == "strike"
    corrected = _correct(g, lambda _: CENTER)
    assert corrected.tick > g.tick


def test_last_light_dodge_a_copy_without_replacing_the_recording() -> None:
    g = Game(prepared(4, 1), mission=4)
    _stay(g, RIGHT)
    assert g.mirror_hit
    corrected = _correct(g, lambda _: LEFT)
    assert corrected.tick > g.tick and corrected.echoes == g.echoes


def test_convoy_intercept_the_first_missed_raid_before_the_fatal_wave() -> None:
    g = Convoy()
    _stay(g, CENTER)
    assert g.outcome == "convoy"
    due, lane = g.missed[0]
    corrected = _correct(g, lambda _: LANES[lane])
    assert isinstance(corrected, Convoy)
    assert corrected.tick <= due and corrected.tick < g.tick
    assert corrected.stats[0].kills and not corrected.missed
