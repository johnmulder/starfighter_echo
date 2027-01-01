"""Replay recorded inputs and echo tracks for review and practice."""

import gzip
import json
import zlib
from collections.abc import Iterator
from copy import deepcopy
from dataclasses import dataclass, replace
from itertools import pairwise
from pathlib import Path
from shutil import copyfile
from typing import Any

from .convoy import CONVOY, Convoy
from .elite import Elite
from .sim import CADENCE, HZ, LIMIT, MISSION_IDS, OPEN, SEED, Game, Input, Launch, Pose, Track
from .survival import SectorStart, Survival
from .trials import TRIAL_BASE, TRIALS, Trial

MAX_BYTES = 8 * 1024 * 1024
RULES = 3
MISSIONS = {
    f"{key.removesuffix('-1')}-{v}": (mission, v, False)
    for v in range(1, RULES + 1)
    for mission, key in enumerate(MISSION_IDS)
}
for i, key in enumerate(MISSION_IDS):
    MISSIONS[f"elite-{key.removesuffix('-1')}-3"] = (i, 3, True)
MISSIONS["convoy-3"] = (CONVOY, 3, False)
for i in range(len(TRIALS)):
    MISSIONS[f"trial-{i + 1:02}-3"] = (TRIAL_BASE + i, 3, False)
_IDS = {key: name for name, key in MISSIONS.items()}


@dataclass(frozen=True)
class Replay:
    inputs: tuple[Input, ...]
    echoes: tuple[Track, ...]
    seed: int
    mission: int = 0
    difficulty: int = 1
    version: int = RULES
    outcome: str = "won"
    sector: SectorStart | None = None
    # Derived from combat on capture and load. Never trust a score from disk.
    hull: int = 0
    elite: bool = False
    # Narrative provenance only. The answer changes neither inputs nor rank.
    after_nine: bool = False

    @property
    def legacy(self) -> bool:
        return self.version != RULES

    @classmethod
    def from_game(cls, game: Game) -> "Replay":
        if game.outcome != "won":
            raise ValueError("only clears can be saved")
        return cls.capture(game)

    @classmethod
    def capture(cls, game: Game) -> "Replay":
        """Capture a finished flight or Survival sector in memory."""
        if game.outcome == "flying":
            raise ValueError("the flight is still in progress")
        version = 1 if game.legacy else 2 if game.classic else RULES
        return cls(
            tuple(game.inputs),
            game.echoes,
            game.seed,
            game.mission,
            game.difficulty,
            version,
            game.outcome,
            game.start if isinstance(game, Survival) else None,
            game.hull if isinstance(game, Convoy) else 0,
            elite=isinstance(game, Elite),
        )

    def _start(self) -> Game:
        if self.sector is not None:
            return Survival.from_start(self.difficulty, self.echoes, self.sector)
        if self.mission == CONVOY:
            return Convoy(self.echoes, seed=self.seed, difficulty=self.difficulty)
        if self.mission >= TRIAL_BASE:
            return Trial(self.mission - TRIAL_BASE, self.echoes)
        if self.elite:
            return Elite(self.echoes, self.seed, mission=self.mission, difficulty=self.difficulty)
        return Game(
            self.echoes,
            self.seed,
            mission=self.mission,
            difficulty=self.difficulty,
            # Only these v1 encounters predate the crossing, node and flanker rules.
            legacy=self.version == 1 and (self.mission in (1, 3) or self.difficulty == 2),
            classic=self.legacy,
        )

    @property
    def duration(self) -> int:
        return len(self.inputs)

    @property
    def rank(self) -> tuple[int, int]:
        return (-self.hull if self.mission == CONVOY else self.duration), len(self.echoes)

    def save(self, path: Path, *, previous: "Replay | None" = None) -> None:
        if self.outcome != "won" or self.sector is not None:
            raise ValueError("only clears can be saved")
        data = {
            "mission": _IDS[self.mission, self.version, self.elite],
            "difficulty": self.difficulty,
            "seed": self.seed,
            "inputs": self.inputs,
            "echoes": [
                {"poses": t.poses, "volleys": t.volleys, "hits": t.hits, "cause": t.cause}
                for t in self.echoes
            ],
        }
        if self.after_nine:
            data["after_nine"] = True
        path.parent.mkdir(parents=True, exist_ok=True)
        pending = path.with_suffix(".tmp")
        with gzip.open(pending, "wt", compresslevel=3, encoding="utf-8") as out:
            json.dump(data, out, separators=(",", ":"))
        if previous and previous.legacy and path.is_file():
            backup = path.with_suffix(f".v{previous.version}.gz")
            temp = backup.with_suffix(".tmp")
            copyfile(path, temp)
            temp.replace(backup)
        pending.replace(path)

    @classmethod
    def load(cls, path: Path) -> "Replay | None":
        result = cls.load_clear(path)
        return result[0] if result else None

    @classmethod
    def load_clear(cls, path: Path) -> "tuple[Replay, Game] | None":
        """Return a validated clear and its final game state."""
        try:
            with gzip.open(path, "rb") as source:
                raw = source.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                return None
            data = json.loads(raw)
            mission, version, elite = MISSIONS[data["mission"]]
            convoy = mission == CONVOY
            # Split Gate saves from before the campaign used today's Arcade rules.
            difficulty = (
                data.get("difficulty", 1) if version == 1 and mission == 0 else data["difficulty"]
            )
            if type(difficulty) is not int or difficulty not in range(3):
                return None
            if mission >= TRIAL_BASE:
                spec = TRIALS[mission - TRIAL_BASE]
                if (
                    difficulty != 1
                    or data["seed"] != SEED
                    or not 1 <= len(data["inputs"]) <= spec.limit
                    or len(data["echoes"]) > spec.slots
                ):
                    return None
            elif (
                not OPEN < len(data["inputs"]) <= LIMIT
                or (convoy and len(data["inputs"]) != LIMIT)
                or not (0 if convoy else 1) <= len(data["echoes"]) <= 3
            ):
                return None
            inputs = tuple(Input(*row) for row in data["inputs"])
            for c in inputs:
                if c.dx not in (-1, 0, 1) or c.dy not in (-1, 0, 1):
                    return None
                if not all(isinstance(v, bool) for v in c[2:]):
                    return None
            tracks = tuple(_read_track(item, mission) for item in data["echoes"])
            # An absent or malformed story tag leaves a playable clear intact.
            after_nine = (
                mission == 3
                and not elite
                and version == RULES
                and data["seed"] == SEED
                and data.get("after_nine") is True
            )
            replay = cls(
                inputs,
                tracks,
                int(data["seed"]),
                mission,
                difficulty,
                version,
                elite=elite,
                after_nine=after_nine,
            )
            # Check the outcome before allowing an imported recording into attract mode.
            game = replay._start()
            for controls in inputs:
                game.step(controls)
            if game.outcome != "won" or game.tick != replay.duration:
                return None
            if isinstance(game, Convoy):
                replay = replace(replay, hull=game.hull)
            return replay, game
        except (
            OSError,
            EOFError,
            zlib.error,
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            RecursionError,
            OverflowError,
        ):
            return None


