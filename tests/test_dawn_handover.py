"""Play both relief assignments, then find Sol three months later."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.dawn import GALLEY, HANDOVER, TITLE
from echo.dialogue import DAWN_LINES
from echo.sound import _VOICE
from tests.test_academy import choose
from tests.test_chair import press, run
from tests.test_weight_of_memory import pilot

pytestmark = pytest.mark.usefixtures("desktop")


@pytest.mark.parametrize(("latest", "choice"), [("burn", 0), ("keep", 1)])
def test_galley_remembers_the_campaign_branch_even_if_another_watch_came_last(
    tmp_path: Path, latest: str, choice: int
) -> None:
    other = "keep" if latest == "burn" else "burn"
    a = pilot(tmp_path, [other, latest])
    press(a, "fire")
    run(a, choice, 60)
    press(a, "pause")
    press(a, "right")
    press(a, "fire")
    run(a, 1 - choice, 60)
    b = App(tmp_path)
    assert b.chair.helm == {latest: choice, other: 1 - choice}
    b.start_guest()
    assert not b.chair.helm and not b.dawn.handover
    b.end_guest()
    b.goto("title")
    assert b.chair.helm == {latest: choice, other: 1 - choice}
    originals = {p: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    b.settings.reduced = choice == 1
    choose(b, TITLE)
    d = b.dawn
    assert d.shared == (latest == "keep")
    press(b, "focus")
    press(b, "fire")
    assert d.room == "galley" and d.lines == GALLEY + HANDOVER[choice] + ("sol_dawn_nell",)
    for stem in d.lines:
        assert d.cue == stem
        assert pg.mixer.Channel(_VOICE).get_sound() is b.audio.voices[DAWN_LINES[stem]]
        b.draw()
        b.advance(d.duration)
    assert d.phase == "deck"
    press(b, "pause")
    press(b, "focus")
    assert originals == {p: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}


def test_earlier_branch_does_not_leak_into_an_unplayed_morning(tmp_path: Path) -> None:
    a = pilot(tmp_path, ["burn", "keep"])
    press(a, "right")
    press(a, "fire")
    run(a, 0, 30)
    assert a.chair.helm == {"burn": 0}
    press(a, "pause")
    press(a, "pause")
    choose(a, TITLE)
    assert not a.dawn.handover
    press(a, "focus")
    press(a, "fire")
    assert a.dawn.lines == GALLEY + ("sol_dawn_nell",)
