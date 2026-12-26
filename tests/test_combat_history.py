"""Old flights remain watchable while the new rules start fresh speed records."""

import json
from datetime import date
from pathlib import Path
from unittest.mock import patch

from echo.app import App
from echo.campaign import best_file
from echo.challenges import DAILY, Daily, current_best
from echo.pilot import MEDALS, MissionRecord, Pilot
from echo.replay import Playback, Replay
from echo.sim import HZ, LIMIT, SEED, Game
from echo.training import prepared
from tests.test_challenges import clear_boss
from tests.test_missions import campaign_inputs


def save_classic(path: Path, m: int, level: int, seed: int = SEED) -> Game:
    echoes = prepared(m, level, seed=seed)
    g = Game(echoes, seed, mission=m, difficulty=level, classic=True)
    while g.outcome == "flying":
        g.step(campaign_inputs(m, len(echoes), g.tick, level))
    Replay.from_game(g).save(path)
    return g


def test_v2_seek_retains_the_crossing_and_ace_flankers_without_new_guns(tmp_path: Path) -> None:
    path = best_file(tmp_path, 1, 2)
    old = save_classic(path, 1, 2)
    saved = Replay.load(path)
    assert saved and saved.version == 2 and not current_best(saved, 1, 2)
    pb = Playback(saved)
    assert pb.seek(saved.duration).track == old.track
    assert pb.seek(19 * HZ + HZ // 2).flank_danger
    assert not pb.seek(18 * HZ + HZ // 2).barrage
    assert not pb.seek(14 * HZ).crossed
    end = pb.seek(saved.duration)
    assert end.crossed and end.stats == old.stats and end.outcome == "won"


def test_v1_pilot_keeps_rewards_but_can_replace_a_faster_v2_best(
    tmp_path: Path, desktop: None
) -> None:
    path = best_file(tmp_path, 0, 1)
    old = save_classic(path, 0, 1)
    original = path.read_bytes()
    profile = {
        "version": 1,
        "missions": {"0-1": {"grade": "S", "medals": MEDALS, "ticks": old.tick, "echoes": 1}},
        "rush": {"1": 140 * HZ},
        "daily": {"2026-01-14-1": 27 * HZ},
        "survival": {"1": [LIMIT, 18]},
        "livery": 3,
        "ghost": True,
    }
    (tmp_path / "pilot.json").write_text(json.dumps(profile))
    a = App(tmp_path)
    pilot = a.pilot
    assert all(pilot.unlocked) and a.scene.livery == 3 and pilot.ghost
    assert pilot.missions[0, 1].classic and pilot.total == 3
    assert pilot.survival == {1: (LIMIT, 18)}
    assert not pilot.daily and pilot.classic_daily == profile["daily"]
    assert not pilot.rush and pilot.classic_rush == {1: 140 * HZ}
    a.settings.story = False
    a.launch(old.echoes)
    assert not a.reference and not a.rival
    clear_boss(a, delay=2)
    assert a.record and a.game.tick > old.tick
    assert a.award and a.award.grade == "A" and not a.award.new_medals
    assert pilot.missions[0, 1] == MissionRecord("S", MEDALS, a.game.tick, 1)
    assert Pilot.load(a.pilot_path) == pilot
    assert path.with_suffix(".v2.gz").read_bytes() == original
    assert current_best(Replay.load(path), 0, 1)


def test_new_daily_archives_the_old_ghost_then_compares_only_new_times(
    tmp_path: Path, desktop: None
) -> None:
    daily = Daily.for_day(date(2026, 1, 14))
    key = daily.key(1)
    path = tmp_path / f"daily-{key}.gz"
    old = save_classic(path, daily.mission, 1, daily.seed)
    original = path.read_bytes()
    Pilot(ghost=True, classic_daily={key: old.tick}).save(tmp_path / "pilot.json")
    with patch("echo.challenges.date") as local:
        local.today.return_value = daily.day
        a = App(tmp_path)
        a.challenges.start(DAILY)
        assert not a.challenges.previous and not a.rival
        clear_boss(a, delay=1)
        assert a.challenges.record and a.game.tick > old.tick
        best = a.game.tick
        a.challenges.start(DAILY)
        assert a.challenges.previous == best and a.reference and a.reference.duration == best
        clear_boss(a)
    pilot = Pilot.load(a.pilot_path)
    assert pilot.classic_daily == {key: old.tick}
    assert pilot.daily == {key: a.game.tick} and a.game.tick < best
    assert path.with_suffix(".v2.gz").read_bytes() == original
