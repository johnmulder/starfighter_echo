"""Check only the part of the glass visible above the bridge instruments."""

import pygame as pg
import pytest

from echo.chair_view import draw
from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import ORANGE, WHITE, Canvas, px
from echo.sim import HZ, OPEN, SYNC

pytestmark = pytest.mark.usefixtures("desktop")


def _frame(
    camera: Cinema,
    index: int,
    t: float,
    *,
    lamp: bool = False,
    choice: int = -1,
    docked: bool = False,
    safe: bool = False,
) -> bytes:
    draw(camera, index, t, lamp=lamp, choice=choice, docked=docked, safe=safe)
    view = camera.c.screen.subsurface(pg.Rect(px(0, 80), px(1280, 274)))
    return pg.image.tobytes(pg.transform.smoothscale(view, (640, 137)), "RGB")


@pytest.mark.parametrize("index", range(3))
def test_bridge_approaches_are_repeatable_and_pause_with_reduced_motion(index: int) -> None:
    camera = Cinema(Canvas(), Settings())
    first = _frame(camera, index, 12)
    assert _frame(camera, index, 14.8) != first
    assert _frame(camera, index, 12) == first
    assert _frame(camera, index, 60, safe=True) != _frame(camera, index, 60)
    camera.settings.reduced = True
    assert _frame(camera, index, 12) == _frame(camera, index, 14.8)
    assert _frame(camera, index, 60, safe=True) == _frame(camera, index, 63, safe=True)


@pytest.mark.parametrize("index", [0, 1])
def test_still_changes_at_relay_link_and_safe_passage(index: int) -> None:
    camera = Cinema(Canvas(), Settings(reduced=True))
    link = (OPEN + SYNC) / HZ
    assert _frame(camera, index, link - 0.01) != _frame(camera, index, link)
    assert _frame(camera, index, link) == _frame(camera, index, 25.99)
    assert _frame(camera, index, 26) != _frame(camera, index, 25.99)
    assert _frame(camera, index, 26) == _frame(camera, index, 59)
    camera.settings.reduced = False
    for t in (16, 18 - 1 / HZ, 23, 26.5, 36):
        assert _frame(camera, index, t, choice=0) != _frame(camera, index, t, choice=1)


def test_bow_mirror_stays_readable_without_flashes() -> None:
    camera = Cinema(Canvas(), Settings(reduced=True, flashes=0))
    assert _frame(camera, 1, 3.99) != _frame(camera, 1, 4)
    draw(camera, 1, 14)
    assert camera.c.screen.get_at(px(640, 308))[:3] == ORANGE
    still = _frame(camera, 1, 14, lamp=True)
    assert camera.c.screen.get_at(px(640, 308))[:3] == WHITE
    camera.settings.reduced = False
    camera.settings.flashes = 8
    assert _frame(camera, 1, 8, lamp=True) != still


def test_rescue_winch_and_clamps_track_command_state() -> None:
    camera = Cinema(Canvas(), Settings(reduced=True))
    assert _frame(camera, 2, 35, choice=0) != _frame(camera, 2, 35, choice=1)
    assert _frame(camera, 2, 57, docked=True) != _frame(camera, 2, 57)
    camera.settings.reduced = False
    assert _frame(camera, 2, 45) != _frame(camera, 2, 56)
    assert _frame(camera, 2, 56, choice=0, docked=True) != _frame(camera, 2, 56, choice=0)
