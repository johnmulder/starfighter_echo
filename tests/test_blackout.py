"""The two cameras, radio and pilot use the same winning flight."""

from unittest.mock import Mock, call

import pytest

from echo import blackout
from echo.dialogue import SCRIPT
from echo.sim import BLACKOUT_PULSES, CROSS_START, CROSS_X, HZ, OPEN, REWIND, Game, Input, Pose
from echo.sound import Audio
from echo.story import SIGNALS, Story
from echo.training import CROSSING
from tests.test_missions import campaign_clear


@pytest.mark.parametrize("difficulty", range(3))
def test_lamp_and_recorded_crossing_obey_each_flight_window(difficulty: int) -> None:
    game = campaign_clear(1, difficulty)
    film = blackout.Crossing.from_game(game)
    assert not film.example and film.paths == (tuple(game.track.poses), tuple(game.echoes[0].poses))
    assert film.paths[0][film.crossed - 2].x < CROSS_X <= film.paths[0][film.crossed - 1].x
    for (start, duration), (time, seconds) in zip(BLACKOUT_PULSES, SIGNALS["both"], strict=True):
        assert (time * HZ, seconds * HZ) == (start, duration)
        end = start + duration if start < CROSS_START else game.cross_end
        assert not film.lit(start - 1) and film.lit(start)
        assert film.lit(end - 1) and not film.lit(end)
    assert film.crossed < game.cross_end
    assert all(film.tick_at(t / HZ) == t for t in range(BLACKOUT_PULSES[0][0], film.opened + 1))


def delayed_clear(*, difficulty: int = 1, fire_at: int = 2120) -> Game:
    # Keep the recording on the left longer, move late and withhold fire after crossing.
    first = Game(mission=1, difficulty=difficulty)
    rewind_at = max(21 * HZ, fire_at + 3 * HZ) - REWIND
    while first.outcome == "flying":
        move = first.tick < CROSSING
        first.step(Input(dx=-int(move), focus=not move, fire=True, rewind=first.tick >= rewind_at))
    game = Game((first.track,), mission=1, difficulty=difficulty)
    start = CROSS_START + 100
    while game.outcome == "flying":
        tick = game.tick
        dx = int(start <= tick < start + CROSSING)
        if game.opened and tick < game.opened + CROSSING:
            dx = -1
        game.step(Input(dx=dx, focus=not dx, fire=tick < CROSS_START or tick >= fire_at))
    assert game.outcome == "won"
    return game


def test_late_contact_preserves_signal_and_last_two_seconds_of_silence() -> None:
    game = delayed_clear()
    audio = Mock(spec=Audio)
    story = Story()
    story.start("both", audio, game)
    film = story.crossing
    assert film and not film.example and game.opened and game.opened > OPEN + 2 * HZ
    assert film.crossed == blackout.demonstration().crossed + 100
    assert film.tick_at((OPEN - 1) / HZ) == OPEN - 1
    contact = story.times[5]
    assert film.tick_at(contact - 2) == game.opened - 2 * HZ
    assert film.tick_at(contact) == game.opened
    assert film.tick_at(story.duration) == game.tick
    story.update(story.times[4], audio)
    assert story.spoken == SCRIPT["kit_count"]
    story.update(contact - story.elapsed - 1 / HZ, audio)
    assert story.spoken is None
    assert film.tick_at(story.elapsed) == game.opened - 1
    story.paused = True
    assert not story.update(3, audio) and story.spoken is None
    story.paused = False
    story.update(1 / HZ, audio)
    assert story.spoken == SCRIPT["mara_back"]
    assert audio.cue.call_args_list[-4:] == [
        call("ui", 720, 0.65),
        call("ui", 720, 0.65),
        call("relay", 720, 0.65),
        call("unlock", 640, 0.32),
    ]
    story.step(-1, audio)
    assert story.spoken == SCRIPT["kit_count"]
    audio.cue.assert_called_with("ui", 720, 0.65)
    story.step(1, audio)
    assert story.elapsed == contact
    audio.cue.assert_called_with("unlock", 640, 0.32)
    story.update(blackout.AFTER_LINK + 0.1, audio)
    audio.cue.assert_called_with("cabin", 640, 0.35)
    audio.score.assert_not_called()
    story.start("blackout", audio)
    assert story.crossing is None
    audio.score.assert_called_once_with("blackout", 0)


def test_fallback_is_labeled_and_never_replaces_a_pilots_tracks() -> None:
    game = campaign_clear(1)
    game.seed += 1
    assert not blackout.usable(game)
    game.seed -= 1
    game.track.poses[:] = [Pose()] * game.tick
    assert not blackout.usable(game)
    story = Story()
    for missing in (game, None, Game(mission=1), campaign_clear(0)):
        story.start("both", Mock(spec=Audio), missing)
        assert not story.tracks
        assert story.crossing is blackout.demonstration() and story.crossing.example
