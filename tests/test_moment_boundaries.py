"""Check the exact ticks that select, change and end a practice goal."""

import pytest

from echo.convoy import Convoy
from echo.moments import diagnose
from echo.sim import CROSS_START, CROSS_X, HZ, LIMIT, OPEN, SYNC, Game, Input, Pose
from tests.test_coaching import wing


@pytest.mark.parametrize("difficulty", range(3))
def test_last_crossing_tick_and_a_valid_crossing_without_a_link(difficulty: int) -> None:
    g = Game((wing("left"),), mission=1, difficulty=difficulty)
    g.outcome = "hit"
    g.tick = g.cross_end - 2
    moment = diagnose(g)
    assert moment and moment.task == "dodge"
    g.tick += 1
    cross = diagnose(g)
    assert cross and cross.task == "cross" and cross.end == g.tick

    g.tick = OPEN + HZ
    g.crossed = True
    link = diagnose(g)
    assert link and link.task == "link" and link.start < OPEN
    b = Game(g.echoes, mission=1, difficulty=difficulty)
    b.tick = CROSS_START - 1
    assert cross.hint(b) == cross.cue
    b.pilot = Pose(CROSS_X, 570)
    assert "left" in cross.hint(b)
    b.tick += 1
    b.pilot = Pose()
    assert "right now" in cross.hint(b)
    b.tick = cross.end - 1
    assert link.evaluate(b) is None and cross.evaluate(b) is None
    b.step(Input())
    assert link.evaluate(b) is False and cross.evaluate(b) is False
    b.crossed = True
    assert link.evaluate(b) is None and cross.evaluate(b) is True
    assert "right switch" in link.hint(b)


def test_graveyard_keeps_a_valid_pair_and_waits_for_the_last_shared_window() -> None:
    left, right = (wing(side) for side in ("left", "right"))
    g = Game((left,), mission=2)
    g.track = right
    g.outcome = "rewind"
    g.tick = OPEN + HZ
    assert diagnose(g) is None
    for side, echo in zip(("left", "right"), (left, right)):
        echo.hits.extend(wing(side, OPEN + 2 * HZ).hits)
    g = Game((left, right), mission=2)
    g.tick = OPEN + HZ
    g.outcome = "hit"
    moment = diagnose(g)
    assert moment and moment.task == "dodge"
    g.tick += 3 * HZ
    link = diagnose(g)
    assert link and link.task == "link"
    assert "turret" in link.hint(g)
    g.turret_hp = 0
    assert "Turret down" in link.hint(g)
    g.sync = SYNC - 1
    assert "Keep firing" in link.hint(g)


def test_final_tick_link_offers_only_an_achievable_earlier_link() -> None:
    g = Game((wing("left", LIMIT - SYNC + 1),))
    g.outcome = "timeout"
    g.tick = g.opened = LIMIT
    # This track's first possible link is the final tick itself.
    assert diagnose(g) is None
    g.echoes = (*g.echoes, wing("left"))
    link = diagnose(g)
    assert link and link.task == "link" and link.start < link.at < link.end < LIMIT
    g.opened = LIMIT - 5 * HZ
    core = diagnose(g)
    assert core and core.task == "core" and core.start == g.opened
    assert core.hint(g) == core.cue
    g.turret_hp = 0
    assert str(g.core_hp) in core.hint(g)
    assert core.evaluate(g) is False
    g.core_hp -= 1
    assert core.evaluate(g) is True
    g.outcome = "hit"
    assert core.evaluate(g) is False


@pytest.mark.parametrize(
    ("source", "cue"), [("collision", "hull"), ("barrage", "dashed lanes"), ("flanker", "lock")]
)
def test_short_flight_and_last_instant_dodge(source: str, cue: str) -> None:
    g = Game()
    g.fatal_source = source
    g.outcome = "hit"
    g.tick = HZ
    early = diagnose(g)
    assert early and early.start == 0 and cue in early.cue
    g.tick = LIMIT - 1
    late = diagnose(g)
    assert late and late.end == LIMIT
    g.outcome = "flying"
    assert late.evaluate(g) is None
    g.outcome = "won"
    assert late.evaluate(g) is True and diagnose(g) is None


def test_manual_exit_is_distinct_from_damage_or_an_empty_recording() -> None:
    g = Convoy()
    assert diagnose(g) is None
    g.tick = 5 * HZ
    g.outcome = "rewind"
    assert diagnose(g) is None
    g.outcome = "hit"
    dodge = diagnose(g)
    assert dodge and dodge.task == "dodge"
    pilot = Game()
    pilot.outcome = "rewind"
    pilot.tick = HZ
    early = diagnose(pilot)
    assert early and early.start == 0 and early.task == "wing"
    pilot.tick = 20 * HZ
    pilot.opened = OPEN + SYNC
    assert diagnose(pilot) is None
