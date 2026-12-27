"""Echo Trials solutions use only timed key presses and the resulting recordings."""

import pytest

from echo.sim import HZ, REWIND, Input, Track
from echo.trials import TRIALS, Trial

type Press = tuple[float, float, Input]  # seconds held from launch, [start, stop)
type Flight = tuple[Press, ...]


def burst(at: float, duration: float = 0.7) -> Press:
    return at, at + duration, Input(fire=True, focus=True)


LEFT: Press = (0, 1, Input(dx=-1))
RIGHT: Press = (0, 1, Input(dx=1))
ROUTES: tuple[tuple[Flight, ...], ...] = (
    ((LEFT, burst(2)), (RIGHT, burst(2))),
    ((burst(1), (2, 3, Input(dx=-1)), burst(5)), (RIGHT, burst(5))),
    ((LEFT, burst(3)), (RIGHT, burst(3)), (burst(3),)),
    ((LEFT, burst(3.5)), (burst(3.5),)),
    ((LEFT, burst(3)), (RIGHT, burst(3), (5, 6, Input(dx=-1)), burst(6))),
    ((LEFT, burst(3.5), (5, 7, Input(dx=1)), burst(7)), (burst(3.5), burst(7))),
    ((LEFT, burst(3, 0.2)), (RIGHT, burst(3, 0.2))),
    ((LEFT, burst(2, 0.3), (3, 5, Input(dx=1)), burst(6, 0.3)), (burst(2, 0.3), burst(6, 0.3))),
    (
        (LEFT, burst(2, 0.5), burst(5, 0.5), (6, 7, Input(dx=1)), burst(8, 0.5)),
        (burst(2, 0.5), (3, 4, Input(dx=1)), burst(5, 0.5), burst(8, 0.5)),
    ),
    (((0, 1, Input(dy=-1)),), (burst(2),)),
    ((LEFT, (2, 3, Input(dy=-1, fire=True))), (RIGHT, burst(2))),
    (
        (RIGHT, (1, 2, Input(dy=-1))),
        (LEFT, burst(3.5), burst(7.5)),
        (burst(3.5), burst(7.5)),
        (RIGHT, burst(7.5)),
    ),
)


