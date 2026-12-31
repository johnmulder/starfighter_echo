"""Check the passenger lights inside the visible widescreen frame."""

import pygame as pg
import pytest

from echo.cinema import Cinema, art
from echo.controls import Settings
from echo.graphics import Canvas, px
from echo.window_lights import draw

pytestmark = pytest.mark.usefixtures("desktop")


def test_hand_lights_spread_across_dark_cabins_even_with_flashes_off() -> None:
    camera = Cinema(Canvas(), Settings(flashes=0))
    view = camera.c.screen.subsurface(pg.Rect(px(0, 64), px(1280, 458)))
    original = pg.image.tobytes(art("ferry"), "RGBA")

    def lamps(t: float) -> list[pg.Rect]:
        draw(camera, t)
        return pg.mask.from_threshold(view, (255, 240, 165), (1, 1, 1)).get_bounding_rects()

    first = sorted(lamps(0), key=lambda rect: rect.x)
    assert len(first) == 3
    # The lower light in the middle belongs to the child in the reverse shot.
    assert first[1].centery > max(first[0].centery, first[2].centery)
    middle = lamps(2.4)
    last = lamps(4.8)
    assert 10 < len(middle) < 30 < len(last)
    # Both ends of the passenger deck answer. The bow stays dark.
    assert min(r.x for r in last) < px(450, 0)[0]
    assert px(950, 0)[0] < max(r.x for r in last) < px(1080, 0)[0]
    assert pg.image.tobytes(art("ferry"), "RGBA") == original


def test_seeking_and_reduced_motion_preserve_the_reveal() -> None:
    camera = Cinema(Canvas(), Settings())
    view = camera.c.screen.subsurface(pg.Rect(px(0, 64), px(1280, 458)))

    def frame(t: float) -> bytes:
        draw(camera, t)
        return pg.image.tobytes(view, "RGB")

    early = frame(0.7)
    reveal = frame(4.8)
    assert early != reveal
    assert frame(0.7) == early
    camera.settings.reduced = True
    assert frame(0) == reveal == frame(5)
    camera.settings.flashes = 0
    assert frame(5) != reveal
