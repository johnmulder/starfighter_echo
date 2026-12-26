"""Cosmetic finishes for the interceptor. All paint follows the existing hull."""

from functools import lru_cache
from math import cos, radians, sin
from typing import TYPE_CHECKING

import pygame as pg

from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Color, S, sprite, tint

if TYPE_CHECKING:
    from .ui import Interface

NAMES = ("Echo 07", "Northstar", "Daybreak", "Crownfire", "Aurora")
_REQUIREMENTS = (
    "Standard issue for the Marigold escort.",
    "Earn a campaign medal.",
    "Complete a daily challenge.",
    "Clear all five bosses in one rush.",
    "Stay alive for one minute in Survival.",
)
# Ceramic panels, leading edges, identification bands.
_PAINT = (
    (WHITE, ORANGE, (99, 122, 144)),
    ((56, 102, 245), (255, 215, 64), WHITE),
    ((255, 191, 40), (239, 65, 19), (46, 54, 84)),
    ((243, 48, 78), WHITE, (255, 190, 57)),
    ((128, 64, 214), (49, 255, 183), (50, 204, 220)),
)


@lru_cache(maxsize=40)
def hull(finish: int, bank: int = 3, *, preview: bool = False) -> pg.Surface:
    """Project decals onto the top-down and three-quarter views of the same model."""
    if preview:
        # Cinema imports the gameplay ghost, so defer its art loader until draw time.
        from .cinema import art

        original = art("dart4")
    else:
        original = sprite(f"pilot{bank}")
    if not finish:
        return original
    ceramic, edge, band = _PAINT[finish]
    paint = pg.Surface(original.get_size(), pg.SRCALPHA)
    paint.fill(ceramic)
    span = S * cos(radians(12 * (bank - 3)))

    def project(x: int, y: int) -> tuple[float, float]:
        if preview:
            # Orthographic basis of the level fighter in tools/cinema_models.py.
            return 256 - 0.14 * x - 5.90 * y, 256 + 4.94 * x + 1.47 * y
        return 34 * S + span * x, (34 + y) * S

    def stripe(front: int, slope: int, width: int, color: Color) -> None:
        for side in (-1, 1):
            pg.draw.polygon(
                paint,
                color,
                [
                    project(0, front),
                    project(side * 34, front + slope),
                    project(side * 34, front + slope + width),
                    project(0, front + width),
                ],
            )

    if finish == 1:
        stripe(-13, 24, 4, band)
        stripe(-7, 24, 2, band)
    elif finish == 2:
        stripe(-36, 0, 17, edge)
        stripe(7, 2, 6, band)
    elif finish == 3:
        stripe(-35, 53, 9, band)
        stripe(-27, 53, 6, edge)
    else:
        for n in range(3):
            stripe(-25 + 13 * n, 30, 4 + n, band if n else edge)

    # Use the model's orange panels as an accent mask and preserve the original
    # lighting, transparent perimeter, canopy and illuminated engines.
    pg.transform.threshold(paint, original, (162, 65, 38), (96, 78, 52), edge, 1, None, True)
    colored = pg.transform.grayscale(original)
    colored.blit(paint, (0, 0), special_flags=pg.BLEND_RGB_MULT)
    # The red panels lose most of their brightness in the luminance pass.
    paint.fill((0, 0, 0))
    pg.transform.threshold(
        paint, original, (207, 65, 38), (52, 78, 52), tint(edge, 0.40), 1, None, True
    )
    colored.blit(paint, (0, 0), special_flags=pg.BLEND_RGB_ADD)
    pg.transform.threshold(colored, original, (90, 181, 201), (97, 92, 68), None, 2, None, True)
    # SIMD grayscale can overwrite alpha. Transfer only RGB onto the old mask.
    result = original.copy()
    result.fill((0, 0, 0), special_flags=pg.BLEND_RGB_MULT)
    result.blit(colored, (0, 0), special_flags=pg.BLEND_RGB_ADD)
    return result


def draw(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    pilot = a.pilot
    selection = a.selection if a.selection < len(NAMES) else pilot.livery
    t = 0.0 if a.settings.reduced else a.page_time
    a.scene.background(t)
    c.shade(147)
    c.shade(130, DARK, 0, 0, 506, 720)
    c.heading("PILOT   /   FIGHTER FINISHES", "HANGAR")
    c.mono(f"{sum(pilot.unlocked)} / {len(NAMES)}   AVAILABLE", 1196, 104, TEAL, 15, "right", 2)
    c.line((79, 160), (506, 160), LINE)
    ui.menu(80, 219, 297, 66)
    for i in range(len(NAMES)):
        row = 219 + i * 66
        if i == pilot.livery:
            c.mono("EQUIPPED", 393, row, TEAL, 14)
        elif not pilot.unlocked[i]:
            c.mono("LOCKED", 393, row, DIM, 14)
        else:
            c.diamond(400, row, 5, TEAL)

    # Bay guides, projected exhaust and moving preview. Keep the ship still
    # when reduced motion is on.
    x, y = 867, 300 + 6 * sin(t * 1.6)
    accent = _PAINT[selection][1]
    c.glow(x, y, 206, tint(accent, 0.22))
    for i in range(4):
        c.arc(x, 300, 166, 0.03 + i / 4, 0.19, LINE, 1)
        c.arc(x, 300, 171, 0.08 + i / 4, 0.01, accent, 2)
    for u, v in ((108, 253), (101, 343)):
        ui.cinema.plume(x + (u - 256) * 0.84, y + (v - 256) * 0.84, 145, t, (41, 189, 253))
    c.img(pg.transform.smoothscale_by(hull(selection, preview=True), 0.84 * S), x, y)

    c.line((543, 493), (1195, 493), LINE)
    c.text(NAMES[selection].upper(), 546, 537, 30, WHITE, "display", tracking=2)
    c.img(hull(selection), 1150, 553)
    for n, col in enumerate(_PAINT[selection]):
        c.box(949 + 38 * n, 528, 31, 18, col)
    ready = pilot.unlocked[selection]
    msg = (
        _REQUIREMENTS[selection]
        if not ready
        else "Cosmetic finish. All flight systems stay unchanged."
    )
    c.text(msg, 546, 583, 19, TEAL if ready else GOLD, max_w=530)
    c.line((76, 631), (1205, 631), LINE)
    left = c.key(ui.key("up") + " / " + ui.key("down"), 79, 664, "Preview")
    if ready and a.selection != pilot.livery and a.selection < len(NAMES):
        left = c.key(ui.key("fire"), left, 664, "Equip")
    c.key(ui.key("pause"), left, 664, "Back")