def fly(game: Trial, route: Flight, fps: int = 60) -> Trial:
    while game.outcome == "flying":
        time = game.tick / HZ
        controls = next((c for start, stop, c in route if start <= time < stop), Input())
        for _ in range(HZ // fps):
            game.step(controls)
            if game.outcome != "flying":
                break
    return game


def solve(index: int, fps: int = 60, *, routes: tuple[Flight, ...] | None = None) -> Trial:
    echoes: tuple[Track, ...] = ()
    for route in routes or ROUTES[index]:
        game = fly(Trial(index, echoes), route, fps)
        if game.outcome == "won":
            return game
        echoes += (game.track,)
    raise AssertionError(f"{game.spec.name} ended at {game.tick}: {game.reason}")


@pytest.mark.parametrize("fps", [30, 60, 120])
@pytest.mark.parametrize("index", range(len(TRIALS)))
def test_gold_from_keyboard(index: int, fps: int) -> None:
    clear = solve(index, fps)
    assert clear.medal == 3 and clear.earned == (True, True)
    assert clear.tick <= clear.spec.limit and not clear.missed
    assert clear.phase == len(clear.spec.waves) - 1 and clear.sync == clear.wave.hold
    assert clear.track.cause == clear.outcome and clear.track.duration == len(clear.inputs)
    assert clear.volleys == sum(
        t <= clear.tick for track in (*clear.echoes, clear.track) for t in track.volleys
    )
    assert all(
        not track.hits and (not clear.spec.ammo or len(track.volleys) <= clear.spec.ammo)
        for track in (*clear.echoes, clear.track)
    )


@pytest.mark.parametrize("index", [0, 1, 2, 3, 4, 5, 6, 7, 8])
def test_recording_order_is_up_to_the_pilot(index: int) -> None:
    assert solve(index, routes=ROUTES[index][::-1]).medal == 3


def test_cross_both_gates_or_hand_off_in_the_middle() -> None:
    # Exchange the center pilot at 5 s. Neither ship needs to cross both gates.
    clear = solve(
        5,
        routes=(
            (LEFT, burst(3.5), (5, 6, Input(dx=1)), burst(7)),
            (burst(3.5), (5, 6, Input(dx=1)), burst(7)),
        ),
    )
    assert clear.medal == 3
    assert clear.pilot.x != solve(5).pilot.x


def test_missing_a_wave_allows_recording_the_rest_but_never_a_clear() -> None:
    g = fly(Trial(4), ROUTES[4][1])
    assert g.outcome == "timeout" and g.reason.startswith("Wave 1 missed")
    assert g.missed == 1 and g.phase == 1 and g.sync == g.wave.hold
    assert g.medal == 0 and not any(g.earned)
    assert fly(Trial(4, (g.track,)), ROUTES[4][0]).medal == 3


def test_links_need_continuous_overlap() -> None:
    # Two well-aimed bursts total over half a second but have a gap in between.
    echo = fly(Trial(0), (LEFT, burst(2, 0.3), burst(2.6, 0.3)))
    g = fly(Trial(0, (echo.track,)), (RIGHT, burst(2, 1)))
    assert g.outcome == "timeout" and 0 < g.peak_sync < g.wave.hold
    assert "without a gap" in g.reason


def test_barrier_intercepts_shots_even_while_targets_are_open() -> None:
    early = fly(Trial(3), (LEFT, burst(2)))
    blocked = fly(Trial(3, (early.track,)), (burst(2),))
    assert blocked.outcome == "timeout" and blocked.peak_sync == 0
    assert solve(3).outcome == "won"


def test_field_closes_on_schedule_and_ends_the_live_recording() -> None:
    g = fly(Trial(4), ())
    assert g.outcome == "hit" and g.fatal_source == "field"
    assert g.track.duration == g.spec.fields[0].start
    assert {e.kind for e in g.events} == {"warning", "death"}
    g.step(Input(dx=-1))
    assert g.track.duration == g.tick and not g.events


def test_ammo_empty_keeps_recording_controls_without_firing() -> None:
    g = fly(Trial(6), ((0, 8, Input(fire=True)),))
    assert all(i.fire for i in g.inputs)
    assert g.ammo == 0 and len(g.track.volleys) == g.spec.ammo == 4
    assert g.outcome == "timeout" and "Ammo spent" in g.reason
    retry = fly(Trial(6, (g.track,)), ROUTES[6][0])
    assert retry.ammo == 1 and retry.volleys == 7 and retry.outcome == "timeout"


def test_only_a_recorded_sacrifice_arms_the_fuse() -> None:
    failed = fly(Trial(9), (burst(2),))
    assert not failed.powered and "No power" in failed.reason
    loss = fly(Trial(9), ROUTES[9][0])
    assert loss.fatal_source == "fuse" and loss.track.cause == "hit" and not loss.powered
    replay = Trial(9, (loss.track,))
    for _ in range(loss.tick - 1):
        replay.step(Input())
    assert not replay.powered
    replay.step(Input())
    assert replay.powered and {e.kind for e in replay.events} == {"fade", "cross"}
    # Even a powered fuse is still a hazard for the pilot.
    assert fly(replay, ROUTES[9][0]).outcome == "hit"


def test_last_volley_links_only_after_its_pilot_dies() -> None:
    g = solve(10)
    echo = g.echoes[0]
    assert echo.cause == "hit" and max(echo.volleys) <= echo.duration < g.tick - g.wave.hold
    # Flying into the fuse without firing leaves nobody on the left.
    loss = fly(Trial(10), (LEFT, (2, 3, Input(dy=-1))))
    retry = fly(Trial(10, (loss.track,)), ROUTES[10][1])
    assert retry.powered and retry.outcome == "timeout" and not retry.peak_sync


def test_rewind_needs_an_uninterrupted_hold_and_respects_slot_limit() -> None:
    g = Trial(0)
    for _ in range(REWIND - 1):
        g.step(Input(rewind=True))
    g.step(Input())
    assert g.outcome == "flying" and not g.rewind
    for _ in range(REWIND):
        g.step(Input(rewind=True))
    assert g.outcome == "rewind" and g.track.duration == 2 * REWIND
    with pytest.raises(ValueError, match="echoes"):
        Trial(0, (g.track, g.track))


def test_medal_then_volley_count_then_time() -> None:
    def duet(at: float, duration: float = 0.7) -> Trial:
        return solve(0, routes=((LEFT, burst(at, duration)), (RIGHT, burst(at, duration))))

    gold = duet(2)
    late = duet(5)
    noisy = duet(1, 2)
    bronze = solve(0, routes=((LEFT, burst(1, 5)), (RIGHT, burst(5))))
    assert late.earned == (False, True) and noisy.earned == (True, False)
    assert late.medal == noisy.medal == 2 and bronze.medal == 1
    assert duet(3, 0.6).rank < gold.rank < duet(3).rank < late.rank < noisy.rank < bronze.rank
