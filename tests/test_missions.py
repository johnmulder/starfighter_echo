"""Campaign routes use only controls the pilot can press on the keyboard."""

import gzip
import json
from pathlib import Path

import pytest

from echo.campaign import plan_hint
from echo.dialogue import SCRIPT
from echo.radio import Radio
from echo.replay import Playback, Replay
from echo.sim import (
    CADENCE,
    CORE,
    HUNTER_START,
    HUNTER_WINDUP,
    HZ,
    OPEN,
    RELAY_HOLD,
    RELAYS,
    REWIND,
    SHIELD_GRACE,
    SYNC,
    Game,
    Input,
    Pose,
    Shot,
    Track,
    paired_relays,
    sustained_relay,
)


def campaign_inputs(mission: int, flight: int, tick: int) -> Input:
    """Zero-based flights. Hold fire, moving at full speed only while changing lanes."""
    recording = flight == 0 or (mission == 2 and flight == 1)
    side = (-1, 1, 0)[flight]
    start, back = 0, 2020
    if mission == 3:
        # Draw the trackers toward the middle, then out to the right before the final cut.
        start, back = 2 * HZ, 19 * HZ
    elif mission == 4 and not recording:
        # Let the reflection fire into an empty right lane twice before crossing over.
        start = 14 * HZ
    dx = side if start <= tick < start + 125 else 0
    if not recording and back <= tick < back + 125:
        dx = -side
    return Input(dx=dx, fire=True, focus=not dx, rewind=recording and tick >= 18 * HZ - REWIND)


def campaign_clear(mission: int, difficulty: int = 1) -> Game:
    echoes: list[Track] = []
    for flight in range(3 if mission == 2 else 2):
        game = Game(echoes, mission=mission, difficulty=difficulty)
        while game.outcome == "flying":
            game.step(campaign_inputs(mission, flight, game.tick))
        if game.outcome == "won":
            return game
        assert game.outcome == "rewind" and sustained_relay(game.track)
        echoes.append(game.track)
    raise AssertionError("No clear on the final flight")


@pytest.mark.parametrize("mission", range(5))
@pytest.mark.parametrize("difficulty", range(3))
def test_campaign_clear_and_scrub(tmp_path: Path, mission: int, difficulty: int) -> None:
    game = campaign_clear(mission, difficulty)
    assert game.opened and game.core_hp == 0
    assert len(game.echoes) == (2 if mission == 2 else 1)
    path = tmp_path / "clear.gz"
    Replay.from_game(game).save(path)
    replay = Replay.load(path)
    assert replay and (replay.mission, replay.difficulty) == (mission, difficulty)
    player = Playback(replay)
    end = player.seek(replay.duration)
    assert end.outcome == "won" and end.track == game.track
    player.seek(4 * HZ + 10)
    assert player.game.mission == mission and player.game.difficulty == difficulty
    if mission == 4:
        assert player.game.reflections and any(s.owner < -1 for s in player.game.bullets)
    player.seek(0)
    assert player.seek(replay.duration).stats == game.stats


def test_legacy_replay_and_invalid_difficulty(tmp_path: Path) -> None:
    path = Path("echo/assets/story/approach.gz")
    old = Replay.load(path)
    assert old and old.mission == 0 and old.difficulty == 1
    data = json.loads(gzip.decompress(path.read_bytes()))
    for invalid in (-1, 3, False, "1"):
        data["difficulty"] = invalid
        bad = tmp_path / "invalid.gz"
        bad.write_bytes(gzip.compress(json.dumps(data).encode()))
        assert Replay.load(bad) is None


def test_blackout_needs_the_recording_on_the_left() -> None:
    game = Game([Track()], mission=1)
    game.tick = 4 * HZ - 1
    assert not game.jammed
    game.step(Input())
    assert game.jammed
    game.tick = OPEN - 1
    for left, right in ((0, 1), (1, 0)):
        for _ in range(SYNC):
            game.shots = [Shot(*RELAYS[0], 0, 0, left), Shot(*RELAYS[1], 0, 0, right)]
            game.step(Input())
        if not left:
            assert game.jammed and not game.sync and not any(game.lit)
            assert sustained_relay(game.track) == (OPEN, "left")
    assert game.opened and not game.jammed


