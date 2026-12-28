"""Verify the animated bridge inserts without relying on a specific system font renderer."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.bridge import draw
from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import GOLD, LINE, TEAL, Canvas, px
from echo.story import BRIDGE_START, LINES, TIMES
from echo.throttle import PAD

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
    # Her fingers cover the center of the bar until she releases it.
    assert c.screen.get_at(px(915, 315))[:3] == PAD
    draw(camera, "ask", 2, 0, 4.5)
    assert c.screen.get_at(px(893, 177))[:3] == PAD
    draw(camera, "ask", 2, 4.5, 4.5)
    assert c.screen.get_at(px(893, 177))[:3] != PAD
    assert c.screen.get_at(px(800, 337))[:3] != GOLD


def test_muted_gallery_uses_line_time_for_speech_and_ignores_kits_voice(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.voice = 0
    a.mix()
    a.start_story("ask", "chapters")

    def face(beat: int, t: float) -> bytes:
        a.story.elapsed = TIMES["ask"][beat] + t
        cheek = a.draw().subsurface(pg.Rect(px(196, 290), px(233, 130)))
        return pg.image.tobytes(cheek, "RGB")

    spoken = face(4, 0.2)
    reply = face(3, 1.65)
    voice = a.audio.voices.pop(a.story.line)
    assert face(3, 1.65) == reply
    a.audio.voices[a.story.line] = voice
    assert face(4, 0.2) == spoken
    line = a.story.line
    voice = a.audio.voices.pop(line)
    assert face(4, 0.2) != spoken
    a.settings.reduced = True
    still = face(4, 0.2)
    a.audio.voices[line] = voice
    assert face(4, 0.2) == still == face(4, 3.9)
