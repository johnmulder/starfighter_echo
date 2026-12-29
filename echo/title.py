"""Custom flight insignia and slanted title lettering."""

from functools import cache

import pygame as pg

from .graphics import DIM, ORANGE, WHITE, Canvas, S, label
from .version import VERSION


@cache
def wordmark() -> pg.Surface:
    # Condensed, banked upper line and a wider lower line with three wake marks.
    mark = pg.Surface((840, 255), pg.SRCALPHA)
    for word, width, height, y, x, spacing, color in (
        ("STARFIGHTER", 758, 72, 3, 42, 2, WHITE),
        ("ECHO", 622, 156, 92, 0, -3, ORANGE),
    ):
        im = label(word, 144, color, "display", spacing)
        im = pg.transform.smoothscale(im.subsurface(im.get_bounding_rect()), (width, height))
        for row in range(height):
            mark.blit(im, (x + round(0.24 * (height - row)), y + row), (0, row, width, 1))
    for x, w, c in ((643, 40, ORANGE), (697, 28, (210, 69, 35)), (739, 16, (145, 48, 30))):
        pg.draw.polygon(mark, c, [(x, 247), (x + 37, 92), (x + 37 + w, 92), (x + w, 247)])
    return mark


def title(canvas: Canvas) -> None:
    canvas.mono(f"FLIGHT TEST    /    v{VERSION}", 77, 64, DIM, 14, tracking=2)
    canvas.screen.blit(wordmark(), (round(70 * S), round(113 * S)))
