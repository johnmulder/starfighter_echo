"""Keep Blackout's story recording separate from scores and training."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import Progress, best_file
from echo.challenges import RUSH
from echo.replay import Replay
from echo.sim import Game
from tests.test_app import tap
from tests.test_challenges import clear_boss
from tests.test_elite import clear
from tests.test_missions import campaign_clear, campaign_inputs

pytestmark = pytest.mark.usefixtures("desktop")


@pytest.mark.parametrize("assisted", [False, True])
def test_slower_clear_plays_and_survives_reloading(tmp_path: Path, assisted: bool) -> None:
    app = App(tmp_path)
    app.progress.cleared = 2
    app.settings.speed = 80 if assisted else 100
    fast = Replay.from_game(campaign_clear(1))
    fast.save(best_file(app.campaign_folder, 1, 1))
    app.select_mission(1)
    app.launch(fast.echoes)
    clear_boss(app, delay=1)
    assert app.transitioning
    app.advance(1)
    assert app.page == "story" and app.story.clip == "both"
    assert app.story.crossing and not app.story.crossing.example
    assert app.story.tracks == (app.game.track, *app.game.echoes)
    assert not app.record and app.latest and app.latest.duration > fast.duration
    assert Replay.load(app.best_path) == fast
    assert Replay.load(tmp_path / "memory-both.gz") == app.latest
    assert bool(app.pilot.missions) != assisted
    app.advance(app.story.duration)
    assert app.page == "won" and not app.transitioning
    assert app.progress.cleared == 2 and app.options()[0] == "Review flight"

    gallery = App(tmp_path)
    gallery.activate("Story scenes")
    gallery.selection = gallery.options().index("From both sides")
    tap(gallery, pg.K_z)
    assert gallery.story.crossing == app.story.crossing
    assert gallery.story.tracks == app.story.tracks
    tap(gallery, pg.K_ESCAPE)
    assert gallery.page == "chapters" and gallery.options()[gallery.selection] == "From both sides"
    assert gallery.game.tick == 0


def test_story_off_still_records_for_guest_gallery_only(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.start_guest()
    app.settings.story = False
    app.progress.cleared = 1
    assert "both" not in app.progress.chapters
    app.begin(1)
    assert app.page == "brief"
    app.launch(campaign_clear(1).echoes)
    clear_boss(app)
    app.advance(1)
    assert app.page == "won" and app.options()[0] == "Next mission"
    assert Progress.load(app.progress_path).chapters[-3:] == ("blackout", "both", "graveyard")
    recording = app.folder / "memory-both.gz"
    assert recording.exists()
    app.start_story("both", "chapters")
    assert app.story.tracks == (app.game.track, *app.game.echoes)
    app.end_guest()
    assert not recording.exists() and not (tmp_path / recording.name).exists()
    assert app.progress.cleared == 0


def test_failed_memory_write_keeps_the_clear_and_live_scene(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.reduced = True
    app.progress.cleared = 1
    app.select_mission(1)
    (tmp_path / "memory-both.gz").mkdir()
    app.game = campaign_clear(1)
    app.finish()
    assert "Could not save this flight" in app.problem
    assert app.page == "story" and app.story.tracks == (app.game.track, *app.game.echoes)
    assert Progress.load(app.progress_path).cleared == 2
    assert Replay.load(app.best_path) == app.latest


def test_older_profile_falls_back_to_compatible_personal_bests(tmp_path: Path) -> None:
    (tmp_path / "campaign.json").write_text('{"cleared": 2}')
    app = App(tmp_path)
    assert app.progress.chapters[-3:] == ("blackout", "both", "graveyard")
    app.start_story("both", "chapters")
    assert app.story.crossing and app.story.crossing.example and not app.story.tracks
    memory = tmp_path / "memory-both.gz"
    memory.write_bytes(b"truncated")
    standard = campaign_clear(1)
    assisted = campaign_clear(1, 2)
    Replay.from_game(assisted).save(best_file(tmp_path / "assisted", 1, 2))
    Replay.from_game(standard).save(best_file(tmp_path, 1, 1))
    app.start_story("both", "chapters")
    assert app.story.tracks[0] == standard.track
    app.settings.aim = True
    app.start_story("both", "chapters")
    assert app.story.tracks[0] == assisted.track

    app.settings.aim = False
    Replay.from_game(clear(1, 1)).save(best_file(tmp_path, 1, 1))
    app.start_story("both", "chapters")
    assert app.story.tracks[0] == assisted.track


def test_legacy_win_and_misfiled_records_cannot_personalize_the_scene(tmp_path: Path) -> None:
    app = App(tmp_path)
    # A valid old victory could go right at launch with no crossing signal.
    standard = campaign_clear(1)
    old = Game(standard.echoes, mission=1, legacy=True)
    while old.outcome == "flying":
        old.step(campaign_inputs(0, 1, old.tick))
    assert not old.crossed
    Replay.from_game(old).save(tmp_path / "memory-both.gz")
    Replay.from_game(standard).save(best_file(tmp_path / "assisted", 1, 2))
    Replay.from_game(campaign_clear(0)).save(best_file(tmp_path, 1, 0))
    app.start_story("both", "chapters")
    assert app.story.crossing and app.story.crossing.example and not app.story.tracks


@pytest.mark.parametrize("practice", [False, True])
def test_practice_and_boss_rush_cannot_unlock_or_write_the_scene(
    tmp_path: Path, practice: bool
) -> None:
    app = App(tmp_path)
    app.select_mission(1)
    if practice:
        app.academy.encounter = 1
        app.academy.reset_practice()
    else:
        app.challenges.mode = RUSH
    app.game = campaign_clear(1)
    app.finish()
    app.advance(1)
    assert app.page == ("practice_clear" if practice else "results")
    assert "both" not in app.progress.chapters
    assert not (tmp_path / "memory-both.gz").exists()
