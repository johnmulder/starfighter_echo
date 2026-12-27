"""Check range cues against the simulation clock at laptop resolution."""

from pathlib import Path

import pytest

from echo.app import App
from echo.graphics import DIM, GOLD, ORANGE, WHITE, px
from echo.sim import Input
from echo.trial_art import draw_trial, preview
from echo.trials import BLOCK_Y, TRIALS, Trial
from tests.test_trials import solve

pytestmark = pytest.mark.usefixtures("desktop")


def test_reduced_motion_preserves_opening_cue_and_surviving_pilot(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    g = Trial(next(i for i, spec in enumerate(TRIALS) if spec.waves[0].start > 1 and not spec.fuse))
    x = g.wave.targets[0]
    for _ in range(g.wave.start - 1):
        g.step(Input())
    a.scene.flight(g)
    assert a.canvas.screen.get_at(px(x, 116))[:3] == DIM
    g.step(Input())
    a.scene.flight(g)
    assert a.canvas.screen.get_at(px(x, 116))[:3] == GOLD
    while g.outcome == "flying":
        g.step(Input())
    assert g.outcome == "timeout"
    a.scene.flight(g, ending=0.2, rewind=True)
    assert a.canvas.screen.get_at(px(g.pilot.x, g.pilot.y))[:3] == WHITE


def test_every_preview_and_clear_renders_without_a_boss(tmp_path: Path) -> None:
    a = App(tmp_path)
    for index in range(len(TRIALS)):
        assert preview(index, 540, 255).get_size() == px(540, 255)
        g = solve(index)
        a.scene.reset()
        a.scene.update(g)
        assert not a.scene.debris and a.scene.flash < 0
        a.scene.flight(g, ending=0.2)
        draw_trial(a.ui, g)
        cockpit = px(g.pilot.x, g.pilot.y)
        assert a.canvas.screen.get_at(cockpit)[:3] == WHITE
        a.scene.aftermath(g, 0.5)


def test_hazard_edges_match_the_range_in_reduced_motion(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    g = Trial(next(i for i, s in enumerate(TRIALS) if s.fields and s.barrier and not s.fuse))
    gate = g.spec.fields[0]
    for tick, color in ((gate.start - 1, GOLD), (gate.start, ORANGE), (gate.end, ORANGE)):
        for _ in range(g.tick, tick):
            g.step(Input())
        a.scene.flight(g)
        assert a.canvas.screen.get_at(px(gate.x - gate.radius, 303))[:3] == color
        for center, width in g.blocks:
            edge = px(center - width / 2 + 1, BLOCK_Y)
            assert min(a.canvas.screen.get_at(edge)[:3]) >= 240
    g.step(Input())
    a.scene.flight(g)
    assert a.canvas.screen.get_at(px(gate.x - gate.radius, 303))[:3] != ORANGE
