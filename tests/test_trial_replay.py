"""Check Echo Trials recordings, timeline seeks and unscored takeovers."""

import gzip
import json
from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.replay import Playback, Replay
from echo.sim import CADENCE, HZ, OPEN, Input
from echo.telemetry import Timeline
from echo.trials import TRIALS, Trial
from tests.test_academy import choose
from tests.test_app import tap
from tests.test_trials import solve


@pytest.mark.parametrize("index", range(len(TRIALS)))
def test_trial_solution_round_trip_and_takeover(index: int, tmp_path: Path) -> None:
    g = solve(index, fps=HZ)
    replay = Replay.from_game(g)
    path = tmp_path / "trial.gz"
    replay.save(path)
    loaded = Replay.load_clear(path)
    assert loaded
    saved, final = loaded
    assert saved == replay and isinstance(final, Trial)
    assert final.rank == g.rank and final.medal == g.medal
    assert vars(final) == vars(g)
    pb = Playback(saved)
    timeline = Timeline(pb)
    assert timeline.marks[-1].label == "Trial clear"
    assert timeline.marks[-1].tick == g.tick
    assert sum(mark.label == "Wave linked" for mark in timeline.marks) == len(g.spec.waves)
    assert any(mark.label.endswith(" lit") for mark in timeline.marks)
    holds = [mark for mark in timeline.marks if mark.label == "Sync"]
    assert holds[-1].end_tick == g.tick
    assert all(
        any(mark.end_tick == link.tick for mark in holds)
        for link in timeline.marks
        if link.label == "Wave linked"
    )
    for field in g.spec.fields:
        assert any(
            mark.label == "Field active" and (mark.tick, mark.end_tick) == (field.start, field.end)
            for mark in timeline.marks
        )
    if g.spec.fuse:
        assert any(mark.label == "Fuse powered" for mark in timeline.marks)
    for tick in (g.tick, HZ, 0, g.tick // 2, g.tick):
        assert pb.seek(tick).track.poses == g.track.poses[:tick]
    assert vars(pb.game) == vars(g)
    branch = pb.fork()
    assert isinstance(branch, Trial) and branch.tick == g.tick - 1
    branch.step(g.inputs[-1])
    assert vars(branch) == vars(g)
    assert pb.game is not branch and vars(pb.game) == vars(g)


def test_trial_import_checks_flight_limits_and_outcome(tmp_path: Path) -> None:
    g = solve(0)
    path = tmp_path / "trial.gz"
    assert g.tick < OPEN
    Replay.from_game(g).save(path)
    data = json.loads(gzip.decompress(path.read_bytes()))
    assert data["mission"] == "trial-01-3"
    echo = data["echoes"][0]
    when, shots = next(iter(echo["volleys"].items()))
    rapid = echo["volleys"] | {str(int(when) + 1): shots}
    for changes in (
        {"mission": "trial-01-2"},
        {"difficulty": 2},
        {"seed": 0},
        {"inputs": data["inputs"][:-1]},
        {"inputs": [*g.inputs, Input()]},
        {"echoes": [echo] * (g.spec.slots + 1)},
        {"echoes": [echo | {"cause": "beam"}]},
        {"echoes": [echo | {"hits": [[1, "left"]]}]},
        {"echoes": [echo | {"volleys": rapid}]},
        {"echoes": [echo | {"poses": [echo["poses"][0]] * (g.spec.limit + 1)}]},
    ):
        path.write_bytes(gzip.compress(json.dumps(data | changes).encode()))
        assert Replay.load(path) is None


def test_extra_volley_after_clear_still_exceeds_ammo_limit(tmp_path: Path) -> None:
    g = solve(6)
    path = tmp_path / "ammo.gz"
    Replay.from_game(g).save(path)
    data = json.loads(gzip.decompress(path.read_bytes()))
    volleys = data["echoes"][0]["volleys"]
    shots = next(iter(volleys.values()))
    for i in range(g.spec.ammo + 1 - len(volleys)):
        volleys[str(g.tick + (i + 1) * CADENCE)] = shots
    path.write_bytes(gzip.compress(json.dumps(data).encode()))
    assert Replay.load(path) is None


@pytest.mark.usefixtures("desktop")
def test_trial_practice_stays_out_of_records(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    a.trials.open()
    best = solve(0)
    a.trials.bests[0] = best
    original = a.game
    tap(a, pg.K_r)
    t = a.tactics
    assert t
    a.draw()
    tap(a, pg.K_x)
    assert a.page == "timeline"
    assert "Squadron paths" not in a.options() and "Compare clears" not in a.options()
    tap(a, pg.K_RIGHT)
    assert t.tick == t.timeline.marks[0].tick
    t.scrub(t.duration)
    choose(a, "Take control")
    assert isinstance(t.branch, Trial)
    a.draw()
    a.advance(1 / HZ)
    assert t.branch.outcome == "won" and a.page == "take_result"
    assert "Compare clears" not in a.options()
    choose(a, "Return to replay")
    assert t.tick == t.duration and a.page == "timeline"
    t.scrub(0)
    tap(a, pg.K_r)
    a.advance(best.spec.limit / HZ)
    assert isinstance(t.branch, Trial) and t.branch.outcome == "timeout"
    a.draw()
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    assert a.page == "trials" and a.game is original and not a.practice_wins
    assert a.trials.bests[0] is best
    assert not any(tmp_path.iterdir())


@pytest.mark.usefixtures("desktop")
def test_failed_trial_instant_replay(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    a.trials.fly(0)
    a.advance(TRIALS[0].limit / HZ)
    assert a.page == "trial_result"
    tap(a, pg.K_r)
    t = a.tactics
    assert t and t.instant and t.tick == t.duration - 3 * HZ
    t.scrub(t.duration)
    a.draw()
    tap(a, pg.K_x)
    a.draw()
    assert t.timeline.marks[-1].label == "Window missed"
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    assert a.page == "trial_result" and a.game.outcome == "timeout"
