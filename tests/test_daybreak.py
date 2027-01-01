"""The Dawn Run must remain readable above the landing-light instruments."""

import pygame as pg
import pytest

from echo.daybreak import MINT, _finish, draw
from echo.graphics import ORANGE, TEAL, Canvas, px

pytestmark = pytest.mark.usefixtures("desktop")


def _view(c: Canvas) -> bytes:
    area = c.screen.subsurface(pg.Rect(px(180, 90), px(920, 260)))
    return pg.image.tobytes(pg.transform.smoothscale(area, (230, 65)), "RGB")


@pytest.mark.parametrize("across", [True, False])
def test_gradient_has_neighbors_along_both_scaled_axes(
    monkeypatch: pytest.MonkeyPatch, across: bool
) -> None:
    smoothscale = pg.transform.smoothscale

    def scale(strip: pg.Surface, size: tuple[int, int]) -> pg.Surface:
        # Reject an unsafe strip before the native filter can read past its edge.
        assert min(strip.get_size()) >= 2
        return smoothscale(strip, size)

    monkeypatch.setattr(pg.transform, "smoothscale", scale)
    c = Canvas()
    _finish(c, 0, 0, 77, 48, ORANGE, TEAL, MINT, across=across)
    assert c.screen.get_at((0, 0))[:3] == ORANGE
    x, y = px(38, 24)
    middle = c.screen.get_at((x, y))
    assert middle == c.screen.get_at((x, 0) if across else (0, y))
    assert middle != c.screen.get_at((0, y) if across else (x, 0))


@pytest.mark.parametrize("room", ("galley", "window", "bridge"))
def test_cabin_motion_is_seekable_and_optional(room: str) -> None:
    c = Canvas()
    draw(c, room, 0.2, reduced=False)
    start = _view(c)
    draw(c, room, 6.8, reduced=False)
    assert start != _view(c)
    # Visiting another room or drawing a portrait cannot stain a cached scene.
    c.screen.fill(ORANGE)
    draw(c, room, 0.2, reduced=False)
    assert start == _view(c)
    draw(c, room, 1, reduced=True)
    still = _view(c)
    draw(c, room, 20, reduced=True)
    assert still == _view(c)


def test_mailboat_arrival_is_visible_with_motion_disabled() -> None:
    c = Canvas()
    frames = set()
    for alarm, docked, light in (
        (False, False, TEAL),
        (True, False, ORANGE),
        (False, True, MINT),
    ):
        draw(c, "bridge", 0, reduced=True, alarm=alarm, docked=docked)
        assert c.screen.get_at(px(239, 113))[:3] == light
        boat = c.screen.subsurface(pg.Rect(px(435, 130), px(410, 220)))
        frames.add(pg.image.tobytes(boat, "RGB"))
        view = _view(c)
        draw(c, "bridge", 9, reduced=True, alarm=alarm, docked=docked)
        assert view == _view(c)
    assert len(frames) == 3
    # The clamp arms engage the freight pods, clear of the lower instrument panel.
    draw(c, "bridge", 9, reduced=True, alarm=True, docked=True)
    assert view == _view(c)
    for side in (-1, 1):
        assert c.screen.get_at(px(640 + side * 97, 330))[:3] == MINT
