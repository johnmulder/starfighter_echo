"""Fly timed escorts with keyboard controls and test interception boundaries."""

import pytest

from echo.convoy import LANES, LIFETIME, WAVES, Convoy, route
from echo.sim import HZ, LIMIT, REWIND, Input, Shot, Track


def _fly(g: Convoy, turns: tuple[tuple[float, int], ...], fps: int) -> Convoy:
    while g.outcome == "flying":
        lane = next(lane for at, lane in reversed(turns) if g.tick >= at * HZ)
        distance = LANES[lane] - g.pilot.x
        dx = 0 if abs(distance) < 1 else (1 if distance > 0 else -1)
        # The Ace tracker locks the old position. Dodge up, then return.
        dy = -1 if g.flank_danger and g.pilot.y > 465 else 0
        if not g.flank_danger and g.pilot.y < 569:
            dy = 1
        controls = Input(dx=dx, dy=dy, fire=True, focus=not dx)
        for _ in range(HZ // fps):
            g.step(controls)
    return g


def solo_convoy(difficulty: int = 1) -> Convoy:
    """A fast solo pilot can cover pairs and sacrifice one hull per triple."""
    return _fly(
        Convoy(difficulty=difficulty),
        (
            (0, 0),
            (3, 1),
            (7, 2),
            (13.25, 0),
            (17.25, 1),
            (19, 0),
            (21.25, 2),
            (24, 1),
            (25.25, 0),
            (29.25, 1),
            (32, 2),
            (33.25, 1),
            (36, 0),
            (37.25, 1),
            (41.25, 2),
            (43, 0),
            (46, 1),
            (49, 2),
            (51, 0),
            (54, 1),
        ),
        60,
    )


def clear_convoy(difficulty: int, *, fps: int = 60) -> Convoy:
    """Record left, alternate center and right, then extend the left guard."""
    echoes: tuple[Track, ...] = ()
    for turns in (
        ((0, 0), (3, 1), (7, 2), (11, 0)),
        ((0, 2), (15, 1), (19, 2), (23, 1), (27, 2)),
        ((0, 0),),
    ):
        g = _fly(Convoy(echoes, difficulty=difficulty), turns, fps)
        assert g.outcome == "convoy"
        echoes = (*echoes, g.track)
    return _fly(
        Convoy(echoes, difficulty=difficulty),
        ((0, 1), (38, 2), (40, 1), (42, 2), (44, 0), (46, 1), (49, 2), (51, 0), (55, 1)),
        fps,
    )


@pytest.mark.parametrize("level", range(3))
@pytest.mark.parametrize("fps", (30, 60, 120))
def test_keyboard_escort(level: int, fps: int) -> None:
    g = clear_convoy(level, fps=fps)
    assert g.outcome == "won" and g.tick == LIMIT and g.hull == g.max_hull
    assert not g.missed and not g.raiders and g.next_wave is None
    assert all(stats.kills for stats in g.stats)
    assert all(e.duration < LIMIT and e.cause == "convoy" for e in g.echoes)


@pytest.mark.parametrize("level", (0, 1))
def test_solo_escort(level: int) -> None:
    g = solo_convoy(level)
    assert g.outcome == "won" and not g.echoes
    assert g.hull == g.max_hull - 3


@pytest.mark.parametrize("level", range(3))
def test_warn_then_close_on_the_moving_ship(level: int) -> None:
    g = Convoy(difficulty=level)
    assert g.next_wave == (HZ, (0,))
    for _ in range(HZ):
        g.step(Input())
    (attacker,) = g.raiders
    assert attacker.lane == 0 and attacker.due == HZ + LIFETIME[level]
    assert any(e.kind == "raid" for e in g.events)
    for _ in range(g.tick, attacker.due - 1):
        g.step(Input())
    assert g.hull == g.max_hull and g.last_hit is None
    g.step(Input())
    assert g.ship == route(g.tick) == (attacker.x, attacker.y)
    assert g.hull == g.max_hull - 1 and g.last_hit == (g.tick, 0)
    assert attacker not in g.raiders and any(e.kind == "hull" for e in g.events)


def test_an_echo_can_intercept_after_fading() -> None:
    first = Convoy()
    end = HZ + HZ // 4
    for t in range(end):
        first.step(
            Input(dx=-1 if t < HZ else 0, fire=True, focus=t >= HZ, rewind=t >= end - REWIND)
        )
    assert first.outcome == "rewind" and not first.track.hits
    g = Convoy((first.track,))
    for _ in range(end):
        g.step(Input())
    assert any(e.kind == "fade" for e in g.events) and g.raiders
    for _ in range(HZ):
        g.step(Input())
    assert not g.raiders and g.stats[1].kills == 1 and g.stats[0].kills == 0


@pytest.mark.parametrize("outcome", ("hit", "convoy", "won"))
def test_docking_resolves_final_impacts_before_rewind(outcome: str) -> None:
    # On Story the last center raider reaches Kestrel exactly at docking.
    g = Convoy(difficulty=0)
    g.wave = len(WAVES) - 1
    g.tick = WAVES[-1][0] - 1
    g.hull = 1
    for _ in range(g.tick, LIMIT - 1):
        g.step(Input())
    assert g.outcome == "flying"
    if outcome != "convoy":
        g.raiders[0].hp = 1
        x, y = route(LIMIT)
        g.shots.append(Shot(x, y + 8, 0, -960, 0))
    if outcome == "hit":
        g.shields = g.invulnerable = 0
        g.bullets.append(Shot(g.pilot.x, g.pilot.y, 0, 0, -1))
    g.rewind = REWIND - 1
    g.step(Input(rewind=True))
    assert g.outcome == g.track.cause == outcome
    assert g.hull == (0 if outcome == "convoy" else 1)
    g.step(Input())
    assert g.tick == LIMIT and not g.events
