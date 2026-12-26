"""Fly the scored modes with keyboard events, including retries and profile changes."""

from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import MISSIONS, best_file
from echo.challenges import DAILY, RUSH, SEEDS, SURVIVAL, Daily
from echo.pilot import Pilot
from echo.replay import Replay
from echo.sim import HZ, LIMIT, Game, Input
from echo.survival import Survival
from echo.training import prepared
from tests.test_academy import choose
from tests.test_app import key, tap
from tests.test_missions import campaign_clear, campaign_inputs
from tests.test_survival import steer

pytestmark = pytest.mark.usefixtures("desktop")


def hold(a: App, c: Input) -> None:
    for code, pressed in (
        (pg.K_LEFT, c.dx < 0),
        (pg.K_RIGHT, c.dx > 0),
        (pg.K_UP, c.dy < 0),
        (pg.K_z, c.fire != a.settings.auto_fire),
        (pg.K_x, c.focus),
        (pg.K_r, c.rewind),
    ):
        if pressed != (code in a.controls.held):
            key(a, code, pressed)


def clear_boss(a: App, *, delay: int = 0) -> None:
    g = a.game
    while a.page == "play":
        c = campaign_inputs(g.mission, len(g.echoes), g.tick, g.difficulty, silent=g.silent_copy)
        # Holding rewind should never abort or reset a scored attempt.
        firing = c.fire and not 21 * HZ < g.tick < (21 + delay) * HZ
        hold(a, c._replace(rewind=bool(a.challenges.mode), fire=firing))
        a.advance(1 / HZ)
        if g.tick == 16 * HZ:
            a.draw()
    for code in a.settings.keys:
        if code in a.controls.held:
            key(a, code, False)
    assert g.outcome == "won"
    a.draw()


@pytest.mark.parametrize("level", range(3))
def test_rush_clocks_spares_and_all_five_splits(tmp_path: Path, level: int) -> None:
    a = App(tmp_path)
    choose(a, "Challenges")
    if level != 1:
        tap(a, pg.K_LEFT if level == 0 else pg.K_RIGHT)
    choose(a, RUSH)
    ch = a.challenges
    assert ch.spares == 2 - level and a.settings.difficulty == 1
    elapsed = 0
    if level == 0:
        a.advance(1)
        tap(a, pg.K_ESCAPE)
        a.advance(15)
        choose(a, "Use spare ship")
        elapsed = HZ
        assert ch.spares == 1 and ch.ticks == elapsed and not a.game.tick
    else:
        a.advance(15)
        assert a.page == "results" and not a.pilot.rush
        if level == 1:
            elapsed = a.game.tick
            choose(a, "Use spare ship")
            assert ch.ticks == elapsed and not ch.spares
        else:
            assert "Use spare ship" not in a.options()
            choose(a, "Try again")
            assert not ch.ticks
    for i in range(len(MISSIONS)):
        assert a.game.mission == i and a.game.difficulty == level
        clear_boss(a)
        elapsed += a.game.tick
        assert a.page == "results" and ch.splits[i] == elapsed
        if not i:
            choose(a, "Review flight")
            a.advance(5)
            a.draw()
            tap(a, pg.K_ESCAPE)
            assert a.page == "results" and ch.ticks == elapsed
        if i < len(MISSIONS) - 1:
            assert not ch.record and not a.pilot_path.exists()
            a.advance(70)
            choose(a, "Next boss")
    assert ch.record and ch.cleared and not ch.continuing
    assert a.unlocked == "Crownfire"
    assert Pilot.load(a.pilot_path).rush == {level: elapsed}
    assert list(tmp_path.iterdir()) == [a.pilot_path]
    choose(a, "Challenges")
    tap(a, pg.K_ESCAPE)
    assert a.page == "title" and not a.progress.cleared and not a.flight_no


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("level", range(3))
def test_daily_objectives_reachable_for_every_formation(seed: int, level: int) -> None:
    for m in range(len(MISSIONS)):
        for silent in (False, True) if m == 4 else (False,):
            daily = Daily(date(2026, 1, 1), m, seed, "time", silent)
            echoes = prepared(m, level, silent=silent, seed=seed)
            g = Game(echoes, seed, mission=m, difficulty=level)
            while g.outcome == "flying":
                g.step(campaign_inputs(m, len(echoes), g.tick, level, silent=silent))
            assert g.outcome == "won"
            for goal in ("time", "link", "kills"):
                assert replace(daily, goal=goal).meets_goal(g), (m, silent, goal)


