"""Mara's account follows campaign progress without leaking knowledge across passes."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import ROUTES, Progress
from echo.convoy import CONVOY
from echo.mara import entry
from tests.test_academy import choose
from tests.test_app import tap


@pytest.mark.parametrize("mission", range(len(ROUTES)))
def test_log_reveals_only_observed_events(mission: int) -> None:
    p = Progress(cleared=min(mission, 5), endings=["burn"] if mission == CONVOY else [])
    start = entry(mission, p)
    assert len(start.lines) == 2 and not start.complete
    p.cleared = 5
    p.endings = ["burn"]
    if mission in (3, CONVOY):
        assert entry(mission, p) == start
    p.answered = True
    p.rescue = "burn"
    end = entry(mission, p)
    assert end.complete and end.lines[:2] == start.lines and len(end.lines) == 4


def test_shared_memories_and_rescue_have_separate_histories(tmp_path: Path) -> None:
    p = Progress(cleared=5, deaths=8, endings=["keep"], answered=True, rescue="keep")
    assert "felt him die" in entry(4, p).lines[2]
    p.memories["keep"] = [0, 4, 0]
    assert "radio" in entry(4, p).lines[2]
    p.memories["keep"] = [2, 4, 0]
    assert "felt him die" in entry(4, p).lines[2]
    p.memories["keep"][2] = 1
    assert "Nine" in entry(4, p).lines[2]
    p.endings.append("burn")
    path = tmp_path / "campaign.json"
    p.save(path)
    old = Progress.load(path)
    assert "tell me" in entry(4, old).lines[2]
    assert "tremor" in entry(CONVOY, old).lines[2]
    old.rescue = "burn"
    old.endings.reverse()
    assert "told me" in entry(CONVOY, old).lines[2]


@pytest.mark.usefixtures("desktop")
def test_switch_logs_with_remapped_keys_without_saving(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.bind(5, pg.K_w)
    a.settings.story = False
    a.progress = Progress(cleared=5, endings=["burn"])
    choose(a, "Campaign")
    for index, mission in enumerate(ROUTES):
        a.selection = index
        tap(a, pg.K_w)
        assert a.page == "log" and a.mission == index and not a.captain_log
        a.draw()
        tap(a, pg.K_RIGHT)
        assert a.captain_log
        a.draw()
        tap(a, pg.K_LEFT)
        assert not a.captain_log
        tap(a, pg.K_w)
        assert a.captain_log
        tap(a, pg.K_ESCAPE)
        assert a.page == "campaign" and a.options()[a.selection] == mission.name
    assert not any(tmp_path.iterdir())
