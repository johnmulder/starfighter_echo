"""The playable memory must preserve the original ending and pilot records."""

import json
from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import ENDINGS, ESCORT, Progress, best_file
from echo.convoy import CONVOY, Convoy
from echo.dialogue import SCRIPT
from echo.replay import Replay
from echo.sim import HZ, REWIND
from echo.story import TIMES
from tests.test_app import key, tap
from tests.test_convoy import clear_convoy, solo_convoy

pytestmark = pytest.mark.usefixtures("desktop")


def test_lock_and_legacy_campaign_with_both_endings(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.activate("Campaign")
    a.selection = CONVOY
    a.draw()
    for button in (pg.K_z, pg.K_x, pg.K_r):
        tap(a, button)
        assert a.page == "campaign"
    assert "convoy" not in a.progress.chapters

    old = {"cleared": 5, "endings": ["burn", "keep"], "rewinds": 8, "deaths": 2}
    a.progress_path.write_text(json.dumps(old))
    a = App(tmp_path)
    a.start_story("convoy", "chapters")
    assert a.story.line == SCRIPT["mara_cv_recall"]
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_ESCAPE)
    a.activate("Campaign")
    tap(a, pg.K_DOWN)
    assert a.options()[a.selection] == ESCORT.name
    tap(a, pg.K_x)
    assert a.page == "log"
    a.draw()
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_z)
    assert a.story.line == SCRIPT["mara_cv_recall"]
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_LEFT)
    tap(a, pg.K_z)
    assert a.page == "play" and isinstance(a.game, Convoy) and a.game.difficulty == 0
    assert a.rewinds_left is None
    a.advance(1)
    assert a.radio.message(a.game) == SCRIPT["mara_cv_inbound"]
    key(a, pg.K_r)
    a.advance(REWIND / HZ)
    key(a, pg.K_r, False)
    assert a.page == "lost" and a.game.outcome == "rewind"
    tap(a, pg.K_z)
    assert len(a.game.echoes) == 1 and a.radio.message(a.game) == SCRIPT["kit_cv_guard"]
    a.advance(3.1)
    assert a.radio.message(a.game) == SCRIPT["kit_cv_gap"]
    a.advance(40)
    a.advance(1)
    assert a.page == "lost" and a.radio.loss == SCRIPT["kit_cv_lost"]
    a.draw()
    tap(a, pg.K_x)
    a.draw()
    tap(a, pg.K_r)
    assert a.page == "paths"
    for _ in range(2):
        tap(a, pg.K_ESCAPE)
    assert a.page == "lost"
    assert json.loads(a.progress_path.read_text()) == old


@pytest.mark.parametrize("ending", ["burn", "keep"])
def test_ending_unlocks_rescue_and_gallery(tmp_path: Path, ending: str) -> None:
    a = App(tmp_path)
    a.progress = Progress(cleared=5, endings=[ending, "keep" if ending == "burn" else "burn"])
    a.select_mission(4)
    a.goto("choice")
    a.activate(ENDINGS[ending])
    tap(a, pg.K_ESCAPE)
    assert a.options()[0] == ESCORT.name
    a.draw()
    tap(a, pg.K_z)
    assert a.story.clip == "convoy" and "docking" not in a.progress.chapters
    opening = "mara_cv_ask" if ending == "burn" else "mara_cv_recall"
    assert a.story.lines[0] == opening
    a.advance(a.story.duration)
    assert a.page == "brief"
    a.draw()
    tap(a, pg.K_z)
    a.game = clear_convoy(1)
    a.finish()
    a.advance(1)
    assert a.story.clip == "docking" and a.page == "story"
    reply = "kit_cv_tell" if ending == "burn" else "kit_cv_hold"
    assert a.story.lines == ("mara_cv_count", "kit_cv_which", "mara_cv_answer", reply)
    a.advance(a.story.duration)
    assert a.page == "won" and a.record and a.best and a.best.hull == 5
    assert not a.pilot_path.exists()
    a.draw()
    tap(a, pg.K_z)
    assert a.page == "review" and a.playback and isinstance(a.playback.game, Convoy)
    saved = Progress.load(a.progress_path)
    assert saved.cleared == 5 and saved.rescue == ending
    assert "docking" in saved.chapters
    b = App(tmp_path)
    b.progress.endings.reverse()
    b.start_story("convoy", "chapters")
    assert b.story.lines[0] == opening
    b.start_story("docking", "chapters")
    assert b.story.lines[-1] == reply and len(b.story.tracks) == 4
    assert b.story.tracks == a.story.tracks
    b.begin(CONVOY)
    assert b.story.lines[0] == ("mara_cv_recall" if ending == "burn" else "mara_cv_ask")


def test_solo_memory_is_independent_of_better_record_and_guest_report(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.start_guest()
    assert a.report
    a.settings.story = False
    a.settings.reduced = True
    a.progress = Progress(cleared=5, endings=["keep"])
    a.begin(CONVOY)
    assert a.page == "brief"
    tap(a, pg.K_z)
    a.advance(1)
    assert a.radio.message(a.game) is None
    a.game = clear_convoy(1)
    a.finish()
    assert a.page == "won"
    a.activate("New sortie")
    a.game = solo_convoy()
    a.finish()
    assert a.page == "won" and not a.record and a.best and a.best.hull == 5
    assert a.latest and a.latest.hull == 2
    path = best_file(a.folder, CONVOY, 1)
    assert Replay.load(path.with_suffix(".alternate.gz")) == a.latest
    assert not a.report.flights
    a.start_story("docking", "chapters")
    assert len(a.story.tracks) == 1
    assert a.story.lines == ("mara_cv_safe", "kit_cv_check", "mara_cv_twice", "kit_cv_hold")
    assert a.story.times[-2:] == TIMES["docking"][-2:]
    for i, line in enumerate(a.story.lines):
        assert a.audio.voices[SCRIPT[line]].get_length() < a.story.times[i + 1] - a.story.times[i]
        a.draw()
        tap(a, pg.K_z)
    a.end_guest()
    assert not path.exists() and a.progress.cleared == 0
    assert not best_file(tmp_path, CONVOY, 1).exists()
