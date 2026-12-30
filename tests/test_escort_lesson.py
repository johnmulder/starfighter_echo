"""Fly the guided convoy with real pilot controls and instructor recordings."""

import pytest

from echo.convoy import CONVOY, LANES, LIFETIME, Convoy
from echo.escort_lesson import escort_lane, escort_note
from echo.mastery import Rehearsal
from echo.sim import HZ, LIMIT, REWIND, Input


@pytest.mark.parametrize("difficulty", range(3))
def test_follow_lane_prompts_and_take_over_from_the_instructors(difficulty: int) -> None:
    lesson = Rehearsal(CONVOY, difficulty)
    g = lesson.game
    assert isinstance(g, Convoy) and not g.tick and lesson.target == LANES[0]
    assert [track.duration for track in g.echoes] == [32 * HZ, 36 * HZ, 40 * HZ]
    assert all(track.cause == "rewind" for track in g.echoes)
    previous, changed = lesson.target, 0
    notes = set()
    for _ in range(LIMIT // (HZ // 60)):
        # React a quarter second after each lane change. Use Focus to line up
        # over the last 110 pixels, then fire when the guide indicates alignment.
        if lesson.target != previous:
            previous, changed = lesson.target, g.tick
        dx = lesson.target - g.pilot.x
        moving = not lesson.aligned and g.tick >= changed + HZ // 4
        controls = Input(
            dx=(1 if dx > 0 else -1) if moving else 0,
            focus=abs(dx) <= 110,
            fire=lesson.aligned,
        )
        notes.add(escort_note(g))
        for _ in range(HZ // 60):
            lesson.step(controls)
    assert lesson.passed and g.outcome == "won" and g.tick == LIMIT
    assert g.hull == g.max_hull and not g.missed
    assert all(s.kills for s in g.stats)
    assert all(len(text) <= 52 for text in notes)
    assert any("Flying solo" in text for text in notes)


@pytest.mark.parametrize("difficulty", range(3))
def test_trainee_shield_never_protects_kestrel_even_with_auto_fire(difficulty: int) -> None:
    lesson = Rehearsal(CONVOY, difficulty)
    g = lesson.game
    assert isinstance(g, Convoy)
    for _ in range(LIMIT):
        lesson.step(Input(fire=True, focus=True))
        if g.tick == HZ + LIFETIME[difficulty]:
            assert g.last_hit == (g.tick, 0) and g.hull == g.max_hull - 1
            assert "Hull hit from the left" in escort_note(g)
        if lesson.done:
            break
    assert not lesson.passed and g.outcome == "convoy" and not g.hull
    assert "Kestrel lost" in lesson.result
    retry = Rehearsal(CONVOY, difficulty)
    fresh = retry.game
    assert isinstance(fresh, Convoy) and fresh.hull == fresh.max_hull and not fresh.missed
    assert not fresh.tick and escort_lane(fresh) == 0
    for _ in range(REWIND):
        retry.step(Input(rewind=True))
    assert not retry.passed and fresh.outcome == "rewind" and "60 s" in retry.result
