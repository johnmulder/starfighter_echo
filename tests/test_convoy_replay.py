"""Replay the rescue, inspect a missed raid and practice the final handoff."""

import gzip
import json
from dataclasses import replace
from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.convoy import CONVOY, LIFETIME, SIDES, WAVES, Convoy
from echo.replay import Playback, Replay
from echo.sim import HZ, LIMIT, Input
from echo.telemetry import DAMAGE, THREAT, Timeline
from tests.test_academy import choose
from tests.test_app import tap
from tests.test_convoy import clear_convoy, solo_convoy


@pytest.fixture(scope="module")
def rescue() -> Convoy:
    return clear_convoy(0)


def test_solo_docking_is_a_valid_record(tmp_path: Path) -> None:
    replay = Replay.from_game(solo_convoy())
    assert replay.duration == LIMIT and not replay.echoes
    path = tmp_path / "solo.gz"
    replay.save(path)
    assert Replay.load(path) == replay


def test_record_derives_hull_from_a_complete_crossing(tmp_path: Path, rescue: Convoy) -> None:
    path = tmp_path / "escort.gz"
    replay = Replay.from_game(rescue)
    replay.save(path)
    data = json.loads(gzip.decompress(path.read_bytes()))
    assert data["mission"] == "convoy-3"
    data["hull"] = 999
    path.write_bytes(gzip.compress(json.dumps(data).encode()))
    saved = Replay.load(path)
    assert saved == replay and saved.hull == rescue.hull
    assert saved.rank < replace(saved, hull=saved.hull - 1, echoes=()).rank
    assert replace(saved, echoes=saved.echoes[:-1]).rank < saved.rank
    pb = Playback(saved)
    assert vars(pb.seek(LIMIT)) == vars(rescue)
    pb.seek(HZ)
    assert vars(pb.seek(LIMIT)) == vars(rescue)
    for changes in (
        {"mission": "convoy-2"},
        {"inputs": data["inputs"][:-1]},
        {"inputs": [Input()] * LIMIT, "echoes": []},
    ):
        path.write_bytes(gzip.compress(json.dumps(data | changes).encode()))
        assert Replay.load(path) is None


def test_raids_and_hull_damage_match_the_actual_impacts() -> None:
    g = Convoy(difficulty=0)
    while g.outcome == "flying":
        g.step(Input())
    assert g.outcome == "convoy"
    pb = Playback(Replay.capture(g))
    timeline = Timeline(pb)
    assert timeline.marks[-1].label == "Kestrel lost"
    for tick, lane in g.missed:
        side = SIDES[lane]
        at = tick - LIFETIME[g.difficulty]
        assert any(
            m.lane == THREAT and m.tick == at and m.label == f"{side} raid" for m in timeline.marks
        )
        assert any(
            m.lane == DAMAGE and m.tick == tick and side.lower() in m.label for m in timeline.marks
        )
    assert vars(pb.seek(g.tick)) == vars(g)
    branch = pb.fork()
    assert isinstance(branch, Convoy) and branch.hull > 0
    assert branch.raiders and branch.missed != g.missed
    branch.step(Input())
    assert vars(branch) == vars(g)


@pytest.mark.usefixtures("desktop")
def test_plan_opens_at_the_raid_that_broke_through(tmp_path: Path) -> None:
    a = App(tmp_path)
    g = Convoy(difficulty=1)
    while g.outcome == "flying":
        g.step(Input())
    assert g.last_hit
    a.game = g
    a.goto("analysis")
    a.analysis_echoes = (g.track,)
    a.analysis_choice = "Save echo & fly"
    tap(a, pg.K_r)
    t = a.tactics
    assert t and t.paths and not any(t.paths.windows.values())
    assert t.duration == LIMIT and t.tick == g.last_hit[0] - LIFETIME[g.difficulty]
    a.draw()
    tap(a, pg.K_ESCAPE)
    assert a.page == "analysis" and a.game is g


@pytest.mark.usefixtures("desktop")
def test_practice_compares_docked_hull_without_changing_the_record(
    tmp_path: Path, rescue: Convoy
) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    replay = Replay.from_game(rescue)
    a.open_replay(replay)
    t = a.tactics
    assert t
    t.scrub(WAVES[0][0])
    a.draw()
    tap(a, pg.K_x)
    assert t.timeline.marks[-1].label == "Kestrel docked"
    choose(a, "Squadron paths")
    assert t.paths and t.paths.mission == CONVOY
    a.draw()
    tap(a, pg.K_ESCAPE)
    # Leave the final center raid unanswered. Kestrel takes damage on docking.
    t.scrub(55 * HZ)
    tap(a, pg.K_r)
    a.draw()
    a.advance(5)
    assert a.page == "take_result" and isinstance(t.branch, Convoy)
    assert t.branch.hull == rescue.hull - 1
    assert a.practice_wins[0].hull == t.branch.hull
    choose(a, "Compare clears")
    assert t.right and a.page == "compare"
    t.scrub(LIMIT)
    a.draw()
    assert vars(t.left.game) == vars(rescue)
    assert isinstance(t.right.game, Convoy) and t.right.game.hull < rescue.hull
    tap(a, pg.K_ESCAPE)
    assert t.tick == 55 * HZ and a.page == "timeline"
    assert not any(tmp_path.iterdir())
