from math import hypot

import pytest

from echo.sim import (
    BEAM_START,
    BEAM_WINDUP,
    CADENCE,
    CORE_HP,
    HZ,
    LIMIT,
    OPEN,
    RELAYS,
    REWIND,
    SPEED,
    SYNC,
    TURRET_HP,
    Game,
    Input,
    Pose,
    Shot,
    Track,
    sustained_relay,
)


def relay_flight(focus: bool = True) -> Game:
    """Break left and hold the relay until the sweep."""
    game = Game()
    while game.outcome == "flying":
        left = game.tick < 125
        game.step(Input(dx=-int(left), fire=True, focus=focus and not left))
    return game


def winning_game(focus: bool = True) -> Game:
    """Clear using only the inputs also available on a keyboard."""
    left = relay_flight(focus)
    game = Game([left.track])
    while game.outcome == "flying":
        dx = 1 if game.tick < 125 else -1 if 2020 <= game.tick < 2145 else 0
        game.step(Input(dx=dx, fire=True, focus=focus and dx == 0))
    if not focus:
        assert game.outcome == "beam"
        game = Game([left.track, game.track])
        while game.outcome == "flying":
            game.step(Input(fire=True))
    assert game.outcome == "won"
    return game


def test_diagonal_moves_at_full_speed_and_stops_immediately() -> None:
    game = Game()
    game.step(Input(dx=1, dy=-1))
    p = game.pilot
    assert hypot(p.x - Pose().x, p.y - Pose().y) == pytest.approx(SPEED / HZ)
    game.step(Input())
    assert game.pilot[:2] == p[:2]
    game.step(Input(dx=1, focus=True))
    assert 0 < game.pilot.x - p.x < SPEED / HZ


def test_rewind_cancel_fade_and_tracers_still_land() -> None:
    game = Game()
    for _ in range(REWIND - 1):
        game.step(Input(rewind=True))
    game.step(Input())
    assert game.rewind == 0
    for i in range(REWIND):
        game.step(Input(rewind=True, fire=i == REWIND - 1, focus=True))
    assert game.outcome == "rewind"
    assert game.tick == game.track.duration == REWIND * 2
    replay = Game([game.track])
    for _ in range(game.tick):
        replay.step(Input(dx=-1))
    assert any(e.kind == "fade" and e.owner == 1 for e in replay.events)
    assert replay.turret_hp == TURRET_HP
    assert not replay.track.volleys
    for _ in range(HZ // 2):
        replay.step(Input())
    assert replay.turret_hp == TURRET_HP - 3
    assert replay.stats[1].turret == 3
    assert replay.track.hits == []


def test_simultaneous_hits_start_on_open_and_gaps_reset_sync() -> None:
    game = Game()
    game.tick = OPEN - 2

    def hit_both() -> None:
        game.shots = [Shot(x, y, 0, 0, 0) for x, y in RELAYS]
        game.step(Input())

    hit_both()
    assert game.sync == 0
    hit_both()
    assert game.sync == 1
    for _ in range(2 * CADENCE):
        game.step(Input())
    assert game.sync == 0
    for _ in range(SYNC - 1):
        hit_both()
    assert game.opened is None
    hit_both()
    assert game.opened == game.tick
    assert sum(e.kind == "unlock" for e in game.events) == 1


@pytest.mark.parametrize("offset,viable", [(0, False), (10, False), (11, True), (59, True)])
def test_relay_advice_matches_actual_sync_after_echo_fades(offset: int, viable: bool) -> None:
    flight = Game()
    while flight.outcome == "flying":
        left = flight.tick < 125
        flight.step(
            Input(
                dx=-int(left),
                fire=True,
                focus=not left,
                rewind=flight.tick >= OPEN + offset - REWIND,
            )
        )
    track = flight.track
    assert flight.outcome == "rewind" and track.duration == OPEN + offset
    assert flight.stats[0].left and track.hits[-1][0] <= track.duration
    assert sustained_relay(track) == ((OPEN, "left") if viable else None)

    replay = Game([track])
    for _ in range(OPEN + SYNC):
        right = replay.tick < 125
        replay.step(Input(dx=int(right), fire=True, focus=not right))
    assert (replay.opened is not None) == viable


def test_relay_advice_requires_unbroken_fire_on_one_wing_before_timeout() -> None:
    track = Track(hits=[(OPEN, "kill")])
    assert sustained_relay(track) is None
    track.hits.extend((OPEN + n * CADENCE, "left" if n % 2 else "right") for n in range(12))
    assert sustained_relay(track) is None
    onset = OPEN + 2 * HZ
    track.hits.extend((onset + n * CADENCE, "right") for n in range(9))
    assert sustained_relay(track) == (onset, "right")
    assert sustained_relay(track, onset + 1) == (onset + 1, "right")
    track.hits.extend((t, "left") for t in range(LIMIT - SYNC + 2, LIMIT, CADENCE))
    assert sustained_relay(track, onset + HZ) is None


def test_sweep_telegraph_can_be_dodged() -> None:
    game = Game()
    game.tick = BEAM_START - 1
    game.step(Input())
    assert game.beam and not game.beam.active
    for _ in range(BEAM_WINDUP):
        game.step(Input(dx=-1))
    assert game.beam and game.beam.active
    assert game.outcome == "flying"


def test_live_cockpit_is_target_even_with_three_echoes() -> None:
    left = relay_flight()
    game = Game([left.track] * 3)
    game.step(Input())
    assert [s.owner for s in game.shots] == [1] * 3 + [2] * 3 + [3] * 3
    while not any(f.lock for f in game.fighters):
        game.step(Input())
        assert game.outcome == "flying"
    assert next(f.lock for f in game.fighters if f.lock) == (game.pilot.x, game.pilot.y)
    while game.outcome == "flying":
        game.step(Input())
    assert game.outcome == "hit"
    assert game.tick < OPEN


def test_echo_expiry_independent_of_turret_and_no_duplication() -> None:
    left = relay_flight()
    assert left.outcome == "beam"
    assert left.tick == BEAM_START + BEAM_WINDUP
    assert left.stats[0].left > 0 and left.opened is None
    clear = winning_game()
    again = Game([left.track])
    for controls in clear.inputs[: left.tick]:
        again.step(controls)
        assert not again.beam or not again.beam.active
    assert again.beam is None
    assert again.turret_hp == 0
    assert any(event.kind == "fade" for event in again.events)
    assert again.stats[1].left < left.stats[0].left
    assert all(kind != "left" for _, kind in again.track.hits)
    assert clear.stats[0].core == CORE_HP
    assert clear.opened == OPEN + SYNC - 1


def test_possible_to_win_with_arrows_and_fire_alone() -> None:
    clear = winning_game(focus=False)
    assert clear.opened is not None
    assert clear.tick < LIMIT
    assert all(not c.focus for c in clear.inputs)


def test_core_kill_requires_survival_of_final_tick() -> None:
    game = Game()
    game.core_hp = 1
    game.opened = 1
    game.shots.append(Shot(640, 159, 0, 0, 0))
    game.bullets.append(Shot(game.pilot.x, game.pilot.y, 0, 0, -1))
    game.step(Input())
    assert game.core_hp == 0
    assert game.outcome == "hit"
    assert all(event.kind != "won" for event in game.events)


def test_full_minute_and_terminal_clock() -> None:
    game = Game()
    for _ in range(LIMIT + 1):
        game.step(Input(fire=True))
    assert game.tick == game.track.duration == len(game.inputs) == LIMIT
    assert game.outcome == "timeout"
    assert game.core_hp == CORE_HP
