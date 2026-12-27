"""Check animated Elite briefings and reduced-motion attack warnings."""

import pygame as pg
import pytest

from echo.controls import Settings
from echo.elite import COVER_H, COVER_W, SQUADS, Elite
from echo.elite_art import AMBER, COLORS, ICE, PINK, _sprite, preview
from echo.graphics import WHITE, Canvas, px
from echo.scene import Scene
from echo.sim import HZ, Input

pytestmark = pytest.mark.usefixtures("desktop")


def test_three_distinct_silhouettes_and_animated_deployments() -> None:
    masks = [pg.mask.from_surface(_sprite(role, 64)) for role in COLORS]
    for i, mask in enumerate(masks):
        for other in masks[:i]:
            assert mask.overlap_area(other, (0, 0)) < 0.9 * max(mask.count(), other.count())
    for mission in range(len(SQUADS)):
        first = preview(mission, 0.6, 660, 235)
        assert first.get_size() == px(660, 235)
        second = preview(mission, 2, 660, 235)
        assert pg.image.tobytes(first, "RGB") != pg.image.tobytes(second, "RGB")


def _range() -> Scene:
    return Scene(Canvas(), Settings(reduced=True, flashes=0, shake=0, trails=0))


def test_shield_edges_and_mine_radius_match_the_combat_geometry() -> None:
    scene = _range()
    screen = scene.c.screen
    g = Elite(mission=2)
    for tick in range(5 * HZ):
        g.step(Input(dx=int(tick < 95)))
    scene.flight(g)
    (generator,) = g.units
    assert generator.cover
    x, y = generator.cover
    for side in (-1, 1):
        edge = px(x + side * (COVER_W / 2 - 2), y - COVER_H / 2)
        assert screen.get_at(edge)[:3] == ICE
    (mine,) = g.mines
    rim = px(mine.x + mine.radius, mine.y)
    assert screen.get_at(rim)[:3] == AMBER
    for _ in range(g.tick, mine.end):
        g.step(Input())
    scene.flight(g)
    assert mine.active and screen.get_at(rim)[:3] != AMBER
    assert screen.get_at(px(g.pilot.x, g.pilot.y))[:3] == WHITE


def test_interceptor_reticle_stays_on_the_frozen_aim() -> None:
    scene = _range()
    g = Elite(mission=1)
    for _ in range(2 * HZ):
        g.step(Input())
    lock = g.units[0]
    assert lock.aim
    x, y = lock.aim
    for _ in range(HZ // 4):
        g.step(Input(dx=1))
    assert g.pilot.x > x
    scene.flight(g)
    assert scene.c.screen.get_at(px(x + 27, y + 27))[:3] == PINK
    for _ in range(g.tick, lock.fire):
        g.step(Input())
    scene.flight(g)
    shot = next(b for b in g.bullets if b.flanker)
    assert scene.c.screen.get_at(px(shot.x + 7, shot.y))[:3] == PINK
