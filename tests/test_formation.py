"""Check the preview against real keyboard recordings, including late hits."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.formation import Formation
from echo.replay import Playback, Replay
from echo.sim import OPEN, REWIND, SYNC, Game
from echo.telemetry import Timeline
from echo.training import prepared
from tests.test_missions import campaign_inputs


def early_rewind() -> Game:
    g = Game()
    while g.outcome == "flying":
        action = campaign_inputs(0, 0, g.tick)
        g.step(action._replace(rewind=g.tick >= OPEN + 24 - REWIND))
    assert g.outcome == "rewind" and g.tick < OPEN + SYNC
    return g


def test_airborne_hold_extends_the_preview_but_never_the_recording() -> None:
    g = early_rewind()
    plan = Formation((g.track,), 0, choice="Save echo & fly")
    assert plan.slots == (-1, 1)
    assert plan.tracks[1] is g.track and g.track.duration == g.tick
    assert plan.windows[1] == [(OPEN, plan.duration + 1, "left")]
    assert plan.duration >= OPEN + SYNC
    assert all(at <= g.tick for at, _ in g.track.hits)


def test_only_eligible_tracks_show_relay_coverage() -> None:
    left, right = prepared(2, 1)
    blackout = Formation((left, right), 1, pilot=right)
    assert blackout.windows[1] == left.relay_windows
    assert blackout.windows[2] == []
    assert blackout.windows[0] == right.relay_windows
    vault = Formation((left, right), 2, pilot=left)
    assert vault.windows[0] == []
    assert vault.windows[2] == right.relay_windows
    survival = Formation((left,), 0, pilot=right, survival=True)
    assert not any(survival.windows.values())


def test_loaded_replay_attributes_late_shots_to_the_faded_slot(tmp_path: Path) -> None:
    path = tmp_path / "airborne.gz"
    g = Game((early_rewind().track,))
    while g.outcome == "flying":
        g.step(campaign_inputs(0, 1, g.tick))
    Replay.from_game(g).save(path)
    replay = Replay.load(path)
    assert replay and not replay.echoes[0].relay_windows
    timeline = Timeline(Playback(replay))
    plan = Formation(replay.echoes, 0, pilot=timeline.track, relay_hits=timeline.relay_hits)
    start, end, side = plan.windows[1][0]
    assert side == "left"
    assert g.opened and start < plan.tracks[1].duration < g.opened < end


@pytest.mark.usefixtures("desktop")
def test_overlapping_slots_are_identifiable_and_scrub_in_either_direction(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    (track,) = prepared(0, 1)
    plan = Formation((track, track, track), 0, pilot=track)
    assert plan.slots == (-1, 0, 1, 2, 3)

    def field(tick: int, solo: int) -> bytes:
        plan.draw(a.ui, tick, solo)
        return pg.image.tobytes(a.canvas.screen, "RGB")

    with patch.object(a.canvas, "mono", wraps=a.canvas.mono) as draw:
        early = field(32, -1)
        assert {"P", "E1", "E2", "E3"} <= {call.args[0] for call in draw.call_args_list}
    assert field(plan.duration, -1) != early
    assert field(32, -1) == early
    with patch.object(a.canvas, "mono", wraps=a.canvas.mono) as draw:
        assert field(32, 3) != early
        labels = {call.args[0] for call in draw.call_args_list}
        assert "E3" in labels and not {"P", "E1", "E2"}.intersection(labels)
    empty = Formation((), 0, choice="Discard & fly")
    assert empty.slots == (-1,) and empty.duration > 0
    empty.draw(a.ui, 0, -1)
