"""Fly the situations that prompt Mara's in-flight reactions."""

import pytest

from echo.convoy import LIFETIME, WAVES, Convoy
from echo.dialogue import SCRIPT
from echo.radio import Radio
from echo.sim import HZ, OPEN, REWIND, TURRET, Game, Input, Shot
from tests.test_convoy import clear_convoy, solo_convoy
from tests.test_missions import campaign_clear
from tests.test_radio import advance


def test_turret_call_respects_shock_interruption_and_repeats() -> None:
    radio = Radio()
    aim = Input(fire=True, focus=True)
    for attempt in range(4):
        game = Game()
        radio.launch(game, shock=attempt == 0)
        advance(radio, game, 3 * HZ, aim)
        assert not game.turret_hp
        # The first pass is still playing Kit's shock when the turret falls.
        # A rewind interrupts the second. Only the third call completes.
        expected = SCRIPT["mara_watch_turret"] if attempt in (1, 2) else None
        assert radio.message(game) == expected
        if attempt == 1:
            advance(radio, game, REWIND, Input(rewind=True))
            assert game.outcome == "rewind"
        else:
            advance(radio, game, 3 * HZ, aim)
            assert radio.message(game) is None


def test_turret_call_leaves_room_for_a_recording_to_end() -> None:
    radio = Radio()
    first = Game()
    advance(radio, first, 4 * HZ - REWIND, Input(dx=-1))
    advance(radio, first, REWIND, Input(rewind=True))
    game = Game([first.track])
    radio.launch(game)
    advance(radio, game, 3 * HZ, Input(fire=True, focus=True))
    assert not game.turret_hp and radio.message(game) is None
    advance(radio, game, HZ, Input())
    assert radio.message(game) == SCRIPT["kit_rewound"]


def test_turret_falling_as_relays_open_leaves_radio_clear() -> None:
    radio = Radio()
    game = Game()
    radio.launch(game)
    game.tick = OPEN - 1
    game.turret_hp = 1
    game.shots.append(Shot(*TURRET, 0, -960, 0))
    advance(radio, game, 1, Input())
    assert not game.turret_hp and radio.message(game) is None


def test_soda_bet_follows_full_reconnection_call() -> None:
    radio = Radio()
    clear = campaign_clear(1)
    game = Game(clear.echoes, mission=1)
    radio.launch(game)
    for controls in clear.inputs:
        game.step(controls)
        radio.step(game)
        line = radio.message(game)
        if game.jammed:
            assert not line or line[0] == "KIT"
        if game.opened:
            elapsed = game.tick - game.opened
            if elapsed < 3 * HZ:
                assert line == SCRIPT["mara_back"]
            elif elapsed < 6 * HZ:
                assert line == SCRIPT["mara_watch_soda"]
    assert game.outcome == "won" and game.opened and game.tick >= game.opened + 6 * HZ


def test_mara_recognizes_the_stripe_on_the_scouting_pass() -> None:
    radio = Radio()
    game = Game(mission=2)
    radio.launch(game)
    advance(radio, game, 5 * HZ, Input(dx=-1, fire=True))
    assert radio.message(game) == SCRIPT["mara_watch_stripe"]
    game.step(Input())
    radio.step(game, enabled=False)
    assert radio.message(game) is None
    advance(radio, game, REWIND, Input(rewind=True))
    assert game.outcome == "rewind"
    again = Game([game.track], mission=2)
    radio.launch(again)
    advance(radio, again, 5 * HZ, Input(fire=True, focus=True))
    assert radio.message(again) is None


@pytest.mark.parametrize("silent", [True, False])
def test_last_light_response_depends_on_the_first_scan(silent: bool) -> None:
    radio = Radio()
    game = Game(campaign_clear(4, silent=silent).echoes, mission=4)
    radio.launch(game)
    advance(radio, game, 5 * HZ, Input(fire=True, focus=True))
    assert radio.message(game) == SCRIPT["mara_watch_quiet" if silent else "kit_copies"]


@pytest.mark.parametrize("intact", [True, False])
def test_kestrel_calls_follow_the_hull_and_preserve_docking(intact: bool) -> None:
    clear = clear_convoy(1) if intact else solo_convoy()
    game = Convoy(clear.echoes)
    radio = Radio()
    radio.launch(game)
    for controls in clear.inputs:
        game.step(controls)
        radio.step(game)
        line = radio.message(game)
        if game.last_hit and game.last_hit[0] == game.tick:
            assert (line == SCRIPT["mara_watch_crew"]) == (len(game.missed) == 1)
        if game.tick == 41 * HZ:
            assert (line == SCRIPT["mara_watch_wave"]) == intact
        if game.tick == 56 * HZ:
            assert line == SCRIPT["mara_cv_dock"]
    assert game.outcome == "won" and bool(game.missed) != intact


def test_late_hit_does_not_delay_opening_the_bay() -> None:
    game = Convoy(difficulty=0)
    game.wave = len(WAVES) - 3
    game.tick = WAVES[game.wave][0] - 1
    radio = Radio()
    radio.launch(game)
    advance(radio, game, LIFETIME[game.difficulty] + 1, Input())
    assert game.last_hit == (game.tick, 2) and radio.message(game) is None
    advance(radio, game, 56 * HZ - game.tick, Input())
    assert game.outcome == "flying" and radio.message(game) == SCRIPT["mara_cv_dock"]
