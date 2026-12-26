"""Check the new wing guns against the paths and deadlines shown to the pilot."""

import pytest

from echo.sim import CORE, CORE_HP, HZ, LIMIT, OPEN, SYNC, Game, Input, Pose, Shot


def linked(mission: int, difficulty: int = 1, *, classic: bool = False) -> Game:
    g = Game(mission=mission, difficulty=difficulty, classic=classic)
    g.tick = OPEN + SYNC - 1
    g.opened = g.tick
    g.turret_hp = 0
    g._arrivals.clear()  # Isolate reinforcements and attacks triggered by the link.
    return g


@pytest.mark.parametrize("mission", range(5))
@pytest.mark.parametrize("difficulty", range(3))
def test_each_path_warns_for_the_full_windup_and_fires_as_marked(
    mission: int, difficulty: int
) -> None:
    g = linked(mission, difficulty)
    g.invulnerable = LIMIT
    windup = (150, 120, 105)[difficulty]
    launch_ticks = set()
    traces: dict[tuple[int, int, int], int] = {}
    # Stop just before the second cycle. Include the staggered waves and double pulse.
    for _ in range((390 if mission == 3 else 180) + (5 - difficulty) * HZ - 1):
        g.step(Input())
        for path in g.barrage:
            assert path.charge == pytest.approx(1 - path.remaining / windup)
            key = g.tick + path.remaining, round(path.muzzle[0]), round(path.end[0])
            traces[key] = traces.get(key, 0) + 1
        for b in g.bullets:
            if b.barrage and b.y <= 208 + b.vy / HZ:
                x = b.x - b.vx / HZ
                end = b.x + (720 - b.y) * b.vx / b.vy
                assert traces.pop((g.tick, round(x), round(end))) == windup
                assert any(e.kind == "bullet" for e in g.events)
                launch_ticks.add(g.tick)
    assert not traces
    assert len(launch_ticks) == (1, 2, 1, 1, 4)[mission]


@pytest.mark.parametrize("mission", range(5))
def test_a_marked_lane_is_lethal_and_the_center_is_open(mission: int) -> None:
    marked, gap = linked(mission), linked(mission)
    for _ in range(7 * HZ):
        marked.step(Input())
        gap.step(Input())
        if marked.barrage and marked.barrage[0].charge == 0:
            path = marked.barrage[0]
            x, y = path.muzzle
            marked.pilot = Pose(x + (path.end[0] - x) * (570 - y) / (path.end[1] - y), 570)
    assert marked.outcome == "hit" and marked.fatal_source == "barrage"
    assert gap.outcome == "flying" and not gap.shields


def test_final_core_hit_cancels_pending_volley_but_existing_rounds_still_hit() -> None:
    for danger in (False, True):
        g = linked(0)
        for _ in range(180 + HZ - 1):
            g.step(Input())
        assert g.barrage[0].remaining == 1
        g.core_hp = 1
        g.shots.append(Shot(*CORE, 0, 0, 0))
        if danger:
            g.bullets.append(Shot(g.pilot.x, g.pilot.y, 0, 0, -1, barrage=True))
        g.step(Input())
        assert not g.barrage and not any(e.kind == "bullet" for e in g.events)
        assert g.outcome == ("hit" if danger else "won")


def test_node_suppresses_the_second_hunter_pair_and_classic_skips_both() -> None:
    intact, sabotaged, old = linked(3), linked(3), linked(3, classic=True)
    sabotaged.node_down = True
    for _ in range(4 * HZ):
        for g in (intact, sabotaged, old):
            g.step(Input())
    assert len(intact.fighters) == 4 and len(sabotaged.fighters) == 2
    assert intact.barrage and sabotaged.barrage
    assert not old.fighters and not old.barrage and not old.bullets


@pytest.mark.parametrize("mission", range(5))
def test_breach_tightens_the_next_volley_without_retargeting_an_active_warning(
    mission: int,
) -> None:
    g = linked(mission)
    g.invulnerable = LIMIT
    g.core_hp = CORE_HP // 2 + 1
    for _ in range(390 if mission == 3 else 180):
        g.step(Input())
    start = g.tick
    original = g.barrage[0]
    g.shots.append(Shot(*CORE, 0, 0, 0))
    g.step(Input())
    assert g.breached == g.tick and any(e.kind == "breach" for e in g.events)
    while g.tick < start + HZ:
        assert g.barrage[0].end == original.end
        g.step(Input())
    while g.tick < start + 4 * HZ:
        g.step(Input())
    tighter = g.barrage[0]
    assert tighter.muzzle == original.muzzle
    assert original.x_at(570) < tighter.x_at(570) < CORE[0]
    for _ in range(HZ):
        g.step(Input())
    shot = next(b for b in g.bullets if b.barrage and b.x < 640 and b.y < 212)
    assert shot.x + (570 - shot.y) * shot.vx / shot.vy == pytest.approx(tighter.x_at(570))
