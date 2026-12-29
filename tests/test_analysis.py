"""The flight report and coaching use actual battle events and the selected retry."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.analysis import Coach, _cause, flight_evidence
from echo.app import App
from echo.sim import OPEN, SYNC, Fighter, Game, Input, Shot
from tests.test_app import tap
from tests.test_missions import campaign_inputs


def recording(*, echoes_from: Game | None = None) -> Game:
    game = Game([echoes_from.track] if echoes_from else [])
    while game.outcome == "flying":
        game.step(campaign_inputs(0, 0, game.tick))
    assert game.outcome == "rewind"
    return game


@pytest.mark.parametrize(
    ("source", "label"),
    [
        ("shot", "Escort fire"),
        ("collision", "Collision"),
        ("flanker", "Flanking fire"),
        ("copy", "Reflected fire"),
        ("barrage", "Wing barrage"),
    ],
)
def test_fatal_source_identifies_the_actual_hazard(source: str, label: str) -> None:
    g = Game()
    x, y = g.pilot.x, g.pilot.y
    if source == "collision":
        g.fighters.append(Fighter(x, y, 0, 0))
    else:
        g.bullets.append(
            Shot(
                x,
                y,
                0,
                0,
                -2 if source == "copy" else -1,
                flanker=source == "flanker",
                barrage=source == "barrage",
            )
        )
    g.step(Input())
    assert g.outcome == "hit" and g.fatal_source == source
    assert _cause(g)[0] == label


def test_shield_does_not_blame_an_earlier_hit_for_the_fatal_one() -> None:
    g = Game(difficulty=0)
    g.shields = 1
    g.bullets.append(Shot(g.pilot.x, g.pilot.y, 0, 0, -2))
    g.step(Input())
    assert (g.outcome, g.fatal_source) == ("flying", "")
    g.bullets.clear()
    while g.invulnerable:
        g.step(Input())
    g.fighters.append(Fighter(g.pilot.x, g.pilot.y, 0, 0))
    g.step(Input())
    assert g.fatal_source == "collision" and not g.mirror_hit


def test_short_overlap_remains_measurable_after_relays_go_dark() -> None:
    g = Game()
    g.tick = OPEN
    g.shots = [Shot(x, 198, 0, 0, 0) for x in (223, 1057)]
    g.step(Input())
    assert g.sync == 1
    for _ in range(SYNC):
        g.step(Input())
    assert g.sync == 0 and 0 < g.peak_sync < SYNC and not g.opened
    assert "half a second" in flight_evidence(g)[0]


def test_coach_streak_needs_repeated_failures_and_resets_on_progress() -> None:
    coach = Coach()
    early = Game()
    while early.outcome == "flying":
        early.step(Input(rewind=True, fire=True))
    coach.record(early)
    assert not coach.hint(early)
    idle = Game()
    while idle.outcome == "flying":
        idle.step(Input())
    coach.record(idle)
    assert not coach.hint(idle)
    coach.record(idle)
    assert "unarmed" in coach.hint(idle)
    assert not coach.hint(Game())
    useful = recording()
    coach.record(useful)
    coach.record(useful)
    assert not coach.hint(useful)
    assert "hold the left" in flight_evidence(useful)[0]
    duplicate = recording(echoes_from=useful)
    coach.record(duplicate)
    assert not coach.hint(duplicate)
    coach.record(duplicate)
    assert "opposite" in coach.hint(duplicate)
    coach.reset()
    coach.record(duplicate)
    assert not coach.hint(duplicate)


@pytest.mark.usefixtures("desktop")
def test_analysis_preserves_the_last_frame_and_respects_disabled_tips(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    a.settings.bind(5, pg.K_RCTRL)
    a.launch()
    a.advance(5)
    tap(a, pg.K_DOWN)
    tap(a, pg.K_z)
    g = a.game
    a.advance(5)
    assert g.outcome == "hit"
    tap(a, pg.K_DOWN)
    tap(a, pg.K_RCTRL)
    assert a.page == "analysis" and a.analysis_echoes == ()
    for enabled in (True, False):
        a.settings.hints = enabled
        before = (g.tick, g.pilot, len(g.bullets), g.outcome, a.progress.deaths)
        with patch.object(a.canvas, "text", wraps=a.canvas.text) as text:
            a.draw()
        messages = [call.args[0] for call in text.call_args_list]
        assert ("COACH" in messages) == enabled
        assert "NEXT   /   DISCARD & FLY" in messages
        assert "ESCORT FIRE" in messages
        assert before == (g.tick, g.pilot, len(g.bullets), g.outcome, a.progress.deaths)
    tap(a, pg.K_ESCAPE)
    assert a.page == "lost" and a.options()[a.selection] == "Discard & fly"
