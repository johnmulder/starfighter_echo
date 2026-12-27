"""Verify the animated bridge inserts without relying on a specific system font renderer."""

import pygame as pg
import pytest

from echo.bridge import draw
from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import GOLD, LINE, TEAL, Canvas, px
from echo.story import BRIDGE_START, LINES

pytestmark = pytest.mark.usefixtures("desktop")


def _frame(c: Canvas, clip: str, beat: int, elapsed: float, *, reduced: bool = False) -> bytes:
    draw(Cinema(c, Settings(reduced=reduced)), clip, beat, elapsed, 4.5)
    # Only the middle of the display survives the story's caption and title bars.
    shot = c.screen.subsurface(pg.Rect(px(0, 64), px(1280, 459)))
    return pg.image.tobytes(pg.transform.smoothscale(shot, (320, 115)), "RGB")


@pytest.mark.parametrize("clip", BRIDGE_START)
def test_beats_animate_seek_and_hold_still(clip: str) -> None:
    c = Canvas()
    frames = set()
    count = len(LINES[clip]) - BRIDGE_START[clip]
    for beat in range(count):
        early = _frame(c, clip, beat, 0.3)
        assert early != _frame(c, clip, beat, 3.6)
        assert early == _frame(c, clip, beat, 0.3)
        still = _frame(c, clip, beat, 0, reduced=True)
        assert still == _frame(c, clip, beat, 4.4, reduced=True)
        frames.add(still)
    assert len(frames) == count


def test_power_meter_routes_cabin_load_to_bow() -> None:
    c = Canvas()
    for t, cabin, bow in ((0.0, TEAL, LINE), (4.5, LINE, GOLD)):
        draw(Cinema(c, Settings()), "blackout", 0, t, 4.5)
        for i in range(20):
            assert c.screen.get_at(px(205 + 12 * i, 137))[:3] == cabin
            assert c.screen.get_at(px(205 + 12 * i, 179))[:3] == bow


def test_mara_checks_all_eighty_six_before_leaving_the_throttle() -> None:
    c = Canvas()
    camera = Cinema(c, Settings())
    draw(camera, "ask", 2, 2.25, 4.5)
    dots = 0
    for row in range(4):
        for col in range(22):
            x = 162 + 22 * col + 23 * (col // 11) - row * 3
            dots += int(c.screen.get_at(px(x, 351 + 29 * row))[:3] == TEAL)
    assert dots == 86
    assert c.screen.get_at(px(800, 337))[:3] == GOLD
    draw(camera, "ask", 2, 4.5, 4.5)
    assert c.screen.get_at(px(800, 337))[:3] != GOLD
