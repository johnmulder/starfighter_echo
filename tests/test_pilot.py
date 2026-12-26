"""Grade completed flights from their simulation clock and resolved echo actions."""

import json
from pathlib import Path

import pytest

from echo.pilot import MEDALS, MissionRecord, Pilot
from echo.replay import Playback, Replay
from echo.sim import HZ, LIMIT, REWIND, Game, Track
from tests.test_missions import campaign_inputs


def test_each_grading_mark_and_medal_cutoff_uses_whole_ticks() -> None:
    pilot = Pilot()
    flight = Game([Track(), Track()])
    with pytest.raises(ValueError):
        pilot.award(flight)
    flight.outcome = "won"
    flight.tick = 35 * HZ + 1
    flight.opened = 35 * HZ // 2 + 1
    assert pilot.award(flight).grade == "D"
    flight.tick -= 1
    assert pilot.award(flight).grade == "C"
    flight.opened -= 1
    assert pilot.award(flight).grade == "B"
    flight.tick = 28 * HZ
    assert pilot.award(flight).grade == "A"
    flight.echoes = (Track(),)
    award = pilot.award(flight)
    assert award.grade == "S" and all(award.marks)
    assert "Precision" not in award.medals
    flight.tick = 30 * HZ + 1
    flight.opened = 17 * HZ + 1
    before = pilot.award(flight)
    assert "Efficiency" not in before.medals and "Precision" not in before.medals
    flight.tick -= 1
    flight.opened -= 1
    assert pilot.award(flight).medals == MEDALS
    flight.legacy = True
    with pytest.raises(ValueError):
        pilot.award(flight)


def test_highest_grade_and_medals_survive_a_faster_clear() -> None:
    pilot = Pilot()
    flight = Game([Track()], mission=4)
    flight.tick = 28 * HZ
    flight.outcome = "won"
    flight.opened = 17 * HZ
    first = pilot.award(flight)
    assert first.new_medals == ("Precision", "Efficiency")
    assert not pilot.award(flight).new_medals
    flight.echoes = (Track(), Track())
    flight.stats[1].left = 10
    flight.tick -= HZ
    faster = pilot.award(flight)
    assert faster.grade == "A" and faster.new_medals == ("Ingenuity",)
    assert pilot.missions[4, 1] == MissionRecord("S", MEDALS, 27 * HZ, 2)
    flight.echoes = (Track(),)
    pilot.award(flight)
    assert pilot.missions[4, 1].echoes == 1
    flight.difficulty = 2
    assert pilot.award(flight).new_medals == MEDALS
    assert len(pilot.missions) == 2 and pilot.total == 3 and pilot.title == "Pilot"


def _medal_clear(m: int, d: int) -> Game:
    # Use airborne shots in Split Gate. Have each Graveyard wing help break
    # the turret during its first second before peeling off to its relay.
    echoes: list[Track] = []
    for flight in range(3 if m == 2 else 2):
        g = Game(echoes, mission=m, difficulty=d)
        while g.outcome == "flying":
            c = campaign_inputs(m, flight, g.tick, d, silent=True)
            if m in (0, 4) and flight == 0:
                c = c._replace(rewind=g.tick >= 16 * HZ + 24 - REWIND)
            if m == 2 and flight < 2:
                move = (-1 if not flight else 1) if HZ <= g.tick < HZ + 125 else 0
                c = c._replace(dx=move, focus=not move)
            g.step(c)
        if g.outcome == "won":
            return g
        assert g.outcome == "rewind"
        echoes.append(g.track)
    raise AssertionError("The formation did not win")


@pytest.mark.parametrize("difficulty", range(3))
def test_all_fifteen_medals_are_achievable_with_real_inputs(difficulty: int) -> None:
    pilot = Pilot()
    assert pilot.title == "Cadet"
    for m in range(5):
        game = _medal_clear(m, difficulty)
        award = pilot.award(game)
        assert award.grade == "S" and award.new_medals == MEDALS
    assert pilot.title == "Ace" and pilot.total == 15


def test_silent_scans_and_airborne_shots_still_count_when_importing_a_best(tmp_path: Path) -> None:
    flight = _medal_clear(4, 1)
    assert flight.opened and flight.echoes[0].duration < flight.opened
    path = tmp_path / "last-light.gz"
    Replay.from_game(flight).save(path)
    replay = Replay.load(path)
    assert replay
    imported = Playback(replay).seek(replay.duration)
    assert Pilot().award(imported).medals == Pilot().award(flight).medals == MEDALS


def test_pilot_save_restores_records_preferences_and_earned_liveries(tmp_path: Path) -> None:
    path = tmp_path / "profile" / "pilot.json"
    pilot = Pilot.load(path)
    assert pilot.unlocked == (True, False, False, False, False)
    pilot.award(_medal_clear(3, 1))
    pilot.daily["2026-12-27-0"] = 27 * HZ
    pilot.rush[2] = 124 * HZ
    pilot.survival[0] = (LIMIT - 1, 33)
    assert pilot.unlocked == (True, True, True, True, False)
    pilot.survival[1] = (LIMIT, 40)
    pilot.livery = 4
    pilot.ghost = True
    pilot.save(path)
    assert list(path.parent.iterdir()) == [path]
    assert Pilot.load(path) == pilot
    pilot.survival.clear()
    pilot.save(path)
    restored = Pilot.load(path)
    assert restored.livery == 0 and restored.ghost and restored.daily == pilot.daily


def test_invalid_records_do_not_grant_rewards(tmp_path: Path) -> None:
    path = tmp_path / "pilot.json"
    pilot = Pilot(ghost=True)
    pilot.save(path)
    valid = json.loads(path.read_text())
    for change in (
        {"ghost": 1},
        {"survival": {"0": [-1, 0]}},
        {"daily": {"today-1": 1200}},
        {"rush": {"3": 1240}},
        {"missions": {"0-1": {"grade": "Z", "medals": [], "echoes": 1, "ticks": 3400}}},
        {"missions": {"0-1": {"grade": "S", "medals": ["bogus"], "echoes": 1, "ticks": 3400}}},
    ):
        path.write_text(json.dumps(valid | change))
        assert Pilot.load(path) == Pilot()
    for raw in ("{", "null", "[]"):
        path.write_text(raw)
        assert Pilot.load(path) == Pilot()
