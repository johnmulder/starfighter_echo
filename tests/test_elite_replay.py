"""Keep Elite combat, practice and alternate clears on their own rules."""

import gzip
import json
from pathlib import Path

import pygame as pg
import pytest

from echo import compare
from echo.app import App
from echo.campaign import best_file
from echo.challenges import current_best
from echo.elite import Elite
from echo.replay import Playback, Replay
from echo.sim import HZ, MISSION_IDS, REWIND, Input
from echo.telemetry import THREAT, Timeline
from echo.training import prepared
from tests.test_academy import choose
from tests.test_app import key, tap
from tests.test_elite import clear
from tests.test_missions import campaign_clear
from tests.test_tactics import files


@pytest.mark.parametrize("mission", range(len(MISSION_IDS)))
@pytest.mark.parametrize("difficulty", range(3))
def test_elite_clear_resimulates_under_its_own_rules(
    tmp_path: Path, mission: int, difficulty: int
) -> None:
    g = clear(mission, difficulty)
    source = Replay.from_game(g)
    path = tmp_path / "elite.gz"
    assert source.elite and not current_best(source, mission, difficulty)
    source.save(path)
    result = Replay.load_clear(path)
    assert result
    saved, final = result
    assert saved == source and isinstance(final, Elite)
    assert final.track == g.track and final.stats == g.stats and final.phase == g.phase
    pb = Playback(saved)
    pb.seek(saved.duration)
    pb.seek(2 * HZ)
    pb.seek(saved.duration)
    assert vars(pb.game) == vars(final)
    branch = pb.fork()
    assert isinstance(branch, Elite) and branch.tick == final.tick - 1
    branch.step(saved.inputs[-1])
    assert vars(branch) == vars(final)


@pytest.mark.parametrize("target", ["pilot", "Echo 1"])
def test_interceptor_aim_survives_seeks_and_takeover(target: str) -> None:
    g = Elite(prepared(3, 1) if target == "Echo 1" else (), mission=3)
    while g.outcome == "flying":
        g.step(Input(rewind=g.tick >= 3 * HZ - REWIND))
    pb = Playback(Replay.capture(g))
    marks = {m.label: m.tick for m in Timeline(pb).marks if m.lane == THREAT}
    lock, fire = marks[f"Lock on {target}"], marks[f"Crossfire on {target}"]
    assert marks["Interceptors inbound"] < lock < fire
    shot = next(e for e in pb.seek(fire).events if e.kind == "crossfire")
    aim = next(e for e in pb.seek(lock).events if e.kind == "lead")
    assert aim.owner == shot.owner == int(target == "Echo 1")
    assert (aim.x, aim.y) == (shot.x, shot.y)
    branch = pb.fork()
    assert isinstance(branch, Elite)
    for _ in range(fire - lock):
        branch.step(Input(dy=-1))
    assert shot in branch.events and branch.pilot != pb.game.pilot
    assert vars(pb.seek(g.tick)) == vars(g)


@pytest.mark.parametrize("mission, action", [(0, "broke generator"), (2, "defused mine")])
def test_timeline_distinguishes_destroyed_defenses_from_escort_kills(
    mission: int, action: str
) -> None:
    g = Elite(mission=mission)
    while g.outcome == "flying":
        g.step(
            Input(
                dx=int(mission == 0 and g.tick < 34),
                fire=g.tick >= (2 if mission == 0 else 3) * HZ,
                rewind=g.tick >= 6 * HZ - REWIND,
            )
        )
    pb = Playback(Replay.capture(g))
    marks = Timeline(pb).marks
    hit = next(mark for mark in marks if mark.label == f"Pilot {action}")
    assert not any(mark.label == "Escort down" and mark.tick == hit.tick for mark in marks)
    for tick, active in ((hit.tick - 1, True), (hit.tick, False)):
        frame = pb.seek(tick)
        assert isinstance(frame, Elite)
        defended = bool(frame.mines) if mission == 2 else any(unit.cover for unit in frame.units)
        assert defended == active


def test_elite_import_ignores_flags_and_rejects_invalid_ids(tmp_path: Path) -> None:
    source = Replay.from_game(clear(0, 1))
    path = tmp_path / "elite.gz"
    source.save(path)
    data = json.loads(gzip.decompress(path.read_bytes()))
    assert data["mission"] == "elite-split-gate-3"
    data["elite"] = False
    path.write_bytes(gzip.compress(json.dumps(data).encode()))
    assert Replay.load(path) == source
    for changes in (
        {"mission": "elite-split-gate-2"},
        {"mission": "elite-convoy-3"},
        {"mission": "elite-trial-01-3"},
        {"inputs": data["inputs"][:-1]},
        {"echoes": ()},
    ):
        path.write_bytes(gzip.compress(json.dumps(data | changes).encode()))
        assert Replay.load(path) is None


@pytest.mark.usefixtures("desktop")
def test_elite_takeover_and_comparison_are_isolated(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    standard = Replay.from_game(campaign_clear(0))
    source = Replay.from_game(clear(0, 1))
    assert not compare.compatible(source, standard)
    assert not compare.compatible(standard, source)
    campaign = best_file(tmp_path, 0, 1)
    standard.save(campaign)
    path = a.elite.path(0, 1)
    source.save(path)
    compare.remember(path, source, standard)
    assert not path.with_suffix(".alternate.gz").exists()
    before = files(tmp_path)
    a.remember_practice(standard)
    a.open_replay(source)
    t = a.tactics
    assert t
    tap(a, pg.K_x)
    choose(a, "Compare clears")
    assert a.page == "timeline" and not t.right
    choose(a, "Squadron paths")
    assert t.paths
    a.draw()
    tap(a, pg.K_ESCAPE)
    t.scrub(t.duration)
    choose(a, "Take control")
    assert isinstance(t.branch, Elite)
    a.draw()
    # Vary the final input while the finishing shot is already in flight.
    if not source.inputs[-1].focus:
        key(a, pg.K_x)
    a.advance(1 / HZ)
    key(a, pg.K_x, False)
    assert t.branch.outcome == "won" and a.page == "take_result"
    assert a.practice_wins == [standard]
    alternate = a.elite.practice_wins[0]
    assert alternate.elite and compare.compatible(source, alternate)
    choose(a, "Compare clears")
    assert t.right and t.right.replay == alternate
    t.scrub(t.duration)
    a.draw()
    assert isinstance(t.left.game, Elite) and isinstance(t.right.game, Elite)
    assert files(tmp_path) == before
    compare.remember(path, source, alternate)
    assert compare.alternatives(path, source) == [alternate]
    assert not compare.alternatives(campaign, source)
