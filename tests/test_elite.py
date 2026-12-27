"""Play every Elite rematch with keyboard controls and check attack timing."""

import pytest

from echo.elite import BLAST_TIME, TRAVEL, Elite, Mine
from echo.sim import COCKPIT, CORE, HZ, SHIELD_GRACE, TURRET_HP, Input, Pose, Shot, Track
from echo.training import prepared

IDLE = Input()


def controls(g: Elite) -> Input:
    """Wait out the crossing mines, attack the generator and dip under a pincer."""
    t, m = g.tick, g.mission
    if g.opened and t >= (18.6 if m == 3 else 16.8) * HZ:
        # On Ace let the outer escort fire pass before committing to the generator.
        generator = any(u.kind == "carrier" and (g.difficulty < 2 or u.cover) for u in g.units)
        target = 747 if generator else 640
    else:
        departure = (0, (14.9, 14.6, 14.3)[g.difficulty], 60, 2, 14.7 if g.difficulty == 2 else 14)[
            m
        ]
        target = 1053 if t >= departure * HZ else 640
    dx = 0 if abs(g.pilot.x - target) < 5 else 1 if g.pilot.x < target else -1
    dy = 0
    if m != 3 and (m in (2, 4) or g.difficulty == 2) and 19.5 * HZ <= t < 19.75 * HZ:
        dy = 1
    if g.opened and m == 3 and 25.7 * HZ <= t < 25.9 * HZ:
        dy = 1
    return Input(dx, dy, fire=True, focus=not (dx or dy))


def clear(mission: int, difficulty: int) -> Elite:
    game = Elite(prepared(mission, difficulty), mission=mission, difficulty=difficulty)
    while game.outcome == "flying":
        game.step(controls(game))
    return game


@pytest.mark.parametrize("mission", range(5))
@pytest.mark.parametrize("difficulty", range(3))
def test_rematches(mission: int, difficulty: int) -> None:
    g = clear(mission, difficulty)
    assert g.outcome == "won" and g.phase == "Breach"
    assert g.opened and g.breached and g.opened < g.breached < g.tick


def advance(g: Elite, tick: int, action: Input = IDLE) -> None:
    for _ in range(g.tick, tick):
        g.step(action)
    assert g.tick == tick


