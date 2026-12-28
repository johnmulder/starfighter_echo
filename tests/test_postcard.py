"""Nell's ticket and the thank-you letter, with and without motion."""

import pygame as pg
import pytest

from echo.graphics import Canvas, px
from echo.postcard import PAPER, _sign, draw

pytestmark = pytest.mark.usefixtures("desktop")


def test_ticket_and_letter_reveal_and_fit_both_positions() -> None:
    c = Canvas()

    def shot(kind: str, t: float, reduced: bool = False, x: int = 640) -> bytes:
        c.screen = pg.Surface(c.screen.get_size(), pg.SRCALPHA)
        draw(c, kind, t, reduced, x)
        bounds = pg.Rect(px(x - 255, 90), px(510, 390))
        assert bounds.contains(c.screen.get_bounding_rect())
        return pg.image.tobytes(c.screen.subsurface(bounds), "RGB")

    blank = shot("blank", 0)
    assert blank == shot("race", 0) == shot("ride", 0)
    finished = {blank}
    for kind in ("race", "ride", "letter"):
        final = shot(kind, 1.5)
        assert final == shot(kind, 0, reduced=True, x=900)
        assert len({shot(kind, 0), shot(kind, 0.75), final}) == 3
        finished.add(final)
    assert len(finished) == 4


def test_one_signature_for_each_passenger() -> None:
    c = Canvas()
    c.screen.fill(PAPER)
    _sign(c)
    # Ignore the red heart and sample the pen marks in each space on the ruled sheet.
    ink = pg.mask.from_threshold(c.screen, (70, 90, 100), (68, 85, 99))
    slots = [
        pg.Rect(px(20 + 40 * col, 82 + 29 * row), px(28, 20))
        for row in range(8)
        for col in range(11)
    ]
    assert sum(bool(ink.overlap(pg.mask.Mask(r.size, fill=True), r.topleft)) for r in slots) == 86
