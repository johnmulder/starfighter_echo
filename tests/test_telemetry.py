"""Check review and takeover against the actual tick history of complete flights."""

from itertools import pairwise
from pathlib import Path

import pytest

from echo.replay import Playback, Replay
from echo.sim import BEAM_START, HUNTER_START, HZ, LIMIT, REWIND, Game, Input, Pose, Track
from echo.survival import Survival
from echo.telemetry import DAMAGE, RELAY, THREAT, Timeline
from tests.test_missions import campaign_clear


def test_practice_can_avert_a_loss_without_mutating_the_review_or_saved_file(
    tmp_path: Path,
) -> None:
    g = Game()
    with pytest.raises(ValueError):
        Replay.capture(g)
    while g.outcome == "flying":
        g.step(Input())
    assert g.fatal_source == "shot"
    replay = Replay.capture(g)
    path = tmp_path / "best.gz"
    path.write_bytes(b"original")
    with pytest.raises(ValueError):
        replay.save(path)
    with pytest.raises(ValueError):
        Replay.from_game(g)
    assert path.read_bytes() == b"original"
    pb = Playback(replay)
    cursor = pb.seek(g.tick - HZ)
    line = Timeline(pb)
    assert pb.game is cursor and cursor.tick == g.tick - HZ
    assert line.marks[-1].tick == g.tick
    assert any(m.label == "Escort lock" and m.lane == THREAT for m in line.marks)
    branch = pb.fork()
    assert branch.bullets and branch.bullets[0] is not cursor.bullets[0]
    for _ in range(HZ):
        branch.step(Input(dx=1))
    assert branch.outcome == "flying" and branch.tick == g.tick
    assert pb.game.tick == g.tick - HZ and pb.game.track.duration == g.tick - HZ
    assert vars(pb.seek(g.tick)) == vars(g)
    assert line.track == g.track and line.track != branch.track


@pytest.mark.parametrize("mission", range(5))
def test_timeline_follows_actual_link_and_firing_and_can_rejoin_mid_attack(mission: int) -> None:
    g = campaign_clear(mission)
    pb = Playback(Replay.capture(g))
    line = Timeline(pb)
    assert pb.game.tick == 0 and line.track == g.track
    assert line.marks[-1].label == "Core destroyed" and line.marks[-1].tick == g.tick
    assert any(
        m.lane == DAMAGE and m.label == "Core hit" and m.end_tick > m.tick for m in line.marks
    )
    assert any(
        m.lane == RELAY and m.tick == g.opened and m.label == "Relays linked" for m in line.marks
    )
    assert any(m.tick == g.breached and m.label == "Armor breached" for m in line.marks)
    for side in ("Left held", "Right held"):
        assert any(m.label == side and m.end_tick == g.opened for m in line.marks)
    assert line.relay_hits[1][0][1] == "left"
    assert line.relay_hits[2 if mission == 2 else 0][0][1] == "right"
    if mission == 2:
        assert any(m.label == "Center held" and m.end_tick == g.opened for m in line.marks)
    if mission == 4:
        copy = next(m for m in line.marks if m.label == "Copy fire")
        assert any(b.owner < -1 for b in pb.seek(copy.tick).bullets)
    times = sorted({0, *(m.tick for m in line.marks)})
    for previous, following in pairwise(times):
        assert line.jump(previous, 1) == following and line.jump(following, -1) == previous
    assert line.jump(0, -1) == 0 and line.jump(g.tick, 1) == g.tick
    volley = next(m for m in line.marks if m.label == "Wing volley")
    assert any(b.barrage for b in pb.seek(volley.tick).bullets)
    warning = next(m for m in line.marks if m.label == "Wing warning")
    assert pb.seek(warning.tick).barrage
    branch = pb.fork()
    assert branch.echoes[0].poses is not g.echoes[0].poses
    for controls in pb.replay.inputs[branch.tick :]:
        branch.step(controls)
    assert vars(branch) == vars(g)
    assert pb.game.tick == warning.tick and vars(pb.seek(g.tick)) == vars(g)


def test_blackout_does_not_label_a_rejected_left_hit_as_a_live_hold() -> None:
    g = Game(mission=1)
    while g.outcome == "flying":
        g.step(Input(dx=-1 if g.tick < 125 else 0, fire=True, rewind=g.tick >= 18 * HZ - REWIND))
    assert g.track.relay_windows and g.stats[0].left > 0
    line = Timeline(Playback(Replay.capture(g)))
    assert not line.relay_hits[0] and all(m.label != "Left held" for m in line.marks)


@pytest.mark.parametrize("cause", ["beam", "strike", "timeout", "rewind"])
def test_terminal_fork_changes_only_the_new_flight(cause: str) -> None:
    g = Game((Track([Pose()] * (10 * HZ)),), mission=3 if cause == "strike" else 0)
    while g.outcome == "flying":
        g.step(
            Input(
                dx=int(cause == "beam"),
                fire=True,
                focus=True,
                rewind=cause == "rewind" and g.tick >= HZ - REWIND,
            )
        )
    assert g.outcome == cause
    pb = Playback(Replay.capture(g))
    line = Timeline(pb)
    if cause == "beam":
        assert any(m.label == "Beam warning" and m.tick == BEAM_START for m in line.marks)
    if cause == "strike":
        assert any(m.label == "Hunter lock" and m.tick == HUNTER_START for m in line.marks)
    end = pb.seek(g.tick)
    assert vars(end) == vars(g)
    branch = pb.fork()
    assert branch.outcome == "flying" and branch.tick == g.tick - 1
    assert pb.game is end and end.tick == g.tick
    branch.step(g.inputs[-1])
    assert vars(branch) == vars(g) == vars(end)


def test_survival_replays_sector_entry_shields_kills_and_rolling_echoes() -> None:
    first = Survival(0)
    first.stats[0].kills = 17
    first.shields, first.invulnerable = 1, 120
    first.tick = LIMIT - 1
    first.step(Input(dx=1))
    g = first.next_sector()
    while g.outcome == "flying":
        g.step(Input())
    pb = Playback(Replay.capture(g))
    start = pb.game
    assert isinstance(start, Survival) and start.elapsed == LIMIT
    assert start.pilot == first.pilot and start.kills == 17
    assert start.shields == 1 and start.invulnerable == 119 and start.echoes == (first.track,)
    line = Timeline(pb)
    shield = next(m for m in line.marks if m.label == "Shield lost")
    assert pb.seek(shield.tick).shields == 0
    assert pb.seek(shield.tick - 1).shields == 1
    assert vars(pb.seek(g.tick)) == vars(g)
    assert isinstance(pb.fork(), Survival)
