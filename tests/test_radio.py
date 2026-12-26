from dataclasses import replace

from echo.radio import Radio
from echo.sim import HZ, REWIND, Game, Input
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
    assert radio.message(game) == ("KIT", "Four of me. Let’s make this one count.")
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
                assert radio.message(game) == ("KIT", "Mara, we’ve got an opening!")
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
