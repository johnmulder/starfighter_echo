from dataclasses import replace

import pytest

from echo.dialogue import SCRIPT
from echo.radio import Radio
from echo.sim import BLACKOUT_PULSES, HZ, OPEN, REWIND, SYNC, Game, Input
from tests.test_sim import relay_flight, winning_game


def advance(radio: Radio, game: Game, ticks: int, controls: Input) -> None:
    for _ in range(ticks):
        game.step(controls)
        radio.step(game)
        if game.outcome != "flying":
            break


def test_first_death_once_per_sortie_even_after_rewinds() -> None:
    radio = Radio()
    early = Game()
    radio.launch(early)
    advance(radio, early, REWIND, Input(rewind=True))
    assert radio.loss == ("KIT", "No shots on that pass. My echo won’t fire.")
    for attempt in range(3):
        if attempt == 2:
            radio.reset()
        game = Game()
        radio.launch(game)
        advance(radio, game, 10 * HZ, Input())
        assert game.outcome == "hit"
        if attempt == 1:
            assert radio.loss[0] == "MARA"
        else:
            assert radio.loss == ("KIT", "I felt that. How am I still here?")


def test_formation_and_voluntary_fade_are_readable_once() -> None:
    radio = Radio()
    early = Game()
    radio.launch(early)
    advance(radio, early, REWIND, Input(rewind=True))
    game = Game([early.track] * 3)
    radio.launch(game)
    controls = Input(fire=True, focus=True)
    advance(radio, game, REWIND, controls)
    assert radio.message(game) == SCRIPT["kit_formation"]
    advance(radio, game, 3 * HZ - REWIND, controls)
    assert radio.message(game) == ("KIT", "That’s where I chose to rewind.")
    advance(radio, game, 3 * HZ, controls)
    assert radio.message(game) is None
    again = Game(game.echoes)
    radio.launch(again)
    advance(radio, again, REWIND, controls)
    assert radio.message(again) is None


def test_beam_memory_follows_the_recording_and_not_just_its_timing() -> None:
    radio = Radio()
    left = relay_flight()
    radio.step(left)
    assert left.outcome == "beam" and left.stats[0].left
    assert radio.loss == ("KIT", "I felt that. How am I still here?")
    winning = winning_game()
    for track in (left.track, replace(left.track)):
        if track is not left.track:
            radio.reset()
            radio.step(left)
        game = Game([track])
        radio.launch(game)
        for controls in winning.inputs[: left.tick]:
            advance(radio, game, 1, controls)
            if game.tick == game.opened:
                assert radio.message(game) == SCRIPT["kit_opening"]
        assert game.opened and game.turret_hp == 0
        if track is left.track:
            assert radio.message(game) == ("KIT", "I saved him from the beam. He faded anyway.")
        else:
            assert radio.message(game) == ("KIT", "That’s as far as that echo goes.")


def test_timeout_takes_priority_over_relay_hits_with_turret_gone() -> None:
    radio = Radio()
    game = Game()
    radio.launch(game)
    advance(radio, game, 4 * HZ, Input(fire=True, focus=True))
    advance(radio, game, 125, Input(fire=True, dx=-1))
    advance(radio, game, 60 * HZ, Input(fire=True, focus=True))
    assert game.outcome == "timeout" and game.turret_hp == 0 and game.stats[0].left
    assert radio.message(game) is None
    assert radio.loss == ("MARA", "Kit, the main gun’s firing—")


def left_recording(radio: Radio, end: int, mission: int = 0) -> Game:
    game = Game(mission=mission)
    radio.launch(game)
    advance(radio, game, 125, Input(dx=-1, fire=True))
    advance(radio, game, end - game.tick - REWIND, Input(fire=True, focus=True))
    advance(radio, game, REWIND, Input(fire=True, focus=True, rewind=True))
    assert game.outcome == "rewind" and game.stats[0].left
    return game


