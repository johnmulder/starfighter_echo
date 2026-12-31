"""The passengers' lights must read in the portion of the film above the captions."""

import pygame as pg
import pytest

from echo.cabin import draw
from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import Canvas, px

pytestmark = pytest.mark.usefixtures("desktop")


@pytest.mark.parametrize("flashes", [0, 4])
def test_cabin_goes_dark_then_three_steady_lights_rise(flashes: int) -> None:
    camera = Cinema(Canvas(), Settings(flashes=flashes))
    screen = camera.c.screen
    # Sample the child, then each adult, at the height of the raised lamps.
    lamps = ((678, 260), (983, 243), (282, 212))
    for t, held in ((0, 0), (1.5, 0), (3, 1), (3.8, 2), (4.8, 3), (7.8, 3)):
        draw(camera, t)
        for x in (98, 640, 1182):
            assert (screen.get_at(px(x, 92)).r > 220) == (t == 0)
        for i, point in enumerate(lamps):
            assert (screen.get_at(px(*point)).r > 240) == (i < held)


def test_seeking_repeats_the_reach_and_reduced_motion_holds_the_lit_shot() -> None:
    camera = Cinema(Canvas(), Settings(flashes=0))
    visible = camera.c.screen.subsurface(pg.Rect(px(0, 64), px(1280, 458)))

    def shot(t: float) -> bytes:
        draw(camera, t)
        return pg.image.tobytes(pg.transform.smoothscale(visible, (320, 115)), "RGB")

    midway = shot(2.4)
    raised = shot(4.8)
    assert midway == shot(2.4) != raised
    camera.settings.reduced = True
    assert shot(0) == shot(2.4) == shot(7.8) == raised
