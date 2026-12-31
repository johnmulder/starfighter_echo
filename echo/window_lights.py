"""The view from Echo 07 as the passengers at the windows answer Kit."""

from functools import lru_cache
from math import sin

import pygame as pg

from .cinema import FERRY_JETS, Cinema, art, resized
from .fleet import ease
from .graphics import DARK, LINE, Canvas, tint
from .skies import sky

# Cabin centres in ferry.png. Leave the bridge, lifeboats and bow dark.
# Match the three adjoining panes inside the cabin. The child's light sits lower.
_LIGHTS = (
    (-1.0, ((720, 319), (738, 322), (754, 312))),
    (0.63, ((701, 327), (686, 330))),
    (1.12, ((776, 371), (770, 368), (809, 361), (789, 364))),
    (1.45, ((437, 454), (417, 458), (441, 451), (458, 450), (396, 462))),
    (1.76, ((913, 274), (930, 271), (906, 277))),
    (2.03, ((607, 315), (575, 323), (591, 319))),
    (2.26, ((338, 417), (343, 419))),
    (2.54, ((1030, 306), (1011, 309), (1036, 304), (1051, 300), (977, 320))),
    (2.70, ((566, 422), (584, 417), (528, 430), (601, 411), (548, 426))),
    (3.00, ((515, 374),)),
    (3.17, ((843, 296), (807, 301))),
    (3.48, ((878, 342), (862, 347), (886, 342), (900, 336))),
    (3.97, ((364, 472),)),
)


@lru_cache(maxsize=1)
def _unpowered() -> pg.Surface:
    """Mask the four curved strips of lit glass while retaining their mullions."""
    ship = art("ferry").copy()
    bands = pg.Surface(ship.get_size(), pg.SRCALPHA)
    for height, panes in (
        (23, [(763, 211), (847, 187), (895, 169), (939, 139), (962, 112)]),
        (12, [(291, 394), (892, 242), (929, 231), (1001, 193), (1050, 149)]),
        (19, [(296, 428), (944, 266), (1014, 235), (1087, 182)]),
        (21, [(317, 483), (1048, 300), (1120, 268), (1173, 234), (1198, 211), (1210, 184)]),
    ):
        pg.draw.lines(bands, "white", False, panes, height)
    warm = pg.mask.from_threshold(ship, (228, 186, 102), (53, 86, 78, 1))
    windows = warm.overlap_mask(pg.mask.from_surface(bands), (0, 0))
    ship.fill((80, 104, 136), special_flags=pg.BLEND_RGB_MULT)
    windows.to_surface(ship, setcolor=(12, 27, 42), unsetcolor=None)
    return ship


def _rim(c: Canvas, shift: float) -> None:
    """Near edge of Kit's canopy, moving against the ferry."""
    x = -36 + shift
    for offset, width, color in (
        (0, 71, DARK),
        (0, 54, LINE),
        (7, 31, (12, 23, 37)),
        (26, 3, (83, 127, 154)),
    ):
        c.line((x + offset, 45), (x + offset + 143, 538), color, width)
    for i in range(6):
        c.disc(x + 5 + 23 * i, 110 + 79 * i, 5, DARK)
        c.disc(x + 5 + 23 * i, 110 + 79 * i, 2, LINE)
    c.poly([(751, 534), (1280, 437), (1280, 534)], DARK)
    c.line((751, 534), (1280, 437), LINE, 5)
    c.line((890, 511), (1217, 451), (94, 132, 157), 2)
    for i in range(6):
        c.line((1096 + 24 * i, 491 - 4 * i), (1081 + 24 * i, 515 - 4 * i), LINE, 9)


def draw(camera: Cinema, t: float) -> None:
    """Pull back from one window until Kit can see the length of Marigold."""
    c = camera.c
    if camera.settings.reduced:
        t = 4.8
    sky(c, 1, t)
    u = ease(t / 4.72)
    scale = 1.45 - 0.61 * u
    x, y = 486 + 156 * u + 4 * t, 290 + 8 * u - 1.4 * t
    for i, (a, b) in enumerate(FERRY_JETS):
        if x + (a - 320) * 2 * scale < -52:
            continue
        camera.plume(
            x + (a - 320) * 2 * scale,
            y + (b - 160) * 2 * scale,
            (218 if i < 2 else 145) * scale,
            t,
            (26, 87, 140),
        )
    # At the start of the shot, only a third of the hull fits between the bars.
    ship = _unpowered()
    crop = pg.Rect(
        640 - x / scale - 2, 320 + (64 - y) / scale - 2, 1280 / scale + 5, 458 / scale + 5
    )
    crop = crop.clip(ship.get_rect())
    c.img(
        resized(ship.subsurface(crop), scale),
        x + (crop.x + crop.w / 2 - 640) * scale,
        y + (crop.y + crop.h / 2 - 320) * scale,
    )
    for start, group in _LIGHTS:
        for i, (a, b) in enumerate(group):
            raised = ease((t - start - 0.12 * i) / (0.38 + 0.04 * i))
            if not raised:
                continue
            # Hands lift at different speeds and sway independently behind the glass.
            phase = a + t * (1.45 + 0.27 * i)
            cx = x + (a - 640 + 1.5 * sin(phase)) * scale
            cy = y + (b - 320 + 4 * (1 - raised) + 0.88 * sin(phase * 1.3)) * scale
            radius = scale * (1.9 if i % 2 else 2.8)
            if camera.settings.flashes:
                warmth = ((199, 79, 12), (161, 93, 29), (143, 58, 15))[a % 3]
                c.glow(cx, cy, round(21 * scale), tint(warmth, round(raised * 5) / 5))
            c.disc(cx, cy, radius * raised, (255, 143, 40))
            c.disc(cx, cy, radius * raised * 0.65, (255, 240, 165))
    _rim(c, 58 * (1 - u))