def test_daily_goal_retries_and_midnight(tmp_path: Path) -> None:
    today = date(2026, 1, 14)
    days = [Daily.for_day(today + timedelta(days=i)) for i in range(5)]
    assert [d.mission for d in days] == list(range(5))
    with patch("echo.challenges.date") as local:
        local.today.return_value = today
        a = App(tmp_path)
        choose(a, "Challenges")
        choose(a, DAILY)
        ch = a.challenges
        assert ch.daily == days[0] and ch.daily.goal == "time"
        clear_boss(a, delay=2)
        assert a.page == "results" and not ch.cleared and not a.pilot.daily
        assert not list(tmp_path.iterdir())
        choose(a, "Try again")
        clear_boss(a, delay=1)
        previous = a.game.tick
        assert ch.cleared and ch.record and a.unlocked == "Daybreak"
        assert a.pilot.daily == {days[0].key(1): previous}
        a = App(tmp_path)
        choose(a, "Challenges")
        choose(a, "Pilot record")
        tap(a, pg.K_x)
        tap(a, pg.K_ESCAPE)
        tap(a, pg.K_RIGHT)
        choose(a, DAILY)
        assert not a.reference and not a.rival
        tap(a, pg.K_ESCAPE)
        choose(a, "Leave run")
        tap(a, pg.K_LEFT)
        choose(a, DAILY)
        assert a.reference and a.reference.duration == previous
        local.today.return_value = days[1].day
        clear_boss(a)
        assert a.challenges.record and a.game.tick < previous
        assert a.reference.duration == previous
        assert Pilot.load(a.pilot_path).daily == {days[0].key(1): a.game.tick}
        choose(a, "Try again")
        assert a.page == "challenges" and a.challenges.daily == days[1]
        choose(a, DAILY)
        assert not a.reference and a.game.mission == 1


def test_survival_persists_only_finished_runs(tmp_path: Path) -> None:
    a = App(tmp_path)
    choose(a, "Challenges")
    choose(a, SURVIVAL)
    first = a.game
    assert isinstance(first, Survival)
    for _ in range(LIMIT // 15):
        hold(a, steer(first))
        a.advance(15 / HZ)
    hold(a, Input())
    g = a.game
    assert isinstance(g, Survival) and g.sector == 2 and g.echoes == (first.track,)
    assert not a.pilot_path.exists()
    a.draw()
    a.advance(60)
    assert a.page == "results" and a.unlocked == "Aurora"
    assert Pilot.load(a.pilot_path).survival == {1: (g.elapsed, g.kills)}
    choose(a, "Try again")
    a.advance(60)
    assert not a.challenges.record and not a.unlocked
    assert a.pilot.survival == {1: (g.elapsed, g.kills)}
    assert not a.progress.deaths


def test_returning_pilot_record_and_guest_isolation(tmp_path: Path) -> None:
    g = campaign_clear(0)
    path = best_file(tmp_path, 0, 1)
    Replay.from_game(g).save(path)
    original = path.read_bytes()
    a = App(tmp_path)
    choose(a, "Challenges")
    choose(a, "Pilot record")
    assert a.pilot.missions[0, 1].grade == "S" and not a.pilot.ghost
    tap(a, pg.K_x)
    tap(a, pg.K_z)
    assert a.page == "review"
    tap(a, pg.K_ESCAPE)
    assert a.page == "records"
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    a.settings.story = False
    a.launch(g.echoes)
    assert a.reference and a.reference.poses == g.track.poses and a.game.echoes == g.echoes
    tap(a, pg.K_ESCAPE)
    choose(a, "Best ghost · On")
    assert not a.reference
    choose(a, "Best ghost · Off")
    tap(a, pg.K_ESCAPE)
    clear_boss(a)
    assert a.page == "won" and a.award and not a.award.new_medals
    assert a.game.stats == g.stats and a.reference and path.read_bytes() == original
    owner = a.pilot_path.read_bytes()
    a.start_guest()
    assert a.pilot == Pilot() and not a.reference
    choose(a, "Challenges")
    choose(a, SURVIVAL)
    a.advance(60)
    assert a.pilot.survival and a.report and not a.report.flights
    guest = a.folder
    a.end_guest()
    assert not guest.exists() and a.pilot_path.read_bytes() == owner
    assert not a.pilot.survival and a.pilot.ghost
