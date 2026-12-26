"""Instructor recordings use the same controls, collision checks and clock as the pilot."""

from .replay import Playback, Replay
from .sim import COPY_LENGTH, HZ, OPEN, RELAYS, REWIND, SEED, SPEED, SYNC, Game, Input, Track

# At full speed, travel from the starting cockpit to the center of a relay.
CROSSING = round((640 - RELAYS[0][0]) * HZ / SPEED)
SAVE = OPEN + 2 * HZ


def _record(
    mission: int,
    difficulty: int,
    wing: int,
    echoes: tuple[Track, ...],
    silent: bool,
    seed: int = SEED,
) -> Game:
    game = Game(echoes, seed, mission=mission, difficulty=difficulty)
    wait = 2 * HZ if mission == 3 else 0
    while game.outcome == "flying":
        t = game.tick
        move = wing if wait <= t < wait + CROSSING else 0
        cut = silent and 0 <= game.copy_age < COPY_LENGTH
        game.step(Input(dx=move, fire=not cut, focus=not move, rewind=t >= SAVE - REWIND))
    return game


def prepared(
    mission: int, difficulty: int, *, silent: bool = False, seed: int = SEED
) -> tuple[Track, ...]:
    """Supply a usable wing, or both independently recorded wings in The Graveyard."""
    left = _record(mission, difficulty, -1, (), silent and mission == 4, seed).track
    if mission == 2:
        return left, _record(mission, difficulty, 1, (left,), False, seed).track
    return (left,)


class Demonstration:
    """Two flights share a seek bar. The second replays the first flight verbatim."""

    def __init__(self, *, paused: bool = False):
        first = _record(0, 1, -1, (), False)
        second = Game((first.track,))
        while second.outcome == "flying":
            t = second.tick
            move = (
                1 if t < CROSSING else -1 if second.opened and t < second.opened + CROSSING else 0
            )
            second.step(Input(dx=move, fire=True, focus=not move))
        # The recording pass is an in-memory replay. Only wins are saved to disk.
        self.recording = Playback(Replay(tuple(first.inputs), (), first.seed))
        self.clear = Playback(Replay.from_game(second))
        self.duration = first.tick + second.tick
        # Stop inside each maneuver so the pilot can inspect the controls.
        self.cues = (
            CROSSING // 2,
            OPEN,
            SAVE - REWIND // 2,
            SAVE + CROSSING // 2,
            SAVE + OPEN + SYNC // 2,
            SAVE + OPEN + SYNC + CROSSING // 2,
            2 * SAVE,
            self.duration,
        )
        self.paused = paused
        self.tick = 0
        self.game = self.recording.game

    def seek(self, tick: int) -> None:
        self.tick = min(max(tick, 0), self.duration)
        if self.tick < SAVE:
            self.game = self.recording.seek(self.tick)
        else:
            self.game = self.clear.seek(self.tick - SAVE)
        if self.tick == self.duration:
            self.paused = True

    def toggle(self) -> None:
        if self.tick == self.duration:
            self.seek(0)
        self.paused = not self.paused

    def next_cue(self) -> None:
        self.paused = True
        self.seek(next((t for t in self.cues if t > self.tick), 0))

    @property
    def caption(self) -> str:
        g = self.game
        if not g.echoes:
            if g.tick < 4 * HZ:
                return "Fire from launch. Line up the white cockpit under the left relay."
            if g.tick < 10 * HZ:
                return "Hold Focus to tighten the spread. Each shot becomes part of this flight."
            if g.tick < OPEN:
                return "Keep firing. Shots already in the air will reach the relay as it opens at 16 s."
            return "Left is lit. Hold Rewind to save this pass as Echo 1."
        if g.outcome == "won":
            return "Core destroyed. One recorded wing and one live wing brought down the carrier."
        if g.tick < 5 * HZ:
            return "The clock reset. Echo 1 repeats the left route. Fly right this time."
        if g.tick < 10 * HZ:
            return "Echoes repeat your movement and shots. They cannot take a hit for you."
        if not g.opened:
            return "Keep both relays lit for half a second. Watch the link fill at 16 s."
        if g.tick < SAVE:
            return "Linked! Release Focus and cross to the center."
        if g.tick < SAVE + 3 * HZ:
            return "Echo 1 fades at its rewind time. The armor stays open."
        return "Hold Focus and fire down the middle to finish the core."