@pytest.mark.parametrize("y", [305, 570])
def test_shield_intercepts_focus_even_at_the_top_of_the_field(y: int) -> None:
    g = Elite()
    g._arrivals.clear()
    advance(g, 3 * HZ)
    assert g.units[0].cover and "GENERATOR" in g.threat
    g.pilot = Pose(640, y)
    aim = Input(fire=True, focus=True)
    advance(g, g.tick + HZ // 2, aim)
    assert g.turret_hp == TURRET_HP
    advance(g, g.tick + 34, Input(dx=1))
    advance(g, g.tick + HZ, aim)
    assert not g.units and g.stats[0].kills == 1
    advance(g, g.tick + 34, Input(dx=-1))
    advance(g, g.tick + HZ // 2, aim)
    assert g.turret_hp < TURRET_HP


def test_layer_and_mine_are_both_vulnerable_through_the_final_tick() -> None:
    for intercept in (True, False):
        g = Elite(mission=2)
        g._arrivals.clear()
        advance(g, 3 * HZ - 1)
        layer = g.units[0]
        assert layer.fire == g.tick + 1 and "LAYER" in g.threat
        if intercept:
            g.shots.extend(Shot(layer.x, layer.y, 0, 0, 0) for _ in range(layer.hp))
        g.step(Input())
        assert not g.units
        if intercept:
            assert not g.mines and g.stats[0].kills == 1
            continue
        mine = g.mines[0]
        assert mine.start == g.tick and (mine.x, mine.y) == layer.end
        advance(g, mine.end - 1)
        assert "0.1 s" in g.threat
        g.shots.extend(Shot(mine.x, mine.y, 0, 0, 0) for _ in range(mine.hp))
        g.step(Input())
        assert not g.mines and g.outcome == "flying"
        assert any(e.kind == "defuse" for e in g.events)


def test_layer_contact_and_full_blast_share_story_shield_grace() -> None:
    g = Elite(mission=2, difficulty=0)
    g._arrivals.clear()
    advance(g, 2 * HZ - 1)
    g.pilot = Pose(*g.units[0].end)
    g.step(Input())
    assert g.invulnerable == SHIELD_GRACE and g.shields == 1
    advance(g, 3 * HZ)
    assert g.shields == 1 and not g.units
    advance(g, g.mines[0].end)
    assert g.shields == 0 and "BLAST" in g.threat
    advance(g, g.tick + BLAST_TIME)
    assert not g.mines and g.outcome == "flying"
    assert g.invulnerable == SHIELD_GRACE - BLAST_TIME


@pytest.mark.parametrize("outside", [0, 1])
def test_blast_boundary_and_final_core_hit(outside: int) -> None:
    g = Elite()
    g.opened = 1
    g.core_hp = 1
    mine = Mine(640, 510, 0, 1)
    g.mines.append(mine)
    g.pilot = Pose(640, mine.y + mine.radius + COCKPIT + outside)
    g.shots.append(Shot(*CORE, 0, 0, 0))
    g.step(Input())
    assert not g.core_hp and mine.active
    if outside:
        assert g.outcome == "won"
    else:
        assert g.outcome == "hit" and g.fatal_source == "mine" and "ring" in g.advice


@pytest.mark.parametrize("difficulty", range(3))
def test_pair_leads_a_moving_recording_and_both_rounds_converge(difficulty: int) -> None:
    moving = prepared(3, difficulty)[0]
    g = Elite((Track([Pose()]), moving), mission=3, difficulty=difficulty)
    g._arrivals.clear()
    advance(g, HZ + HZ // 4)
    left, right = g.units
    impact = left.fire + TRAVEL - 1
    aim = moving.poses[impact - 1][:2]
    assert left.arrive == g.tick and left.fire - left.arrive == (150, 120, 105)[difficulty]
    assert left.aim == right.aim == aim and moving.poses[g.tick - 1][:2] != aim
    assert left.owner == right.owner == 2 and "E2 LOCK" in g.threat
    assert [e.owner for e in g.events if e.kind == "lead"] == [2]
    advance(g, left.fire - 1, Input(dx=1))
    assert left.aim == right.aim == aim and not g.bullets
    g.step(Input())
    assert not g.units and len(g.bullets) == 2
    assert [e.owner for e in g.events if e.kind == "crossfire"] == [2]
    advance(g, impact)
    assert len(g.bullets) == 2
    for shot in g.bullets:
        assert shot.flanker and (shot.x, shot.y) == pytest.approx(aim)


@pytest.mark.parametrize("survivors", [0, 1, 2])
def test_live_lock_freezes_and_only_surviving_interceptors_fire(survivors: int) -> None:
    g = Elite(mission=1)
    g._arrivals.clear()
    advance(g, 2 * HZ)
    assert "PILOT LOCK" in g.threat
    assert all(u.owner == 0 and u.aim == (640, 570) for u in g.units)
    fire = g.units[0].fire
    advance(g, fire - 1, Input(dy=int(survivors == 1)))
    assert all(u.aim == (640, 570) for u in g.units)
    for unit in g.units[survivors:]:
        g.shots.extend(Shot(unit.x, unit.y, 0, 0, 0) for _ in range(unit.hp))
    g.step(Input())
    assert not g.units and len(g.bullets) == survivors
    assert g.stats[0].kills == 2 - survivors
    if survivors == 2:
        while g.outcome == "flying":
            g.step(Input())
        assert g.fatal_source == "flanker" and "Dodge" in g.advice
    else:
        advance(g, fire + TRAVEL)
        assert g.outcome == "flying"
