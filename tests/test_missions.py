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
    COPY_LENGTH,
    CORE,
    CROSS_START,
    CROSS_X,
    HUNTER_START,
    HUNTER_WINDUP,
    HZ,
    NODE,
    NODE_LOCK,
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
    paired_window,
    sustained_relay,
)


def campaign_inputs(
    mission: int, flight: int, tick: int, difficulty: int = 1, *, silent: bool = False
) -> Input:
    """Return inputs for a zero-based flight. Silent recordings withhold fire during scans."""
    recording = flight == 0 or (mission == 2 and flight == 1)
    side = (-1, 1, 0)[flight]
    start, back = 0, 2020
    if mission == 1 and not recording:
        start = CROSS_START
    elif mission == 3:
        # Draw the trackers toward the middle, then out to the right before the final cut.
        start, back = 2 * HZ, 19 * HZ
    elif mission == 4 and not recording and not silent:
        # Let the reflection fire into an empty right lane twice before crossing over.
        start = 14 * HZ
    dx = side if start <= tick < start + 125 else 0
    if not recording and back <= tick < back + 125:
        dx = -side
    # On Ace a flanking pair locks onto the pilot's position after the link.
    # The conventional Fracture route already clears their lock while crossing.
    dy = -1 if difficulty == 2 and mission != 3 and 19.5 * HZ <= tick < 19.75 * HZ else 0
    cut = mission == 4 and silent and recording and 0 <= tick % (8 * HZ) - 4 * HZ < COPY_LENGTH
    return Input(
        dx=dx,
        dy=dy,
        fire=not cut,
        focus=not (dx or dy),
        rewind=recording and tick >= 18 * HZ - REWIND,
    )


def campaign_clear(mission: int, difficulty: int = 1, *, silent: bool = False) -> Game:
    echoes: list[Track] = []
    for flight in range(3 if mission == 2 else 2):
        game = Game(echoes, mission=mission, difficulty=difficulty)
        while game.outcome == "flying":
            game.step(campaign_inputs(mission, flight, game.tick, difficulty, silent=silent))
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
    game.tick = CROSS_START - 1
    game.pilot = Pose(CROSS_X - 1, 570)
    game.step(Input(dx=1))
    assert game.crossed and any(e.kind == "cross" for e in game.events)
    game.tick = OPEN - 1
    for left, right in ((0, 1), (1, 0)):
        for _ in range(SYNC):
            game.shots = [Shot(*RELAYS[0], 0, 0, left), Shot(*RELAYS[1], 0, 0, right)]
            game.step(Input())
        if not left:
            assert game.jammed and not game.sync and not any(game.lit)
            assert sustained_relay(game.track) == (OPEN, "left")
    assert game.opened and not game.jammed


@pytest.mark.parametrize("difficulty", range(3))
def test_blackout_needs_a_live_rightward_crossing_on_the_long_flash(difficulty: int) -> None:
    game = Game(mission=1, difficulty=difficulty)
    for tick, expected in (
        (CROSS_START - 1, False),
        (CROSS_START, True),
        (game.cross_end - 1, True),
        (game.cross_end, False),
    ):
        attempt = Game(mission=1, difficulty=difficulty)
        attempt.tick = tick - 1
        attempt.pilot = Pose(CROSS_X - 1, 570)
        attempt.step(Input(dx=1))
        assert attempt.crossed == expected
    clear = campaign_clear(1, difficulty)
    assert clear.crossed
    early = Game(clear.echoes, mission=1, difficulty=difficulty)
    for tick in range(17 * HZ):
        early.step(campaign_inputs(0, 1, tick, difficulty))
    assert early.stats[0].right and not early.crossed and early.jammed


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


@pytest.mark.parametrize("bait", [True, False])
def test_optional_node_hit_removes_tracker_wave_but_both_routes_work(bait: bool) -> None:
    first = Game(mission=3)
    while first.outcome == "flying":
        tick = first.tick
        c = campaign_inputs(3, 0, tick)
        if not bait and NODE_LOCK - 30 <= tick < NODE_LOCK + 30:
            c = c._replace(dx=1 if tick < NODE_LOCK else -1, focus=False)
        first.step(c)
    assert first.outcome == "rewind"
    game = Game([first.track], mission=3)
    while game.outcome == "flying":
        game.step(campaign_inputs(3, 1, game.tick))
        if game.tick == NODE_LOCK + HUNTER_WINDUP:
            assert game.node_down == bait
            assert any(e.kind == "node" and (e.x, e.y) == NODE for e in game.events) == bait
        if game.tick == 18 * HZ:
            assert any(f.kind == "tracker" and f.age == 1 for f in game.fighters) != bait
    assert game.outcome == "won"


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


@pytest.mark.parametrize("difficulty", range(3))
def test_last_light_withholding_two_windows_allows_an_early_crossing(difficulty: int) -> None:
    clear = campaign_clear(4, difficulty, silent=True)
    assert clear.silent_copy and clear.inputs[0].dx == 1
    replay = Game(clear.echoes, mission=4, difficulty=difficulty)
    for controls in clear.inputs:
        replay.step(controls)
        assert not replay.mirror_lanes
        assert not any(e.kind == "mirror" for e in replay.events)


def test_last_light_forecasts_actual_paths_and_tracks_incoming_rounds() -> None:
    late = Game(mission=4)
    while late.outcome == "flying":
        t = late.tick
        # Fire down the middle for the first five seconds, then record left.
        dx = -1 if 5 * HZ <= t < 5 * HZ + 125 else 0
        late.step(campaign_inputs(4, 0, t)._replace(dx=dx, focus=not dx))
    assert sustained_relay(late.track) == (OPEN, "left")
    other = campaign_clear(4).echoes[0]
    game = Game([late.track, other], mission=4)
    while game.outcome == "flying":
        game.step(campaign_inputs(4, 1, game.tick))
        if game.tick == 7 * HZ // 2:
            assert 640 in game.mirror_lanes and any(x > 1000 for x in game.mirror_lanes)
        if game.tick == 5 * HZ:
            assert 640 in game.mirror_lanes
            assert not any(r.charge or r.active for r in game.reflections)
    assert game.outcome == "hit" and game.mirror_hit and game.tick == 632


def test_ace_flankers_punish_staying_on_the_lock() -> None:
    clear = campaign_clear(2, 2)
    pilot = Game(clear.echoes, mission=2, difficulty=2)
    while pilot.outcome == "flying":
        pilot.step(Input(fire=True, focus=True))
        if pilot.tick == 19 * HZ + HZ // 2:
            assert pilot.flank_danger
            assert sum(f.flanker and f.lock is not None for f in pilot.fighters) == 2
    assert pilot.outcome == "hit"
    assert any(b.flanker and b.inside(640, 570, 9) for b in pilot.bullets)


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
    assert paired_window(linked.echoes) == (latest, latest + SYNC)
    assert paired_window(linked.echoes, latest + 1) is None
    assert "center" in plan_hint(linked)
    radio.launch(linked)
    assert radio.message(linked) == SCRIPT["kit_middle"]


@pytest.mark.parametrize(
    ("mission", "calls"),
    [
        (1, ("mara_cross", "kit_blind", "kit_count", "mara_back")),
        (2, ("kit_middle", "kit_vault")),
        (3, ("kit_mark", "mara_age", "kit_node")),
        (4, ("kit_copies", "kit_signal")),
    ],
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