@pytest.mark.parametrize("mission", (0, 2))
def test_first_wing_advice_requires_a_sustained_recording(mission: int) -> None:
    radio = Radio()
    left_recording(radio, OPEN, mission)
    assert radio.loss == SCRIPT["kit_short"]
    left_recording(radio, OPEN + SYNC, mission)
    assert radio.loss == SCRIPT["kit_keep"]


def test_kit_hears_a_missed_handoff_on_the_first_mission() -> None:
    radio = Radio()
    left = left_recording(radio, OPEN + SYNC)
    # The first recording has already faded before the right lights.
    game = Game([left.track])
    radio.launch(game)
    advance(radio, game, 125, Input(dx=1, fire=True))
    advance(radio, game, 14 * HZ - game.tick, Input(fire=True, focus=True))
    advance(radio, game, 3 * HZ, Input(focus=True))
    advance(radio, game, 2 * HZ, Input(fire=True, focus=True))
    advance(radio, game, REWIND, Input(rewind=True))
    assert game.outcome == "rewind" and not game.opened and game.track.relay_windows
    assert radio.loss == SCRIPT["kit_gap"]


def test_blackout_count_waits_for_a_flight_with_the_first_flash_free() -> None:
    radio = Radio()
    pulse = BLACKOUT_PULSES[0][0]
    controls = Input(fire=True, focus=True)
    early = Game(mission=1)
    radio.launch(early)
    advance(radio, early, pulse - 1 - REWIND, controls)
    advance(radio, early, REWIND, Input(rewind=True))
    assert early.outcome == "rewind"
    for attempt in range(2):
        game = Game([early.track], mission=1)
        radio.launch(game)
        advance(radio, game, pulse, controls)
        assert radio.message(game) == SCRIPT["kit_count" if attempt else "kit_rewound"]
        advance(radio, game, 3 * HZ, controls)
        assert game.outcome == "flying" and radio.message(game) is None


@pytest.mark.parametrize("offset", (-1, 0))
def test_fracture_question_counts_if_it_finishes_on_the_rewind_tick(offset: int) -> None:
    radio = Radio()
    game = Game(mission=3)
    radio.launch(game)
    advance(radio, game, 8 * HZ - REWIND + offset, Input(fire=True, focus=True))
    assert radio.message(game) == SCRIPT["mara_age"]
    advance(radio, game, REWIND, Input(rewind=True))
    assert game.outcome == "rewind"
    assert radio.question_asked == (offset == 0)


@pytest.mark.parametrize("offset", [-1, 0, 1])
def test_opening_preempts_nearby_fade_and_survives_an_interrupted_call(offset: int) -> None:
    radio = Radio()
    unlock = OPEN + SYNC - 1
    left = left_recording(radio, unlock + offset)
    for attempt in range(2):
        game = Game([left.track])
        radio.launch(game)
        advance(radio, game, 125, Input(dx=1, fire=True))
        advance(radio, game, unlock - game.tick - 1, Input(fire=True, focus=True))
        assert radio.message(game) is None
        advance(radio, game, 1, Input(fire=True, focus=True))
        assert game.opened == game.tick
        assert radio.message(game) == SCRIPT["kit_opening"]
        if attempt == 0:
            advance(radio, game, REWIND, Input(rewind=True))
            assert game.outcome == "rewind"
        else:
            advance(radio, game, 3 * HZ, Input(fire=True, focus=True))
            assert radio.message(game) is None


def test_repeated_losses_give_kit_space_between_reactions() -> None:
    radio = Radio()
    for name in ("kit_alive", "mara_dark", "kit_again", None, "kit_think", None):
        game = Game()
        radio.launch(game)
        advance(radio, game, 10 * HZ, Input())
        assert game.outcome == "hit"
        assert radio.loss == (SCRIPT[name] if name else ("KIT", ""))
    for attempt in range(2):
        game = Game()
        radio.launch(game)
        advance(radio, game, REWIND, Input(rewind=True))
        assert bool(radio.loss[1]) == (attempt == 0)
