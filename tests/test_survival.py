"""Exercise endless sectors with the same movement, shot and hazard rules as the campaign."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.sim import HZ, LIMIT, Fighter, Input, Shot
from echo.survival import Survival, draw_survival


def steer(g: Survival) -> Input:
    """Fire down the center, tapping sideways if a round is about to cross the cockpit."""
    for shot in g.bullets:
        if shot.vy > 0:
            eta = (g.pilot.y - shot.y) / shot.vy
            if 0 < eta < 0.45 and abs(g.pilot.x - shot.x - eta * shot.vx) < 20:
                return Input(dx=1 if g.pilot.x < 640 else -1, fire=True)
    return Input(fire=True, focus=True)


@pytest.mark.parametrize("level", range(3))
def test_sector_clock_and_rolling_formation(level: int) -> None:
    g = Survival(level)
    history = []
    previous_waves = 0
    for sector in range(1, 5 if level == 1 else 2):
        for _ in range(LIMIT // 15):
            controls = steer(g)
            for _ in range(15):
                g.step(controls)
        assert g.elapsed == sector * LIMIT and g.outcome == "sector"
        assert g.wave > previous_waves
        previous_waves = g.wave
        history.append(g.track)
        previous = g
        g = previous.next_sector()
        assert g.sector == sector + 1 and g.tick == 0
        assert g.elapsed == previous.elapsed and g.kills == previous.kills > 0
        assert g.pilot == previous.pilot
        assert len(g.echoes) == min(sector, 3)
        assert all(t is saved for t, saved in zip(g.echoes, history[-3:], strict=True))
    g.step(Input())
    assert any(event.kind == "fire" and event.owner == 1 for event in g.events)


def test_survival_has_no_carrier_or_rewind_and_requires_movement() -> None:
    g = Survival(1)
    warning = False
    while g.outcome == "flying":
        g.step(Input(fire=True, focus=True, rewind=True))
        warning |= any(e.kind == "lock" for e in g.events)
    assert warning and g.outcome == "hit" and g.fatal_source == "flanker"
    assert not g.rewind and not g.stats[0].turret and not g.stats[0].core
    assert not g.beam and not any(g.lit) and g.kills > 0
    final = g.elapsed
    g.step(Input())
    assert g.elapsed == final
    with pytest.raises(ValueError):
        g.next_sector()


def test_credit_echo_kill_and_carry_shield_damage_but_never_revive_on_boundary() -> None:
    g = Survival(0)
    g.step(Input(fire=True))
    g.tick = LIMIT - 1
    g.bullets.append(Shot(g.pilot.x, g.pilot.y, 0, 0, -1))
    g.step(Input())
    assert g.shields == 1 and g.outcome == "sector"
    g = g.next_sector()
    assert g.shields == 1 and g.invulnerable > 0
    g.fighters.append(Fighter(640, 550, 0, 0))
    g.step(Input())
    assert g.stats[1].kills == g.kills == 1 and not g.stats[0].kills
    last = Survival(2)
    last.tick = LIMIT - 1
    last.bullets.append(Shot(last.pilot.x, last.pilot.y, 0, 0, -1))
    last.step(Input())
    assert last.outcome == "hit"


def test_survival_renders_the_actual_wave_and_clock(tmp_path: Path, desktop: None) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    a.settings.keys[4] = pg.K_LCTRL
    a.pilot.survival[0] = (3 * LIMIT + HZ, 45)
    g = Survival(0)
    for _ in range(2 * HZ):
        g.step(Input())
    with (
        patch.object(a.scene, "_carrier") as carrier,
        patch.object(a.canvas, "text", wraps=a.canvas.text) as text,
    ):
        a.scene.flight(g)
        draw_survival(a.ui, g)
        carrier.assert_not_called()
        labels = [call.args[0] for call in text.call_args_list]
        assert "00:02.00" in labels and "03:01.00" in labels
        assert a.controls.label("fire") in labels
        assert any("Target locked" in s for s in labels)
