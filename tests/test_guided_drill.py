"""The optional two-flight lesson uses a real recording and a protected core kill."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.dialogue import SCRIPT
from echo.drills import Drill, _instruction, draw_drill
from echo.sim import CORE, HZ, LIMIT, OPEN, REWIND, SYNC, Input, Track
from echo.training import CROSSING, SAVE
from tests.test_drills import fly

AIM = Input(fire=True, focus=True)


@pytest.fixture
def echo() -> Track:
    first = Drill(1, guided=True)
    fly(first, CROSSING, Input(dx=-1, fire=True))
    fly(first, SAVE - CROSSING, AIM)
    fly(first, REWIND, Input(rewind=True))
    assert first.passed and first.game.outcome == "rewind"
    return first.game.track


def link(echo: Track) -> Drill:
    second = Drill(2, echo, guided=True)
    fly(second, CROSSING, Input(dx=1, fire=True))
    fly(second, OPEN - 1 - CROSSING, AIM)
    fly(second, SYNC - 1, AIM)
    assert second.game.sync == SYNC - 1 and not second.game.opened
    assert second.game.echoes[0] is echo and second.message() is None
    return second


def test_correction_only_on_wrong_side_and_only_once(echo: Track) -> None:
    with pytest.raises(ValueError, match="recording"):
        Drill(2, guided=True)
    normal = Drill(2)
    fly(normal, HZ, Input(dx=-1))
    assert normal.message() is None
    second = Drill(2, echo, guided=True)
    fly(second, HZ, Input(dx=1))
    assert second.message() is None
    fly(second, 2 * HZ, Input(dx=-1))
    assert second.message() == SCRIPT["mara_left"]
    fly(second, 4 * HZ, Input(dx=-1))
    assert second.message() is None
    fly(second, OPEN, Input())
    assert second.done and not second.passed and "right" in second.result


@pytest.mark.parametrize("outcome", ["timeout", "rewind"])
def test_link_alone_does_not_finish_the_guided_sortie(echo: Track, outcome: str) -> None:
    d = link(echo)
    d.step(AIM)
    assert d.game.opened and not d.done and d.target == CORE[0]
    fly(d, LIMIT, Input(rewind=outcome == "rewind"))
    assert d.game.outcome == outcome and not d.passed and "center" in d.result
    assert d.message() is None


@pytest.mark.usefixtures("desktop")
def test_safe_rewind_progress_and_captions_follow_settings(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.reduced = app.settings.auto_fire = True
    app.settings.voice = 0
    app.settings.keys[4:] = [pg.K_LCTRL, pg.K_RCTRL, pg.K_BACKSPACE, pg.K_RSHIFT]
    app.mix()
    first = Drill(1, guided=True)
    assert "release LEFT CTRL" in _instruction(app.ui, first)[1]
    fly(first, CROSSING, Input(dx=-1, fire=True))
    fly(first, 2 * HZ - CROSSING, AIM)
    assert first.message() == SCRIPT["mara_plan"]
    with (
        patch("echo.drills._aim") as arrows,
        patch.object(app.canvas, "text", wraps=app.canvas.text) as text,
    ):
        draw_drill(app.ui, first)
        arrows.assert_not_called()
        assert any(SCRIPT["mara_plan"][1] in x.args[0] for x in text.call_args_list)
        app.settings.story = False
        text.reset_mock()
        draw_drill(app.ui, first)
        assert not any(SCRIPT["mara_plan"][1] in x.args[0] for x in text.call_args_list)
        first.step(Input())
        draw_drill(app.ui, first)
        arrows.assert_called_once()
    fly(first, SAVE - first.game.tick, AIM)
    fly(first, REWIND // 2, Input(rewind=True))
    label, hint, progress = _instruction(app.ui, first)
    assert label == "LEFT RECORDED" and "Hold BACKSPACE for 0.6 s" in hint
    assert progress == 0.5 and first.message() is None
    first.step(Input())
    assert _instruction(app.ui, first)[2] == 0


@pytest.mark.usefixtures("desktop")
def test_guidance_hands_off_to_the_center_until_victory(echo: Track, tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.keys[2] = pg.K_a
    second = link(echo)
    assert _instruction(app.ui, second)[0] == "BOTH LIT"
    second.step(AIM)
    assert second.message() == SCRIPT["mara_brother"]
    assert "Use A to cross" in _instruction(app.ui, second)[1]
    fly(second, CROSSING, Input(dx=-1))
    assert _instruction(app.ui, second)[0] == "CENTER LANE"
    second.step(AIM)
    assert _instruction(app.ui, second)[0] == "TURRET"
    fly(second, 4 * HZ, AIM)
    assert _instruction(app.ui, second)[0] == "CORE EXPOSED"
    assert second.message() is None
    draw_drill(app.ui, second)
    fly(second, 10 * HZ, AIM)
    assert second.passed and second.game.outcome == "won" and second.game.core_hp == 0
