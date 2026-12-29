"""Check the Split Gate demonstration independently of the combat clock."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.flight_plan import draw_preview
from echo.graphics import TEAL, Canvas, px
from echo.sim import HZ, SYNC

pytestmark = pytest.mark.usefixtures("desktop")


def test_rescue_and_first_action_are_clear_with_or_without_the_scene(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.bind(6, pg.K_BACKSPACE)
    app.settings.voice = 0
    app.mix()

    def captions() -> str:
        with patch.object(app.canvas, "text", wraps=app.canvas.text) as text:
            app.draw()
        return "\n".join(call.args[0] for call in text.call_args_list)

    app.activate("Launch sortie")
    assert "KIT’S SISTER  /  CAPTAIN OF MARIGOLD" in captions()
    app.handle("fire")
    assert "YOU  /  ECHO PILOT" in captions()
    app.handle("pause")
    assert app.page == "brief"
    plan = captions()
    assert "Your sister Mara has 86 people" in plan and "60 seconds per flight" in plan
    assert "hold BACKSPACE to rewind" in plan and "Save echo & fly" in plan
    assert "both relays lit together for half a second" in plan
    app.goto("title")
    app.seen.clear()
    app.settings.story = False
    app.activate("Launch sortie")
    assert app.page == "brief" and captions() == plan


def test_preview_rewinds_and_only_opens_after_the_overlap() -> None:
    c = Canvas()

    def frame(t: float) -> tuple[list[str], int]:
        with (
            patch.object(c, "text", wraps=c.text) as text,
            patch.object(c, "diamond", wraps=c.diamond) as diamond,
        ):
            draw_preview(c, t, False)
        return [call.args[0] for call in text.call_args_list], sum(
            call.args[3] == TEAL for call in diamond.call_args_list
        )

    early, lit = frame(0)
    assert lit == 0 and "YOU" in early and "ECHO" not in early
    first, lit = frame(1)
    assert lit == 1 and "16.5 s" in first and "ARMOR LOCKED" in first
    rewind, lit = frame(2.5)
    assert "REWIND & SAVE" in rewind and "18.0 s" in rewind
    assert "09.0 s" in frame(3.25)[0]
    second, lit = frame(4)
    assert lit == 0 and {"YOU", "ECHO", "00.0 s"} <= set(second)
    overlap = 5.5
    holding, lit = frame(overlap + (SYNC - 1) / HZ)
    assert lit == 2 and "ARMOR OPEN" not in holding
    open_frame, lit = frame(overlap + SYNC / HZ)
    assert lit == 2 and "ARMOR OPEN" in open_frame
    assert frame(8) == (early, 0)


def test_reduced_briefing_shows_both_passes_without_motion(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.reduced = True
    app.goto("brief")
    area = pg.Rect(px(724, 190), px(470, 187))
    with patch.object(app.canvas, "text", wraps=app.canvas.text) as text:
        still = app.draw().subsurface(area).copy()
    labels = [call.args[0] for call in text.call_args_list]
    assert labels.count("YOU") == 2 and labels.count("ECHO") == 1
    assert "ARMOR LOCKED" in labels and "ARMOR OPEN" in labels
    app.advance(5.7)
    assert pg.image.tobytes(still, "RGB") == pg.image.tobytes(app.draw().subsurface(area), "RGB")
    app.handle("fire")
    assert app.page == "play" and app.game.tick == 0 and not app.game.echoes
