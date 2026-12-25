import gzip
import json
from pathlib import Path

import pytest

from echo.replay import Playback, Replay
from echo.sim import HZ, Game, Input
from tests.test_sim import winning_game


@pytest.fixture(scope="module")
def replay() -> Replay:
    return Replay.from_game(winning_game())


def test_round_trip_and_random_access(tmp_path: Path, replay: Replay) -> None:
    path = tmp_path / "nested" / "best.gz"
    replay.save(path)
    saved = Replay.load(path)
    assert saved == replay
    assert saved.rank == (len(saved.inputs), 1)
    playback = Playback(saved)
    clear = playback.seek(saved.duration + 100)
    assert clear.outcome == "won"
    for tick in (2000, 100, 0, 1500, 2010, 1800, 2020):
        game = playback.seek(tick)
        assert game.track.poses == clear.track.poses[:tick]
        assert game.inputs == list(saved.inputs[:tick])
    assert playback.seek(-1).tick == 0
    end = playback.seek(saved.duration)
    assert end.stats == clear.stats
    assert end.track == clear.track


def test_bad_save_cannot_break_startup(tmp_path: Path, replay: Replay) -> None:
    path = tmp_path / "best.gz"
    assert Replay.load(path) is None
    path.write_bytes(b"garbage")
    assert Replay.load(path) is None
    replay.save(path)
    raw = path.read_bytes()
    path.write_bytes(raw[:-5])
    assert Replay.load(path) is None
    data = json.loads(gzip.decompress(raw))
    data["echoes"][0]["poses"][0][0] = float("nan")
    path.write_bytes(gzip.compress(json.dumps(data).encode()))
    assert Replay.load(path) is None
    data["mission"] = "other"
    path.write_bytes(gzip.compress(json.dumps(data).encode()))
    assert Replay.load(path) is None


@pytest.mark.parametrize("fps", [30, 60, 120])
def test_every_tick_matches_headless_recording(
    replay: Replay, fps: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    playback = Playback(replay)
    reference = Game(replay.echoes, replay.seed)
    step = Game.step

    def compare(game: Game, controls: Input) -> None:
        step(reference, replay.inputs[reference.tick])
        step(game, controls)
        assert vars(game) == vars(reference)

    monkeypatch.setattr(Game, "step", compare)
    ticks_per_frame = HZ // fps
    for start in range(0, replay.duration, ticks_per_frame):
        playback.seek(start + ticks_per_frame)
    assert reference.outcome == "won"