def _read_track(data: dict[str, Any], mission: int) -> Track:
    if not 1 <= len(data["poses"]) <= LIMIT:
        raise ValueError("bad duration")
    cause = data.get("cause", "")
    convoy = mission == CONVOY
    causes: tuple[str, ...] = ("", "hit", "beam", "strike", "rewind", "timeout")
    if convoy:
        causes = ("hit", "rewind", "convoy")
    elif mission >= TRIAL_BASE:
        causes = ("hit", "rewind", "timeout")
        spec = TRIALS[mission - TRIAL_BASE]
        if len(data["poses"]) > spec.limit or data["hits"]:
            raise ValueError("invalid trial recording")
        ticks = sorted(map(int, data["volleys"]))
        if (spec.ammo and len(ticks) > spec.ammo) or any(
            b - a < CADENCE for a, b in pairwise(ticks)
        ):
            raise ValueError("invalid trial fire rate or ammunition")
    if cause not in causes:
        raise ValueError("invalid recording outcome")
    track = Track(cause=cause)
    for x, y, bank, focus in data["poses"]:
        if not (32 <= x <= 1248 and 305 <= y <= 640 and -1 <= bank <= 1):
            raise ValueError("invalid position")
        track.poses.append(Pose(x, y, bank, bool(focus)))
    for when, shots in data["volleys"].items():
        tick = int(when)
        if not 1 <= tick <= track.duration or len(shots) != 3:
            raise ValueError("invalid volley")
        volley = tuple(Launch(*s) for s in shots)
        for shot in volley:
            if not (
                0 <= shot.x <= 1280
                and 0 <= shot.y <= 720
                and -150 <= shot.vx <= 150
                and -1000 <= shot.vy <= -900
            ):
                raise ValueError("invalid tracer")
        track.volleys[tick] = volley
    kinds = ("kill",) if convoy else ("left", "right", "core", "turret", "kill")
    for tick, kind in data["hits"]:
        if not (1 <= tick <= track.duration and kind in kinds):
            raise ValueError("invalid hit")
        track.hits.append((int(tick), kind))
    return track


def _copy_track(track: Track) -> Track:
    # The records inside these containers are immutable. Keep projected relay windows too.
    return deepcopy(
        track,
        {
            id(track.poses): track.poses.copy(),
            id(track.volleys): track.volleys.copy(),
            id(track.hits): track.hits.copy(),
        },
    )


def _snapshot(game: Game) -> Game:
    # The replay's checkpoints all read the same fixed echoes.
    return deepcopy(
        game,
        {
            id(game.echoes): game.echoes,
            id(game.inputs): game.inputs.copy(),
            id(game.track): _copy_track(game.track),
        },
    )


class Playback:
    def __init__(self, replay: Replay):
        self.replay = replay
        self.game = replay._start()
        self._checkpoints: dict[int, Game] = {}

    def _step(self, game: Game, controls: Input) -> None:
        game.step(controls)
        if game.tick % HZ == 0 and game.tick not in self._checkpoints:
            self._checkpoints[game.tick] = _snapshot(game)

    def frames(self) -> Iterator[Game]:
        """Build checkpoints while yielding each tick without moving the cursor."""
        game = self.replay._start()
        for controls in self.replay.inputs:
            self._step(game, controls)
            yield game

    def fork(self) -> Game:
        """Copy the current state, stepping back one tick if the flight ended."""
        if self.game.outcome == "flying":
            branch = _snapshot(self.game)
        else:
            terminal = self.game
            # Seeking backwards restores a fresh board, leaving the terminal frame intact.
            branch = self.seek(terminal.tick - 1)
            self.game = terminal
        branch.echoes = tuple(_copy_track(track) for track in branch.echoes)
        return branch

    def seek(self, tick: int) -> Game:
        """Seek using one-second checkpoints built on demand."""
        tick = min(self.replay.duration, max(0, tick))
        base = tick - tick % HZ
        if self.game.tick > tick or (self.game.tick < base and base in self._checkpoints):
            if base:
                self.game = _snapshot(self._checkpoints[base])
            else:
                self.game = self.replay._start()
        for index in range(self.game.tick, tick):
            self._step(self.game, self.replay.inputs[index])
        return self.game
