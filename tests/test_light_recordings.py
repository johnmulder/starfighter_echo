"""Keep each bridge visit tied to the flight saved for that ending."""

from dataclasses import replace
from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import Progress, best_file
from echo.replay import Replay
from echo.sim import SEED
from tests.test_app import tap
from tests.test_campaign_flow import fly, launch
from tests.test_combat_history import save_classic
from tests.test_elite import clear
from tests.test_missions import campaign_clear

pytestmark = pytest.mark.usefixtures("desktop")


def test_earned_endings_keep_their_own_campaign_flights(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.progress.cleared = 4
    launch(app, 4)
    fly(app, 4)
    assert app.watch_recording(4) is None
    tap(app, pg.K_z)
    assert app.page == "story" and app.ending == "burn"
    armed = app.game
    tap(app, pg.K_ESCAPE)
    tap(app, pg.K_ESCAPE)
    app.settings.story = False
    app.settings.adaptive = True
    app.begin(4)
    tap(app, pg.K_z)
    fly(app, 4, silent=True)
    assert app.ending_flight("keep") is None
    tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    assert app.page == "won" and app.ending == "keep"
    assert app.best_path.parent == tmp_path / "assisted"

    restored = App(tmp_path)
    assert restored.progress.endings == ["burn", "keep"]
    source = restored.watch_recording(4)
    assert source and not source[1]
    assert source[0].silent_copy and source[0].track == app.game.track
    destroy = restored.ending_flight("burn")
    assert destroy and destroy.copies_armed and destroy.track == armed.track
    assert restored.game.tick == 0 and not restored.latest


def test_missing_memory_never_borrows_a_best_or_the_other_ending(tmp_path: Path) -> None:
    # An older pilot has both choices but only one per-ending recording.
    (tmp_path / "campaign.json").write_text('{"cleared":5,"endings":["burn","keep"]}')
    replay = Replay.from_game(campaign_clear(4))
    replay.save(tmp_path / "memory-burn.gz")
    for folder in (tmp_path, tmp_path / "assisted"):
        replay.save(best_file(folder, 4, 1))
    app = App(tmp_path)
    assert app.ending_flight("burn") and app.watch_recording(4) is None
    assert app.memory_flight("keep")  # Preserve the existing gallery fallback.
    assert app.ending_flight("both") is None
    app.settings.aim = True
    (tmp_path / "memory-keep.gz").write_bytes(b"truncated")
    assert app.ending_flight("keep") is None
    app.start_guest()
    replay.save(app.folder / "memory-keep.gz")
    assert app.ending_flight("keep") is None
    app.end_guest()
    assert app.ending_flight("burn") and app.watch_flight(4) is None


def test_only_verified_last_light_campaign_clears_qualify(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.progress.endings = ["keep"]
    path = tmp_path / "memory-keep.gz"
    for game in (campaign_clear(3), clear(4, 1)):
        Replay.from_game(game).save(path)
        assert Replay.load(path) and app.ending_flight("keep") is None
    save_classic(path, 4, 1, seed=SEED + 1)
    assert Replay.load(path) and app.ending_flight("keep") is None
    classic = save_classic(path, 4, 1)
    flight = app.watch_flight(4)
    assert flight and flight.classic and flight.track == classic.track
    replay = Replay.from_game(classic)
    replace(replay, inputs=replay.inputs[:-1]).save(path)
    assert app.ending_flight("keep") is None


def test_save_error_reports_and_preserves_the_last_saved_branch(tmp_path: Path) -> None:
    previous = Replay.from_game(campaign_clear(4))
    path = tmp_path / "memory-burn.gz"
    previous.save(path)
    path.with_suffix(".tmp").mkdir()
    app = App(tmp_path)
    app.progress = Progress(cleared=5, endings=["burn", "keep"])
    app.select_mission(4)
    app.game = campaign_clear(4, silent=True)
    app.finish()
    app.advance(1)
    tap(app, pg.K_z)
    assert "bridge" in app.problem and app.story.tracks[0] == app.game.track
    assert Progress.load(app.progress_path).endings == ["keep", "burn"]
    assert Replay.load(path) == previous
    saved = app.watch_flight(4)
    assert saved and saved.copies_armed and saved.tick == previous.duration