def test_graveyard_needs_two_distinct_echoes_and_live_fire_down_the_middle() -> None:
    game = Game([Track(), Track()], mission=2)
    game.tick = OPEN - 1
    game.turret_hp = 0
    for left, right, center in ((1, 0, 0), (1, 1, 0), (1, 2, 2), (1, 2, 0)):
        for _ in range(SYNC):
            game.shots = [
                Shot(*RELAYS[0], 0, 0, left),
                Shot(*RELAYS[1], 0, 0, right),
                Shot(*CORE, 0, 0, center),
            ]
            game.step(Input())
        assert bool(game.opened) == (right == 2 and center == 0)


@pytest.mark.parametrize("x", [240, 640, 980])
def test_hunter_marks_the_recorded_location_then_keeps_its_target(x: int) -> None:
    echo = Track(poses=[Pose(x, 570)] * HUNTER_START)
    game = Game([echo], mission=3)
    game.tick = HUNTER_START - 1
    game.step(Input())
    assert game.hunter and game.hunter.x == x and not game.hunter.active
    for _ in range(HUNTER_WINDUP - 1):
        game.step(Input())
    assert game.outcome == "flying" and not game.hunter.active
    game.step(Input())
    assert game.hunter.active and (game.outcome == "strike") == (x == 640)


def test_last_light_only_reflects_recorded_fire() -> None:
    source = Game()
    for _ in range(4 * HZ):
        source.step(Input(fire=True, focus=True))
    source.step(Input(fire=True, focus=True))
    tick = source.tick
    assert tick in source.track.volleys
    silent = Track(poses=source.track.poses)
    game = Game([silent, source.track], mission=4)
    game.tick = tick - 2
    game.step(Input())
    game.step(Input())
    assert len(game.reflections) == 2
    assert [s.owner for s in game.bullets] == [-3] * 3
    assert [e.owner for e in game.events if e.kind == "mirror"] == [2]
    game.step(Input())
    assert not game.reflections and game.bullets


def test_story_absorbs_two_hits_with_grace_and_resets_only_at_launch() -> None:
    game = Game(difficulty=0)
    game.bullets = [Shot(640, 570, 0, 0, -1)] * 3
    game.step(Input())
    assert game.shields == 1 and game.invulnerable == SHIELD_GRACE
    assert [e.kind for e in game.events] == ["shield"]
    for _ in range(SHIELD_GRACE):
        game.step(Input())
    assert not game.shields and game.outcome == "flying"
    for _ in range(SHIELD_GRACE):
        game.step(Input())
    assert game.outcome == "hit"
    assert Game([game.track], difficulty=0).shields == 2


def test_graveyard_advice_requires_a_full_overlap() -> None:
    def recording(start: int, wing: str) -> Track:
        return Track(hits=[(start + CADENCE * i, wing) for i in range(6)])

    left = recording(OPEN, "left")
    latest = OPEN + 5 * CADENCE + RELAY_HOLD - SYNC
    right = recording(latest + 1, "right")
    missed = Game([left, right], mission=2)
    assert paired_relays(missed.echoes) is None
    assert "RIGHT" in plan_hint(missed)
    radio = Radio()
    radio.launch(missed)
    assert not radio.message(missed)
    linked = Game([left, recording(latest, "right")], mission=2)
    assert paired_relays(linked.echoes) == latest
    assert "center" in plan_hint(linked)
    radio.launch(linked)
    assert radio.message(linked) == SCRIPT["kit_middle"]


@pytest.mark.parametrize(
    ("mission", "calls"),
    [(1, ("kit_blind", "mara_back")), (3, ("kit_mark",)), (4, ("kit_copies",))],
)
def test_campaign_calls_match_live_hazards(mission: int, calls: tuple[str, ...]) -> None:
    clear = campaign_clear(mission)
    game = Game(clear.echoes, mission=mission)
    radio = Radio()
    radio.launch(game)
    heard = []
    for controls in clear.inputs:
        game.step(controls)
        radio.step(game)
        line = radio.message(game)
        if line and line not in heard:
            heard.append(line)
        if game.jammed:
            assert not line or line[0] == "KIT"
    assert heard[: len(calls)] == [SCRIPT[key] for key in calls]
