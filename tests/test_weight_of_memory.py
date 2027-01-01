"""Take the watch from a Beta 8 save with the keyboard, then revisit each ending."""

import json
from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import Progress
from echo.chair import REPLY_AFTER, REUNIONS, TITLE, bridge_profile, closing_lines, debrief
from echo.dialogue import SCRIPT
from echo.replay import Replay
from echo.sim import HZ
from echo.sound import _VOICE
from echo.watch import LAST_LIGHT, standard_light
from tests.test_academy import choose
from tests.test_chair import press, run
from tests.test_missions import campaign_clear

pytestmark = pytest.mark.usefixtures("desktop")


def pilot(folder: Path, endings: list[str]) -> App:
    (folder / "bridge.json").write_text("[1,2,3,2]")
    Progress(cleared=5 if endings else 4, endings=endings).save(folder / "campaign.json")
    a = App(folder)
    choose(a, TITLE)
    assert a.selection == LAST_LIGHT and a.options()[LAST_LIGHT] == "Last Light"
    return a


@pytest.mark.parametrize(
    ("ending", "choice", "fps", "silent"),
    [("burn", 0, 30, False), ("burn", 1, 60, True), ("keep", 0, 120, True), ("keep", 1, 60, False)],
)
def test_flown_ending_owns_its_own_film(
    tmp_path: Path, ending: str, choice: int, fps: int, silent: bool
) -> None:
    other = "burn" if ending == "keep" else "keep"
    flight = campaign_clear(4, silent=silent)
    Replay.from_game(flight).save(tmp_path / f"memory-{ending}.gz")
    a = pilot(tmp_path, [other, ending])
    a.settings.voice = 0 if silent else 9
    a.settings.reduced = fps == 30
    a.settings.contrast = True
    a.settings.bind(5, pg.K_k)
    a.settings.bind(4, pg.K_j)
    a.mix()
    a.draw()
    assert a.chair.branch == ending
    originals = {p: p.read_bytes() for p in tmp_path.iterdir() if p != a.chair.path}
    press(a, "fire")
    g, cursor = a.chair.game, a.chair.cursor
    assert cursor and g.flight and g.recorded and g.ending == ending
    run(a, choice, fps, until=HZ * 5 // 2)
    a.draw()
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    a.advance(8)
    assert a.page == "watch_pause" and cursor.game.tick == g.tick == HZ * 5 // 2
    press(a, "pause")
    run(a, choice, fps, until=4 * HZ)
    assert g.guarded != silent
    a.draw()
    run(a, choice, fps, until=33 * HZ)
    assert g.blocked == (0 if silent else 2) and g.assignment
    assert a.chair.transmission() == SCRIPT[g.assignment.reply]
    run(a, choice, fps)
    assert g.stars == 3 and cursor.game.track == flight.track
    assert a.page == "watch_result" and a.chair.helm == {ending: choice}
    assert bridge_profile(a.chair.path) == ([1, 2, 3, 2, 3], {ending: choice})
    assert originals == {p: p.read_bytes() for p in tmp_path.iterdir() if p != a.chair.path}
    private = debrief(LAST_LIGHT, choice)
    assert private[0] == ("sol_weight_wheel" if choice else "sol_weight_steer")
    assert closing_lines(g) == private + REUNIONS[ending]
    for stem in closing_lines(g):
        assert a.chair.result_line() == (stem, 0)
        assert a.chair.transmission() == SCRIPT[stem]
        scene, elapsed = a.chair.result_scene()
        assert scene == ("" if stem in private else ending)
        if stem == REUNIONS[ending][0]:
            assert elapsed == 0
            a.draw()
            a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
            # A queued click, key or controller press must not launch an unseen retry.
            a.event(pg.event.Event(pg.MOUSEBUTTONDOWN, pos=a.buttons[0][0].center, button=1))
            assert a.page == "watch_result" and a.chair.game is g
            a.event(pg.event.Event(pg.JOYBUTTONDOWN, instance_id=1, button=0))
            assert a.page == "watch_result" and a.chair.game is g
            a.event(pg.event.Event(pg.KEYDOWN, key=pg.K_j))
            a.advance(30)
            assert a.page == "watch_result" and not a.controls.held
            assert a.chair.result_line() == (stem, 0)
            a.event(pg.event.Event(pg.WINDOWFOCUSGAINED))
        channel = pg.mixer.Channel(_VOICE)
        assert channel.get_sound() is (None if silent else a.audio.voices[SCRIPT[stem]])
        a.draw()
        a.advance(REPLY_AFTER[stem])
    assert a.chair.transmission() is None
    assert a.chair.result_scene()[0] == ending
    a.draw()
    press(a, "fire")
    assert a.page == "watch" and a.chair.game.flight is g.flight
    assert not a.chair.game.guarded and a.chair.game.ending == ending


def test_branch_cycle_and_standard_cannot_rewrite_either_ending(tmp_path: Path) -> None:
    Replay.from_game(campaign_clear(4, silent=True)).save(tmp_path / "memory-keep.gz")
    a = pilot(tmp_path, ["burn", "keep"])
    press(a, "right")
    a.draw()
    press(a, "fire")
    assert a.chair.game.ending == "burn" and not a.chair.game.recorded
    assert a.chair.game.flight is standard_light()
    run(a, 1, 30)
    assert a.chair.helm == {"burn": 1}
    press(a, "pause")
    press(a, "right")
    a.draw()
    press(a, "fire")
    run(a, 0, 30)
    assert not a.chair.game.ending
    assert closing_lines(a.chair.game) == debrief(LAST_LIGHT, 0)
    assert a.chair.helm == {"burn": 1}
    press(a, "pause")
    press(a, "right")
    assert a.chair.branch == "keep"
    a.settings.story = False
    a.draw()
    press(a, "fire")
    run(a, 0, 30)
    assert a.chair.game.recorded and a.chair.helm == {"burn": 1, "keep": 0}
    a.advance(23)
    assert not a.chair.transmission() and a.chair.result_scene() == ("", 23)
    a.draw()
    press(a, "pause")
    press(a, "left")
    assert a.chair.branch == ""
    press(a, "left")
    assert a.chair.branch == "burn"
    press(a, "fire")
    run(a, 0, 30, skip=3 * HZ)
    assert a.chair.game.failure and a.chair.helm == {"burn": 1, "keep": 0}
    a.draw()
    press(a, "fire")
    run(a, 0, 30, skip=9 * HZ)
    assert a.chair.game.stars == 1
    assert bridge_profile(a.chair.path) == ([1, 2, 3, 2, 3], {"burn": 0, "keep": 0})
    assert App(tmp_path).progress.endings == ["burn", "keep"]


def test_no_ending_never_previews_a_choice_or_creates_one(tmp_path: Path) -> None:
    a = pilot(tmp_path, [])
    press(a, "left")
    a.draw()
    press(a, "fire")
    assert a.chair.game.flight is standard_light() and not a.chair.game.ending
    run(a, 1, 60)
    assert not a.chair.helm and not a.progress.endings
    assert json.loads(a.chair.path.read_text()) == [1, 2, 3, 2, 3]
    press(a, "pause")
    press(a, "pause")
    assert "The Dawn Run" not in a.options()


def test_bad_helm_entries_never_unlock_or_erase_ratings(tmp_path: Path) -> None:
    p = tmp_path / "bridge.json"
    invalid: tuple[object, ...] = (None, [], 1, {"keep": True, "burn": 2, "else": 1})
    for stars in ([1, 2], [1, 1, 2, 2, 3]):
        for bad in invalid:
            p.write_text(json.dumps({"stars": stars, "helm": bad}))
            assert bridge_profile(p) == (stars, {})
    p.write_text('{"stars":[2,3],"helm":{"keep":1}}')
    assert bridge_profile(p) == ([2, 3], {})
