"""Exercise escort warnings and docking with the real flight renderer."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.convoy import DIVE, LANES, WAVES, Convoy
from echo.escort_art import countdown, draw_convoy
from echo.graphics import DIM, GOLD, ORANGE, WHITE, px
from echo.sim import Input
from tests.test_convoy import clear_convoy

pytestmark = pytest.mark.usefixtures("desktop")


def test_reduced_motion_keeps_approach_dive_and_cockpit_visible(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    a.settings.trails = a.settings.shake = a.settings.flashes = 0
    g = Convoy()
    spawn, lanes = WAVES[0]

    def at(tick: int) -> pg.Color:
        for _ in range(g.tick, tick):
            g.step(Input())
        a.scene.flight(g)
        draw_convoy(a.ui, g)
        assert a.canvas.screen.get_at(px(g.pilot.x, g.pilot.y))[:3] == WHITE
        return a.canvas.screen.get_at(px(LANES[lanes[0]], 113))

    assert at(spawn - 1)[:3] == DIM
    assert countdown(1) == "0.1 s"
    assert at(spawn)[:3] == GOLD
    assert at(g.raiders[0].due - DIVE)[:3] == ORANGE
    assert at(g.raiders[0].due)[:3] != ORANGE
    assert g.hull == g.max_hull - 1


def test_docking_skips_boss_explosion(tmp_path: Path) -> None:
    a = App(tmp_path)
    g = clear_convoy(1)
    a.scene.update(g)
    a.scene.flight(g, ending=0.5)
    assert not a.scene.rings
    a.scene.aftermath(g, 1.0)
