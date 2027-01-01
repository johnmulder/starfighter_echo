"""Cut Blackout's two viewpoints on the winning flight's simulation clock."""

from dataclasses import dataclass
from functools import cache

from .sim import BLACKOUT_PULSES, CROSS_START, CROSS_X, HZ, OPEN, SEED, SYNC, Game, Input, Pose
from .training import CROSSING, prepared

SIGNAL = tuple((start / HZ, length / HZ) for start, length in BLACKOUT_PULSES)
# Leave space for the hand on the lamp, the open mic and the windows.
AT_LAMP = 9.35
AFTER_LINK = 2.68
REVEAL = 2.12


def times(opened: int = OPEN + SYNC - 1) -> tuple[float, ...]:
    # Keep the whole maneuver, but spend at most two seconds waiting after
    # the relays appear. The final cut skips from contact to after the fight.
    contact = min(opened / HZ, OPEN / HZ + 2)
    return (
        0.0,
        3.04,
        4.35,
        5.78,
        SIGNAL[0][0],
        contact,
        contact + 3.62,
        contact + 6.88,
        contact + 10.45,
        contact + 14.10,
    )


def crossing_tick(flight: Game) -> int | None:
    """First accepted rightward crossing, shared by the film and Mara's watch."""
    poses = flight.track.poses
    return next(
        (
            tick
            for tick in range(CROSS_START, min(flight.cross_end, len(poses) + 1))
            if poses[tick - 2].x < CROSS_X <= poses[tick - 1].x
        ),
        None,
    )


def usable(flight: Game | None) -> bool:
    """Only a campaign victory with a recorded rightward crossing can stand in for Kit."""
    return (
        type(flight) is Game
        and flight.mission == 1
        and flight.seed == SEED
        and flight.outcome == "won"
        and not flight.legacy
        and flight.crossed
        and flight.opened is not None
        and OPEN + SYNC - 1 <= flight.opened <= flight.track.duration
        and bool(flight.echoes)
        and crossing_tick(flight) is not None
    )


@dataclass(frozen=True)
class Crossing:
    paths: tuple[tuple[Pose, ...], ...]
    crossed: int
    cross_end: int
    opened: int
    example: bool

    @classmethod
    def from_game(cls, flight: Game, *, example: bool = False) -> "Crossing":
        tick = crossing_tick(flight)
        assert tick is not None and flight.opened is not None
        paths = tuple(tuple(track.poses) for track in (flight.track, *flight.echoes))
        return cls(paths, tick, flight.cross_end, flight.opened, example)

    def tick_at(self, seconds: float) -> int:
        """Jump only across a long wait. The last two seconds run at flight speed."""
        tick = int(seconds * HZ + 1e-8)
        if tick >= OPEN:
            tick += max(0, self.opened - OPEN - 2 * HZ)
        return min(tick, len(self.paths[0]))

    def lit(self, tick: int) -> bool:
        # The long flash ends with this difficulty's actual crossing window.
        return any(start <= tick < start + length for start, length in BLACKOUT_PULSES[:2]) or (
            CROSS_START <= tick < self.cross_end
        )


@cache
def demonstration() -> Crossing:
    """Older saves may predate the crossing. Fly a labeled example with real controls."""
    game = Game(prepared(1, 1), mission=1)
    while game.outcome == "flying":
        t = game.tick
        dx = 1 if CROSS_START <= t < CROSS_START + CROSSING else 0
        if game.opened and t < game.opened + CROSSING:
            dx = -1
        game.step(Input(dx=dx, fire=True, focus=not dx))
    assert usable(game)
    return Crossing.from_game(game, example=True)
