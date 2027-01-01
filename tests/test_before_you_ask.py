"""Play both sides of the private conversation from an existing three-watch save."""

from dataclasses import replace
from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import Progress
from echo.chair import REPLY_AFTER, TITLE, closing_lines
from echo.dialogue import SCRIPT
from echo.replay import Replay
from echo.sim import HUNTER_WINDUP, HZ, NODE_LOCK
from echo.sound import _VOICE
from echo.watch import DECISION
from tests.test_academy import choose
from tests.test_chair import press, run
from tests.test_hunter_glass import unbroken_node
from tests.test_missions import campaign_clear

pytestmark = pytest.mark.usefixtures("desktop")


def pilot(folder: Path, *, nine: bool, hit: bool = True) -> App:
    (folder / "bridge.json").write_text("[2,1,3]")
    Progress(cleared=4, answered=True).save(folder / "campaign.json")
    game = campaign_clear(3, 2) if hit else unbroken_node()
    replace(Replay.from_game(game), after_nine=nine).save(folder / "memory-fracture.gz")
    a = App(folder)
    choose(a, TITLE)
    assert a.selection == 3 and a.options()[3] == "Fracture"
    a.draw()
    return a


@pytest.mark.parametrize(
    ("nine", "choice", "fps"), [(True, 0, 30), (True, 1, 120), (False, 0, 60), (False, 1, 30)]
)
def test_own_flight_and_private_conversation(
    tmp_path: Path, nine: bool, choice: int, fps: int
) -> None:
    a = pilot(tmp_path, nine=nine, hit=choice == 0)
    a.settings.reduced = fps == 30
    a.settings.voice = 0 if fps == 30 else 9
    a.settings.bind(5, pg.K_k)
    a.settings.bind(4, pg.K_j)
    a.mix()
    files = {p: p.read_bytes() for p in tmp_path.iterdir() if p != a.chair.path}
    press(a, "fire")
    g, cursor = a.chair.game, a.chair.cursor
    assert cursor and g.flight and g.recorded and g.nine == nine
    if nine:
        assert a.page == "story" and a.story.spoken == SCRIPT["kit_nine"]
        a.draw()
        a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
        a.advance(21)
        assert not a.story.elapsed
        a.event(pg.event.Event(pg.WINDOWFOCUSGAINED))
        a.advance(4.1)
        assert a.story.spoken == SCRIPT["mara_ask"] and not cursor.game.tick
        if choice:
            press(a, "pause")
        else:
            a.advance(a.story.duration)
    assert a.page == "watch" and g.tick == cursor.game.tick == 0 and "nine" not in a.seen
    run(a, choice, fps, until=NODE_LOCK)
    assert not g.answered and cursor.game.hunter and not cursor.game.hunter.active
    a.draw()
    run(a, choice, fps, until=NODE_LOCK + HUNTER_WINDUP)
    assert g.answered_at == NODE_LOCK + HZ // 2
    assert cursor.game.node_down == (choice == 0)
    assert cursor.game.hunter and cursor.game.hunter.active
    a.draw()
    run(a, choice, fps, until=DECISION)
    assert cursor.game.tick == min(DECISION, g.flight.tick)
    run(a, choice, fps, until=33 * HZ)
    assert g.assignment and g.assignment.order.circuit == choice + 1
    assert a.chair.transmission() == SCRIPT["sol_before_toast" if choice else "sol_before_open"]
    run(a, choice, fps)
    assert a.page == "watch_result" and a.chair.bests == [2, 1, 3, 3]
    assert g.stars == 3 and cursor.game.track == g.flight.track
    assert files == {p: p.read_bytes() for p in tmp_path.iterdir() if p != a.chair.path}
    lines = closing_lines(g)
    assert ("sol_before_nine" in lines) == nine
    assert ("mara_before_outside" in lines) != nine
    assert lines[-1] == ("mara_before_half" if choice else "sol_before_breath")
    for stem in lines:
        assert a.chair.result_line() == (stem, 0)
        assert a.chair.transmission() == SCRIPT[stem]
        channel = pg.mixer.Channel(_VOICE)
        assert channel.get_sound() is (a.audio.voices[SCRIPT[stem]] if fps != 30 else None)
        a.draw()
        a.advance(REPLY_AFTER[stem])
    assert a.chair.transmission() is None
    a.draw()
    assert a.options()[0] == "Next watch"
    press(a, "down")
    press(a, "fire")
    assert a.page == "watch" and a.chair.game.flight is g.flight
    assert a.chair.game.nine == nine and not a.chair.game.answered and not a.chair.game.tick


def test_standard_reprise_and_recording_are_independent(tmp_path: Path) -> None:
    a = pilot(tmp_path, nine=False)
    press(a, "right")
    a.draw()
    press(a, "fire")
    assert a.page == "story" and a.chair.game.nine and not a.chair.game.recorded
    press(a, "pause")
    press(a, "pause")
    choose(a, "Watch list")
    press(a, "left")
    press(a, "fire")
    assert a.page == "watch" and a.chair.game.recorded and not a.chair.game.nine


def test_lost_plot_and_focus_recovery_with_dialogue_off(tmp_path: Path) -> None:
    a = pilot(tmp_path, nine=True)
    a.settings.story = False
    a.draw()
    press(a, "fire")
    assert a.page == "watch" and a.chair.cursor
    run(a, 0, 60, until=13 * HZ, skip=NODE_LOCK + HZ // 2)
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    a.advance(30)
    a.draw()
    assert a.page == "watch_pause" and a.chair.cursor.game.tick == a.chair.game.tick == 13 * HZ
    press(a, "pause")
    a.advance(1.5)
    assert a.page == "watch_result" and a.chair.game.failure == "No strike plotted"
    assert a.chair.bests == [2, 1, 3] and not a.chair.transmission()
    a.draw()
    choose(a, "Retry watch")
    run(a, 1, 60)
    assert a.chair.game.stars == 3 and not a.chair.transmission()
    a.draw()


def test_locked_flashback_does_not_unlock_from_a_recording(tmp_path: Path) -> None:
    Replay.from_game(campaign_clear(3)).save(tmp_path / "memory-fracture.gz")
    a = App(tmp_path)
    choose(a, TITLE)
    choose(a, "Fracture")
    assert a.page == "chair" and 3 not in a.chair.flights
    assert not a.chair.bests and not a.progress.answered
