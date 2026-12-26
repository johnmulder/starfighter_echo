"""Exercise paint and personal-best comparisons on the actual flight renderer."""

from pathlib import Path

import pygame as pg
import pytest

from echo import hangar
from echo.app import App
from echo.controls import Settings
from echo.graphics import WHITE, Canvas, px
from echo.scene import Scene
from echo.sim import LIMIT, Game, Input, Pose, Track
from tests.test_app import tap

pytestmark = pytest.mark.usefixtures("desktop")


def test_hangar_keyboard_preview_equip_and_restart(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.challenges.hub("Hangar")
    tap(app, pg.K_z)
    assert app.page == "hangar" and app.options() == (*hangar.NAMES, "Back")
    for i in range(1, len(hangar.NAMES)):
        tap(app, pg.K_DOWN)
        assert app.selection == i
        app.draw()
        tap(app, pg.K_z)
        assert app.scene.livery == app.pilot.livery == 0
    app.pilot.survival[1] = (LIMIT, 30)
    tap(app, pg.K_z)
    assert app.scene.livery == app.pilot.livery == 4
    tap(app, pg.K_DOWN)
    app.draw()  # The Back row keeps the equipped ship in view.
    tap(app, pg.K_ESCAPE)
    assert app.page == "challenges" and app.options()[app.selection] == "Hangar"
    assert App(tmp_path).scene.livery == 4


def test_liveries_are_distinct_and_preserve_the_original_silhouette() -> None:
    choices = range(len(hangar.NAMES))
    angles = [[hangar.hull(i, bank) for i in choices] for bank in range(7)]
    angles.append([hangar.hull(i, preview=True) for i in choices])
    for views in angles:
        assert len({pg.image.tobytes(view, "RGBA") for view in views}) == len(views)
        base = pg.mask.from_surface(views[0])
        for view in views[1:]:
            paint = pg.mask.from_surface(view)
            assert base.count() == paint.count() == paint.overlap_area(base, (0, 0))


def test_shared_route_never_obscures_the_live_cockpit() -> None:
    scene = Scene(Canvas(), Settings(reduced=True))
    game = Game()
    game.step(Input())
    x, y = px(game.pilot.x, game.pilot.y)
    cockpit = scene.c.screen.subsurface(x - 60, y - 60, 120, 120)
    for i in range(len(hangar.NAMES)):
        scene.livery = i
        scene.flight(game)
        original = pg.image.tobytes(cockpit, "RGB")
        scene.flight(game, reference=game.track)
        assert scene.c.screen.get_at((x, y))[:3] == WHITE
        assert pg.image.tobytes(cockpit, "RGB") == original


def test_best_is_a_clocked_visual_only_and_disappears_after_its_last_tick() -> None:
    scene = Scene(Canvas(), Settings())
    live, best = Game(), Game()
    for _ in range(60):
        live.step(Input())
        best.step(Input(dx=-1, fire=True))
    assert best.track.volleys

    def frame(reference: Track | None = None) -> bytes:
        scene.flight(live, reference=reference)
        return pg.image.tobytes(scene.c.screen, "RGB")

    plain = frame()
    ghost = frame(best.track)
    assert ghost != plain
    # Extra poses are in the future. Firing data has no place on the reference.
    assert frame(Track([*best.track.poses, Pose(1130, 400)])) == ghost
    live.step(Input())
    assert frame(best.track) == frame()
    assert not live.echoes and not live.shots and not live.track.volleys
