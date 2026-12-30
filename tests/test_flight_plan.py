"""Check every briefing diagram independently of the combat clock."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.convoy import CONVOY
from echo.flight_plan import draw_preview
from echo.graphics import TEAL, Canvas, px
from echo.sim import COPY_LENGTH, HUNTER_WINDUP, HZ, SYNC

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


def _diagram(mission: int, tick: int) -> tuple[str, list[str]]:
    c = Canvas()
    with patch.object(c, "text", wraps=c.text) as text:
        draw_preview(c, tick / HZ, False, mission)
    labels = [call.args[0] for call in text.call_args_list]
    roles = sorted(
        (call.args[1], call.args[0])
        for call in text.call_args_list
        if call.args[0] == "YOU" or call.args[0].startswith("ECHO")
    )
    return "\n".join(labels), [name for _, name in roles]


def test_blackout_crosses_on_the_long_light_and_links_at_sixteen_and_a_half() -> None:
    assert "HOLD CENTER" in _diagram(1, 2 * HZ - 1)[0]
    cross, pilots = _diagram(1, 2 * HZ)
    assert "CROSS RIGHT" in cross and "14.00 s" in cross and pilots == ["ECHO", "YOU"]
    assert "KEEP FIRING" in _diagram(1, 4 * HZ + SYNC - 1)[0]
    assert "ARMOR OPEN" in _diagram(1, 4 * HZ + SYNC)[0]


def test_graveyard_records_two_wings_before_adding_live_center_fire() -> None:
    assert _diagram(2, 0)[1] == ["YOU"]
    assert _diagram(2, 3 * HZ)[1] == ["ECHO 1", "YOU"]
    before, pilots = _diagram(2, 6 * HZ - 1)
    assert "FIRE CENTER" in before and pilots == ["ECHO 1", "YOU", "ECHO 2"]
    assert "ALL THREE LINKED" in _diagram(2, 6 * HZ)[0]


def test_fracture_strikes_the_recorded_position_on_the_second_flight() -> None:
    assert "FLY OVER THE NODE" in _diagram(3, HZ)[0]
    assert "STAY CLEAR" in _diagram(3, 4 * HZ - 1)[0]
    lock, pilots = _diagram(3, 4 * HZ)
    assert "STRIKE IN 1.5 s" in lock and "08.00 s" in lock and pilots == ["ECHO", "YOU"]
    assert "STRIKE IN 0.1 s" in _diagram(3, 4 * HZ + HUNTER_WINDUP - 1)[0]
    assert "NODE OFFLINE" in _diagram(3, 4 * HZ + HUNTER_WINDUP)[0]


@pytest.mark.parametrize(("start", "clock"), [(HZ, "04.00 s"), (4 * HZ, "12.00 s")])
def test_last_light_holds_fire_for_the_whole_scan(start: int, clock: str) -> None:
    assert "STOP FIRING" not in _diagram(4, start - 1)[0]
    assert clock in _diagram(4, start)[0]
    assert "STOP FIRING" in _diagram(4, start + COPY_LENGTH - 1)[0]
    assert "RESUME FIRE" in _diagram(4, start + COPY_LENGTH)[0]


def test_convoy_repeats_the_three_lane_opening_then_adds_escorts() -> None:
    for i, side in enumerate(("LEFT", "CENTER", "RIGHT")):
        assert "INTERCEPT " + side in _diagram(CONVOY, i * 2 * HZ)[0]
    pair, pilots = _diagram(CONVOY, 6 * HZ)
    assert "13.00 s" in pair and pilots == ["ECHO", "YOU"]
    triple, pilots = _diagram(CONVOY, 8 * HZ)
    assert "29.00 s" in triple and pilots == ["ECHO", "YOU", "ECHO"]


@pytest.mark.parametrize(
    ("mission", "cue"),
    [
        (1, "CROSS RIGHT"),
        (2, "ALL THREE LINKED"),
        (3, "STRIKE IN 1.5 s"),
        (4, "STOP FIRING"),
        (CONVOY, "COVER ALL THREE"),
    ],
)
def test_mission_preview_with_reduced_motion_and_remapped_controls(
    tmp_path: Path, mission: int, cue: str
) -> None:
    app = App(tmp_path)
    app.settings.reduced = True
    app.settings.bind(6, pg.K_BACKSPACE)
    app.settings.bind(4, pg.K_SPACE)
    app.select_mission(mission)
    app.goto("brief")
    area = pg.Rect(px(724, 190), px(470, 187))
    with (
        patch.object(app.canvas, "text", wraps=app.canvas.text) as text,
        patch.object(app.canvas, "key", wraps=app.canvas.key) as key,
    ):
        still = app.draw().subsurface(area).copy()
    assert any(cue in call.args[0] for call in text.call_args_list)
    keys = {call.args[3]: call.args[0] for call in key.call_args_list}
    assert keys["Guided flight"] == "BACKSPACE" and keys["Launch"] == "SPACE"
    app.advance(4.7)
    assert pg.image.tobytes(still, "RGB") == pg.image.tobytes(app.draw().subsurface(area), "RGB")
    app.handle("fire")
    assert app.page == "play" and app.game.mission == mission and app.game.tick == 0
    assert not app.game.echoes and not app.academy.training
