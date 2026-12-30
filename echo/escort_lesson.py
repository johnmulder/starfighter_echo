"""Fly three escort recordings, then hand Kestrel's defense to the trainee."""

from functools import lru_cache

from .convoy import LANES, SIDES, Convoy
from .sim import HZ, REWIND, Input, Track

# Each instructor flies with the earlier recordings. Leave the first left
# raider and the center at 17 s to the pilot, then stagger the three fades.
_INSTRUCTORS = (
    (32, ((0, 1), (7, 2), (13.25, 0), (21.25, 2), (23.5, 0))),
    (36, ((0, 2), (23, 1), (27, 2))),
    (40, ((0, 2), (27, 1), (31, 0))),
)
_PILOT = (
    (0, 0),
    (14, 1),
    (37.5, 2),
    (39.5, 1),
    (41.5, 2),
    (43.5, 0),
    (46.5, 1),
    (49, 2),
    (51.5, 0),
    (55, 1),
)


def _lane(turns: tuple[tuple[float, int], ...], tick: int) -> int:
    return next(lane for at, lane in reversed(turns) if at * HZ <= tick)


@lru_cache(maxsize=1)
def _recordings(difficulty: int) -> tuple[Track, ...]:
    """Reuse the instructor tracks on retries. Each pass uses ordinary combat rules."""
    echoes: tuple[Track, ...] = ()
    for fade, turns in _INSTRUCTORS:
        g = Convoy(echoes, difficulty=difficulty)
        while g.outcome == "flying":
            distance = LANES[_lane(turns, g.tick)] - g.pilot.x
            dx = 0 if abs(distance) < 1 else (1 if distance > 0 else -1)
            # Dodge the Ace tracker vertically to keep the firing lane.
            dy = -1 if g.flank_danger and g.pilot.y > 465 else 0
            if not g.flank_danger and g.pilot.y < 569:
                dy = 1
            g.step(Input(dx, dy, fire=True, focus=not dx, rewind=g.tick >= fade * HZ - REWIND))
        echoes = (*echoes, g.track)
    return echoes


def prepared_escort(difficulty: int) -> Convoy:
    return Convoy(_recordings(difficulty), difficulty=difficulty)


def escort_lane(g: Convoy) -> int:
    return _lane(_PILOT, g.tick)


def escort_note(g: Convoy) -> str:
    if g.last_hit and g.tick - g.last_hit[0] < HZ:
        return f"Hull hit from the {SIDES[g.last_hit[1]].lower()}. Fire before the dive."
    if g.tick < 6 * HZ:
        return "Your shield protects you. Kestrel can still be hit."
    if g.tick < 14 * HZ:
        return "Cover left until 14 s, then move to center."
    if g.tick < 25 * HZ:
        return "Hold center. Your echoes cover the sides."
    if g.tick < g.echoes[0].duration:
        return "Three lanes at 29 s. Keep firing down the middle."
    if g.tick < g.echoes[1].duration:
        return "First echo gone. Hold center until 37.5 s."
    for at, lane in _PILOT:
        if at * HZ > g.tick:
            status = "Last echo fading." if g.tick < g.echoes[-1].duration else "Flying solo."
            return f"{status} Take {SIDES[lane].lower()} at {at:g} s."
    return "Final raid at 56 s. Guard center until docking."
