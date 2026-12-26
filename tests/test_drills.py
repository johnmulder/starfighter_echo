"""Each lesson must be flown. Only a real half-second link earns the final pass."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.drills import Drill, draw_drill
from echo.sim import HZ, LIMIT, OPEN, REWIND, SYNC, Input
from tests.test_missions import campaign_inputs


def fly(drill: Drill, ticks: int, controls: Input) -> None:
    for _ in range(ticks):
        drill.step(controls)


def test_controls_need_one_continuous_second_of_focused_fire_in_the_ring() -> None:
    d = Drill(0)
    aim = Input(fire=True, focus=True)
    fly(d, HZ, aim)
    assert not d.aligned and not d.done
    fly(d, 125, Input(dx=-1))
    assert d.aligned
    fly(d, HZ, Input(fire=True))
    fly(d, HZ, Input(focus=True))
    fly(d, HZ - 1, aim)
    assert not d.done
    d.step(Input())
    fly(d, HZ - 1, aim)
    assert not d.done
    d.step(aim)
    assert d.done and d.passed
    end = d.game.tick
    d.step(Input(dx=1))
    assert d.game.tick == end


def test_idle_pilot_survives_incoming_fire_but_does_not_pass() -> None:
    d = Drill(1)
    fly(d, LIMIT, Input())
    assert d.game.outcome == "timeout" and d.done and not d.passed


@pytest.mark.parametrize("side", (-1, 1))
def test_incomplete_or_wrong_wing_recording_cannot_pass(side: int) -> None:
    d = Drill(1)
    fly(d, 125, Input(dx=side, fire=True))
    end = 12 * HZ if side < 0 else 18 * HZ
    fly(d, end - 125 - REWIND, Input(fire=True, focus=True))
    fly(d, REWIND, Input(fire=True, focus=True, rewind=True))
    assert d.done and not d.passed
    assert ("early" in d.result) == (side < 0)


def test_personal_recording_moves_the_link_window() -> None:
    record = Drill(1)
    # Delay the pilot's fire until after the usual link window has passed.
    fly(record, 125, Input(dx=-1))
    fly(record, 19 * HZ - 125, Input())
    fly(record, HZ, Input(fire=True, focus=True))
    fly(record, REWIND, Input(fire=True, focus=True, rewind=True))
    assert record.passed
    echo = record.game.track
    link = Drill(2, echo)
    assert link.game.echoes[0] is echo
    fly(link, 125, Input(dx=1, fire=True))
    fly(link, 19 * HZ - 125, Input(fire=True, focus=True))
    assert not link.done and not link.game.opened
    fly(link, 2 * HZ, Input(fire=True, focus=True))
    assert link.done and link.passed and link.game.sync == SYNC
    assert link.game.opened and link.game.opened > 19 * HZ + SYNC


def test_recorded_shots_can_complete_the_link_after_the_echo_disappears() -> None:
    record = Drill(1)
    end = OPEN + HZ // 10
    for tick in range(end):
        controls = campaign_inputs(0, 0, tick)
        record.step(controls._replace(rewind=tick >= end - REWIND))
    assert record.passed and record.hold < SYNC
    link = Drill(2, record.game.track)
    for tick in range(OPEN + HZ):
        link.step(campaign_inputs(0, 1, tick))
    assert link.passed and link.game.opened and link.game.opened > end


def test_standalone_link_uses_an_instructor_and_expires_on_a_miss() -> None:
    d = Drill(2)
    for tick in range(OPEN + HZ):
        d.step(campaign_inputs(0, 1, tick))
    assert d.passed and d.game.opened and d.game.stats[0].right and d.game.stats[1].left
    missed = Drill(2)
    fly(missed, 20 * HZ, Input())
    assert missed.done and not missed.passed and "right" in missed.result


@pytest.mark.usefixtures("desktop")
def test_hud_uses_remapped_controls_and_auto_fire(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.auto_fire = True
    app.settings.reduced = True
    app.settings.keys[4:] = [pg.K_LCTRL, pg.K_RCTRL, pg.K_RSHIFT, pg.K_BACKSPACE]
    d = Drill(1)
    fly(d, 125, Input(dx=-1, fire=True))
    with patch.object(app.canvas, "text", wraps=app.canvas.text) as text:
        draw_drill(app.ui, d)
        assert any("release LEFT CTRL" in call.args[0] for call in text.call_args_list)
        fly(d, 18 * HZ - 125, Input(fire=True, focus=True))
        draw_drill(app.ui, d)
        assert any("Hold R SHIFT" in call.args[0] for call in text.call_args_list)
