"""Run saved campaign victories and Mara's controls together on an SDL desktop."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.chair import LINE_TIME, REPLY_AFTER, TITLE, closing_lines, debrief
from echo.dialogue import SCRIPT
from echo.replay import Replay
from echo.sim import HZ, LIMIT, Game
from echo.sound import _VOICE
from echo.watch import DECISION, WATCHES
from tests.test_academy import choose
from tests.test_blackout import delayed_clear
from tests.test_chair import press, run
from tests.test_convoy import clear_convoy, solo_convoy
from tests.test_missions import campaign_clear

pytestmark = pytest.mark.usefixtures("desktop")


def recordings(folder: Path, index: int, flight: Game) -> App:
    (folder / "bridge.json").write_text("[3,3,3]")
    clip = ("home", "both", "docking")[index]
    Replay.from_game(flight).save(folder / f"memory-{clip}.gz")
    a = App(folder)
    choose(a, TITLE)
    choose(a, WATCHES[index].title)
    assert a.page == "watch" and a.chair.cursor
    return a


@pytest.mark.parametrize(
    ("index", "variant", "answer", "fps", "stem"),
    [
        (0, False, True, 30, "kit_signal_wave"),
        (0, False, False, 60, "kit_signal_which"),
        (1, False, False, 120, "kit_signal_letgo"),
        (1, True, False, 60, "kit_signal_talking"),
        (2, False, True, 60, "sol_signal_wave"),
        (2, False, False, 30, "sol_signal_again"),
        (2, True, True, 120, "sol_signal_warn"),
        (2, True, False, 60, "sol_signal_scared"),
    ],
)
def test_recorded_route_and_voice_cut(
    tmp_path: Path, index: int, variant: bool, answer: bool, fps: int, stem: str
) -> None:
    if index == 2:
        flight: Game = solo_convoy() if variant else clear_convoy(1)
    else:
        flight = delayed_clear() if variant else campaign_clear(index)
    a = recordings(tmp_path, index, flight)
    files = {p: p.read_bytes() for p in tmp_path.iterdir() if p != a.chair.path}
    a.settings.reduced = fps == 30
    a.settings.voice = 0 if fps == 30 else 9
    a.mix()
    a.settings.bind(4, pg.K_j)
    a.settings.bind(5, pg.K_k)
    g, cursor = a.chair.game, a.chair.cursor
    assert cursor and g.flight and g.flight.track == flight.track
    assert g.flight is not cursor.game and not cursor.game.tick
    choice = int(answer or variant)
    if cue := g.response:
        run(a, choice, fps, until=cue.start - HZ)
        a.draw()
        run(a, choice, fps, until=cue.start)
        assert cursor.game.tick == g.tick and g.can_respond
        a.draw()
        if answer:
            when = g.tick
            press(a, "focus")
            press(a, "release")
            assert g.answered_at == when and g.lamp
            a.draw()
        run(a, choice, fps, until=cue.end)
        a.draw()
    else:
        run(a, choice, fps, until=g.contact - 4)
        assert g.jammed and a.chair.transmission() is None
        run(a, choice, fps, until=g.contact)
        assert not g.jammed and a.chair.transmission() == SCRIPT["mara_back"]
        assert cursor.game.opened == flight.opened
        a.draw()
    run(a, choice, fps, until=LIMIT - HZ)
    assert cursor.game.tick == min(g.tick, flight.tick)
    assert not g.docked
    a.draw()
    run(a, choice, fps)
    assert a.page == "watch_result" and g.stars == 3 and g.answered == answer
    assert g.docked == (index == 2)
    assert cursor.game.track == flight.track and cursor.game.echoes == flight.echoes
    assert not a.game.tick and not a.latest and not a.playback
    assert files == {p: p.read_bytes() for p in tmp_path.iterdir() if p != a.chair.path}

    lines = closing_lines(g)
    assert stem in lines and lines[-1] == debrief(index, choice)[-1]
    a.advance(0.01)
    for name in lines:
        assert a.chair.transmission() == SCRIPT[name]
        channel = pg.mixer.Channel(_VOICE)
        assert channel.get_sound() is (a.audio.voices[SCRIPT[name]] if fps != 30 else None)
        a.draw()
        a.advance(REPLY_AFTER.get(name, LINE_TIME))
    assert not a.chair.transmission()
    a.draw()


def test_switching_sources_unlocks_and_cache_lifetime(tmp_path: Path) -> None:
    path = tmp_path / "memory-home.gz"
    Replay.from_game(campaign_clear(0)).save(path)
    a = App(tmp_path)
    choose(a, TITLE)
    with patch.object(a, "watch_recording", wraps=a.watch_recording) as read:
        press(a, "down")
        press(a, "right")
        a.draw()
        assert not read.called
        press(a, "up")
        a.settings.bind(2, pg.K_a)
        a.settings.bind(3, pg.K_d)
        a.draw()
        a.draw()
        press(a, "left")
        a.draw()
        press(a, "fire")
        assert not a.chair.cursor and not a.chair.game.flight
        press(a, "pause")
        choose(a, "Watch list")
        press(a, "right")
        press(a, "fire")
        assert a.chair.cursor and a.chair.game.flight
        read.assert_called_once_with(0)
    press(a, "pause")
    choose(a, "Watch list")
    press(a, "pause")
    path.write_bytes(b"truncated")
    choose(a, TITLE)
    press(a, "right")
    press(a, "fire")
    assert not a.chair.cursor and not a.chair.standard


def test_interrupt_long_hold_fail_then_retry_without_story(tmp_path: Path) -> None:
    a = recordings(tmp_path, 1, campaign_clear(1))
    a.settings.story = False
    run(a, 1, 60, until=15 * HZ)
    g, cursor = a.chair.game, a.chair.cursor
    assert cursor and g.holding
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    a.advance(4)
    assert a.page == "watch_pause"
    press(a, "pause")
    a.advance(4)
    a.draw()
    assert a.chair.rearm and g.tick == cursor.game.tick == 15 * HZ
    press(a, "focus")
    a.advance(0.1)
    assert cursor.game.tick == g.tick == 15 * HZ + 4
    press(a, "release")
    a.advance(0.1)
    assert g.failure == "Long flash cut short" and a.page == "watch_result"
    assert not a.chair.transmission() and cursor.game.tick == g.tick
    a.draw()
    choose(a, "Retry watch")
    assert a.chair.game.flight is g.flight and a.chair.cursor is not cursor
    assert a.chair.cursor and a.chair.cursor.game.tick == a.chair.game.tick == 0
    run(a, 1, 60)
    assert a.chair.game.stars == 3 and not a.chair.transmission()
    a.draw()


@pytest.mark.parametrize("choice", [0, 1])
def test_late_contact_respects_the_intercom_and_passenger_calls(
    tmp_path: Path, choice: int
) -> None:
    flight = delayed_clear(difficulty=0, fire_at=34 * HZ)
    a = recordings(tmp_path, 1, flight)
    run(a, 0, 120, until=DECISION - 1)
    a.advance(1 / HZ)
    a.advance(8)
    g = a.chair.game
    assert a.chair.cursor and g.tick == a.chair.cursor.game.tick == DECISION
    assert g.jammed and "Still jammed" in g.spec.question
    assert a.chair.transmission() is None
    choose(a, "Keep a reserve" if choice else "Queue the calls")
    run(a, choice, 120, until=g.contact - 1)
    assert a.chair.reply_at and g.jammed
    assert a.chair.transmission() == (SCRIPT["sol_reserve"] if choice else None)
    a.advance(1 / HZ)
    assert not g.jammed
    assert a.chair.transmission() == SCRIPT["sol_reserve" if choice else "mara_back"]
    run(a, choice, 120, until=g.contact + 3 * HZ)
    assert a.chair.transmission() == (None if choice else SCRIPT["sol_calls"])
    run(a, choice, 120)
    assert g.stars == 3
    assert closing_lines(g)[-1] == ("mara_chair_note" if choice else "sol_watch_dog")
