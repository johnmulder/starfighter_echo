"""Only Mara on the flight immediately after Nine can remember the answer."""

import gzip
import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import best_file
from echo.challenges import RUSH
from echo.replay import Replay
from echo.sim import HZ, REWIND, Input
from tests.test_app import key, tap
from tests.test_campaign_flow import launch
from tests.test_challenges import clear_boss, hold
from tests.test_elite import clear
from tests.test_missions import campaign_clear, campaign_inputs

pytestmark = pytest.mark.usefixtures("desktop")


@pytest.mark.parametrize(("skip", "rewind"), [(True, False), (False, False), (False, True)])
def test_only_the_direct_retry_carries_nine_into_the_recording(
    tmp_path: Path, skip: bool, rewind: bool
) -> None:
    app = App(tmp_path)
    app.progress.cleared = 3
    launch(app, 3)
    while app.page == "play":
        hold(app, campaign_inputs(3, 0, app.game.tick))
        app.advance(1 / HZ)
    hold(app, Input())
    app.advance(0.6)
    assert app.page == "lost" and app.radio.question_asked
    tap(app, pg.K_z)
    assert app.page == "story" and app.story.clip == "nine"
    if skip:
        tap(app, pg.K_ESCAPE)
    else:
        app.advance(app.story.duration)
    assert app.page == "play" and app.progress.answered
    if rewind:
        key(app, pg.K_r)
        app.advance(REWIND / HZ)
        key(app, pg.K_r, False)
        app.advance(0.6)
        assert app.page == "lost"
        app.activate("Discard & fly")
        assert app.page == "play" and len(app.game.echoes) == 1
    clear_boss(app)
    app.advance(1)
    assert app.page == "won" and app.latest and app.latest.after_nine == (not rewind)
    memory = tmp_path / "memory-fracture.gz"
    assert Replay.load(memory) == Replay.load(app.best_path) == app.latest
    restored = App(tmp_path)
    assert restored.progress.answered
    recorded = restored.watch_recording(3)
    assert recorded and recorded[0].track == app.game.track and recorded[1] == (not rewind)
    memory.write_bytes(b"truncated")
    fallback = restored.watch_recording(3)
    assert fallback and fallback[1] == (not rewind)
    restored.progress.answered = False
    locked = restored.watch_recording(3)
    assert locked and not locked[1]


def test_gallery_and_previous_best_cannot_supply_nine_to_a_slower_assisted_clear(
    tmp_path: Path,
) -> None:
    app = App(tmp_path)
    app.progress.cleared = 3
    app.progress.answered = True
    app.start_story("nine", "chapters")
    tap(app, pg.K_ESCAPE)
    app.settings.story = False
    app.settings.speed = 80
    app.settings.difficulty = 0
    best = replace(Replay.from_game(campaign_clear(3, 0)), after_nine=True)
    best.save(best_file(app.campaign_folder, 3, 0))
    app.begin(3)
    app.launch(best.echoes)
    clear_boss(app, delay=1)
    app.advance(1)
    assert app.page == "won" and app.game.tick > best.duration
    assert not app.record and not app.pilot.missions
    assert Replay.load(app.best_path) == best
    assert app.latest and not app.latest.after_nine
    assert Replay.load(tmp_path / "memory-fracture.gz") == app.latest
    restored = App(tmp_path)
    recorded = restored.watch_recording(3)
    assert restored.progress.answered and recorded and not recorded[1]
    assert recorded[0].track == app.game.track


def test_old_and_malformed_metadata_never_imply_an_answer(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.progress.answered = True
    memory = tmp_path / "memory-fracture.gz"
    replay = Replay.from_game(campaign_clear(3))
    replay.save(memory)
    data = json.loads(gzip.decompress(memory.read_bytes()))
    assert "after_nine" not in data
    recorded = app.watch_recording(3)
    assert recorded and not recorded[1]
    for invalid in (1, "true", [True], None):
        data["after_nine"] = invalid
        memory.write_bytes(gzip.compress(json.dumps(data).encode()))
        assert Replay.load(memory) == replay
    replace(Replay.from_game(clear(3, 1)), after_nine=True).save(memory)
    assert app.watch_flight(3) is None


def test_bridge_intro_leaves_the_campaign_and_guest_files_alone(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.start_guest()
    app.progress.cleared = 3
    app.progress.answered = True
    app.seen.add("intro")
    app._shock_remaining = 0.5
    before = app.game
    app.start_story("nine", "watch")
    assert not app.story.tracks
    with patch.object(app.chair, "start_watch") as start:
        tap(app, pg.K_ESCAPE)
        start.assert_called_once_with()
    assert app.game is before and app.seen == {"intro"} and app._shock_remaining == 0.5
    assert not app.progress_path.exists()
    app.select_mission(3)
    app.game = campaign_clear(3)
    app.finish()
    memory = app.folder / "memory-fracture.gz"
    assert memory.exists()
    recorded = app.watch_recording(3)
    assert recorded and not recorded[1]
    app.end_guest()
    assert not memory.exists() and app.watch_recording(3) is None


@pytest.mark.parametrize("practice", [True, False])
def test_training_and_rush_cannot_write_a_fracture_memory(tmp_path: Path, practice: bool) -> None:
    app = App(tmp_path)
    app.select_mission(3)
    if practice:
        app.academy.encounter = 3
        app.academy.reset_practice()
    else:
        app.challenges.mode = RUSH
    app.game = campaign_clear(3)
    app.finish()
    assert not (tmp_path / "memory-fracture.gz").exists() and app.watch_recording(3) is None
