"""Select verified campaign victories without changing the gallery or pilot records."""

from pathlib import Path

import pytest

from echo.app import App
from echo.campaign import best_file
from echo.challenges import RUSH
from echo.convoy import CONVOY, Convoy
from echo.replay import Replay
from echo.sim import SEED, Game
from tests.test_challenges import clear_boss
from tests.test_combat_history import save_classic
from tests.test_convoy import solo_convoy
from tests.test_elite import clear
from tests.test_missions import campaign_clear, campaign_inputs

pytestmark = pytest.mark.usefixtures("desktop")


def test_latest_split_gate_clear_is_independent_of_porch_light(tmp_path: Path) -> None:
    fast = campaign_clear(0)
    Replay.from_game(fast).save(best_file(tmp_path / "assisted", 0, 1))
    app = App(tmp_path)
    app.settings.aim = True
    app.settings.story = False
    app.begin(0)
    app.launch(fast.echoes)
    clear_boss(app, delay=1)
    assert not app.record and app.game.tick > fast.tick
    assert Replay.load(tmp_path / "memory-home.gz") == app.latest
    assert not app.pilot.missions
    app.start_story("home", "chapters")
    assert app.story.tracks[0] == fast.track

    restored = App(tmp_path)
    watch = restored.watch_flight(0)
    assert watch and watch.track == app.game.track and watch.echoes == app.game.echoes
    assert restored.game.tick == 0 and restored.latest is None


def test_older_bests_follow_assist_and_difficulty_preferences(tmp_path: Path) -> None:
    app = App(tmp_path)
    classic = save_classic(best_file(tmp_path, 0, 1), 0, 1)
    assisted = campaign_clear(0, 2)
    Replay.from_game(assisted).save(best_file(tmp_path / "assisted", 0, 2))
    Replay.from_game(campaign_clear(0, 0)).save(best_file(tmp_path, 0, 0))
    watch = app.watch_flight(0)
    assert watch and watch.track == classic.track and watch.classic
    app.settings.difficulty = 0
    watch = app.watch_flight(0)
    assert watch and watch.difficulty == 0
    app.settings.speed = 60
    watch = app.watch_flight(0)
    assert watch and watch.track == assisted.track


def test_blackout_needs_a_real_crossing_and_kestrel_accepts_solo(tmp_path: Path) -> None:
    app = App(tmp_path)
    blackout = campaign_clear(1)
    legacy = Game(blackout.echoes, mission=1, legacy=True)
    while legacy.outcome == "flying":
        legacy.step(campaign_inputs(0, 1, legacy.tick))
    Replay.from_game(legacy).save(tmp_path / "memory-both.gz")
    assert app.watch_flight(1) is None
    Replay.from_game(blackout).save(tmp_path / "memory-both.gz")
    watch = app.watch_flight(1)
    assert watch and watch.crossed and watch.opened == blackout.opened

    solo = solo_convoy()
    (tmp_path / "memory-docking.gz").write_bytes(b"broken")
    Replay.from_game(solo).save(best_file(tmp_path / "assisted", CONVOY, 1))
    watch = app.watch_flight(2)
    assert isinstance(watch, Convoy) and watch.missed == solo.missed and not watch.echoes
    assert app.memory_flight("docking") is None


def test_misfiled_or_noncampaign_wins_never_become_a_watch(tmp_path: Path) -> None:
    app = App(tmp_path)
    save_classic(tmp_path / "memory-home.gz", 0, 1, seed=SEED + 1)
    assert Replay.load(tmp_path / "memory-home.gz")
    Replay.from_game(clear(0, 1)).save(best_file(tmp_path, 0, 1))
    Replay.from_game(campaign_clear(1)).save(best_file(tmp_path, 0, 0))
    Replay.from_game(campaign_clear(0)).save(best_file(tmp_path, 0, 2))
    assert app.watch_flight(0) is None


def test_guest_clears_stay_local_and_failed_memory_write_preserves_best(tmp_path: Path) -> None:
    app = App(tmp_path)
    owner = campaign_clear(0)
    Replay.from_game(owner).save(tmp_path / "memory-home.gz")
    app.start_guest()
    assert app.watch_flight(0) is None
    guest = app.folder
    (guest / "memory-home.gz").mkdir()
    app.settings.difficulty = 0
    app.select_mission(0)
    app.game = campaign_clear(0, 0)
    app.finish()
    assert "Could not save this flight to the bridge" in app.problem
    watch = app.watch_flight(0)
    assert watch and watch.difficulty == 0 and watch.track == app.game.track
    app.end_guest()
    assert not guest.exists()
    watch = app.watch_flight(0)
    assert watch and watch.difficulty == 1 and watch.track == owner.track


@pytest.mark.parametrize("practice", [False, True])
def test_split_gate_training_and_rush_cannot_create_a_recording(
    tmp_path: Path, practice: bool
) -> None:
    app = App(tmp_path)
    if practice:
        app.academy.reset_practice()
    else:
        app.challenges.mode = RUSH
    app.game = campaign_clear(0)
    app.finish()
    assert not (tmp_path / "memory-home.gz").exists() and app.watch_flight(0) is None
