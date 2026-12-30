"""Check that hostile outlines survive small, monochrome laptop rendering."""

import pygame as pg
import pytest

from echo.controls import Settings
from echo.convoy import Convoy
from echo.elite import Elite
from echo.graphics import WHITE, Canvas, px
from echo.scene import Scene
from echo.sim import Beam, Game, Input, Shot, Warning

pytestmark = pytest.mark.usefixtures("desktop")


def laptop(scene: Scene, game: Game) -> pg.Surface:
    scene.flight(game)
    return pg.transform.grayscale(pg.transform.smoothscale(scene.c.screen, (960, 540)))


def bright(image: pg.Surface, x: int, y: int) -> int:
    return sum(
        image.get_at((i, j)).r >= 200 for i in range(x - 14, x + 15) for j in range(y - 14, y + 15)
    )


def test_contrast_separates_enemy_fire_from_pilot_fire_without_flashes() -> None:
    scene = Scene(Canvas(), Settings(reduced=True, flashes=0))
    g = Elite()
    g.bullets = [
        Shot(240, 400, 0, 270, -1),
        Shot(500, 400, 0, 325, -1, barrage=True),
        Shot(740, 400, 0, 290, -2),
        Shot(1040, 400, -200, 320, -1, flanker=True),
    ]
    g.shots = [Shot(320, 400, 0, -950, 0)]
    plain = laptop(scene, g)
    scene.prefs.contrast = True
    marked = laptop(scene, g)
    for x in (180, 375, 555, 780):
        assert bright(marked, x, 300) > bright(plain, x, 300) + 25
    assert bright(marked, 240, 300) == bright(plain, 240, 300)
    assert pg.image.tobytes(marked, "RGB") == pg.image.tobytes(laptop(scene, g), "RGB")
    scene.prefs.contrast = False
    assert pg.image.tobytes(plain, "RGB") == pg.image.tobytes(laptop(scene, g), "RGB")


def test_dashed_sights_and_wing_arrows_gain_visible_edges() -> None:
    scene = Scene(Canvas(), Settings(reduced=True, flashes=0))
    g = Game()
    g.beam = Beam((640, 720), (940, 720), 0.5, False)
    g.barrage = (Warning((224, 208), (224, 720), 0.5, 60),)
    plain = laptop(scene, g)
    scene.prefs.contrast = True
    marked = laptop(scene, g)
    for x, y in ((480, 300), (168, 405)):
        assert bright(marked, x, y) > bright(plain, x, y)


@pytest.mark.parametrize("distance, outcome", [(10, "flying"), (9, "hit")])
def test_outline_leaves_cockpit_visible_and_collision_radius_unchanged(
    distance: int, outcome: str
) -> None:
    scene = Scene(Canvas(), Settings(contrast=True, reduced=True, flashes=0))
    g = Convoy()
    g.bullets.append(Shot(g.pilot.x + distance, g.pilot.y, 0, 0, -1))
    scene.flight(g)
    assert scene.c.screen.get_at(px(g.pilot.x, g.pilot.y))[:3] == WHITE
    g.step(Input())
    assert g.outcome == outcome
