"""Verify fleet art and accessibility using the same surfaces that ship in the game."""

from pathlib import Path

import pygame as pg
import pytest

from echo import fleet
from echo.app import App
from echo.graphics import SIZE, WHITE, Canvas, px
from echo.sim import CORE, Input, Pose
from tests.test_barrage import linked
from tests.test_missions import campaign_clear

pytestmark = pytest.mark.usefixtures("desktop")


def test_five_distinct_silhouettes_with_moving_parts() -> None:
    c = Canvas()
    c.screen = pg.Surface(SIZE, pg.SRCALPHA)
    silhouettes: list[pg.mask.Mask] = []
    for mission in range(5):
        c.screen.fill((0, 0, 0, 0))
        fleet.hull(c, mission, 0, CORE[1])
        mask = pg.mask.from_surface(c.screen)
        assert mask.get_at(px(*CORE))
        for other in silhouettes:
            assert mask.count() + other.count() - 2 * mask.overlap_area(other, (0, 0)) > 10000
        silhouettes.append(mask)
        before = pg.image.tobytes(c.screen, "RGB")
        c.screen.fill((0, 0, 0, 0))
        fleet.hull(c, mission, 0, CORE[1], link=1)
        assert pg.image.tobytes(c.screen, "RGB") != before


def test_reduced_motion_stills_the_flyby_but_keeps_the_warning_and_pilot(tmp_path: Path) -> None:
    a = App(tmp_path)

    def preview(t: float) -> bytes:
        return pg.image.tobytes(a.ui.cinema.approach(1, t, 470, 155), "RGB")

    assert preview(0.1) != preview(4.6)
    a.settings.reduced = True
    a.settings.trails = a.settings.shake = a.settings.flashes = 0
    assert preview(0.1) == preview(4.6)
    g = linked(0)
    for _ in range(225):
        g.step(Input())
    g.pilot = Pose(g.barrage[0].x_at(570), 570)
    assert "dashed lines" in a.ui.hint(g)
    a.scene.flight(g)
    screen = a.canvas.screen
    assert screen.get_at(px(g.pilot.x, g.pilot.y))[:3] == WHITE
    lane = px(g.pilot.x, 380)
    assert screen.get_at(lane).r > screen.get_at((lane[0] + 10, lane[1])).r


def test_victory_moves_the_camera_without_moving_the_recording(tmp_path: Path) -> None:
    a = App(tmp_path)
    g = campaign_clear(4)
    state = g.tick, g.pilot, len(g.track.poses), len(g.inputs)
    a.scene.flight(g, ending=0.14)
    start = pg.image.tobytes(a.canvas.screen, "RGB")
    a.scene.flight(g, ending=0.6)
    assert pg.image.tobytes(a.canvas.screen, "RGB") != start
    a.scene.aftermath(g, 1.3)
    assert (g.tick, g.pilot, len(g.track.poses), len(g.inputs)) == state
