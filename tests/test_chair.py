"""Fly the bridge from the title screen via SDL without changing Kit's profile."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import Progress
from echo.chair import (
    LINE_TIME,
    REPLY_AFTER,
    REUNIONS,
    TITLE,
    TRANSMISSIONS,
    closing_lines,
    debrief,
    records,
)
from echo.controls import ACTIONS
from echo.dialogue import BRIDGE_LINES, SCRIPT
from echo.sim import HZ, LIMIT
from echo.sound import _VOICE
from echo.watch import WATCHES
from tests.test_academy import choose
from tests.test_app import key, tap
from tests.test_watch import command

pytestmark = pytest.mark.usefixtures("desktop")


def press(a: App, action: str) -> None:
    if action in ("focus", "release"):
        key(a, a.settings.keys[ACTIONS.index("focus")], action == "focus")
    else:
        tap(a, a.settings.keys[ACTIONS.index(action)])


def run(a: App, choice: int, fps: int, until: int = LIMIT, skip: int = -1) -> None:
    g = a.chair.game
    last = -1
    for _ in range(75 * fps):
        if a.page == "assignment":
            a.draw()
            a.advance(10)
            assert g.tick == 28 * HZ
            if choice:
                press(a, "down")
            press(a, "fire")
            if a.settings.story:
                assert a.chair.transmission() == SCRIPT[g.spec.paths[choice].command]
        if g.tick >= until or a.page != "watch":
            return
        if last != g.tick:
            last = g.tick
            if (action := command(g, choice)) and g.tick != skip:
                a.draw()
                press(a, action)
        a.advance(1 / fps)
    pytest.fail("Watch did not reach the expected ship time")


@pytest.mark.parametrize(("fps", "choice"), [(30, 0), (60, 1), (120, 0)])
def test_keyboard_route_and_reload(tmp_path: Path, fps: int, choice: int) -> None:
    path = tmp_path / "campaign.json"
    Progress(cleared=5, endings=["keep"], rescue="keep").save(path)
    before = path.read_bytes()
    a = App(tmp_path)
    a.settings.reduced = fps == 30
    a.settings.auto_fire = fps == 60
    a.settings.story = fps != 120
    a.settings.voice = 0 if fps == 30 else 9
    a.mix()
    choose(a, TITLE)
    if fps == 60:
        for i, code in enumerate((pg.K_w, pg.K_s, pg.K_a, pg.K_d, pg.K_j, pg.K_k)):
            a.settings.bind(i, code)
    for index, spec in enumerate(WATCHES):
        assert a.page == "chair" and a.options()[a.selection] == spec.title
        a.draw()
        press(a, "fire")
        assert a.page == "watch"
        run(a, choice, fps)
        a.draw()
        g = a.chair.game
        assert a.page == "watch_result" and g.stars == 3 and g.choice == choice
        assert g.pulses == (3 if index == 1 else 0)
        assert g.tick == LIMIT and g.docked == (index == 2)
        assert a.chair.bests == [3] * (index + 1)
        if a.settings.story:
            for line in closing_lines(g):
                assert a.chair.transmission() == SCRIPT[line]
                a.draw()
                a.advance(REPLY_AFTER.get(line, LINE_TIME))
        assert a.chair.transmission() is None
        if index + 1 < len(WATCHES):
            press(a, "fire")
    press(a, "pause")
    press(a, "pause")
    assert a.page == "title" and a.options()[a.selection] == TITLE
    assert path.read_bytes() == before and not a.game.tick
    assert sorted(p.name for p in tmp_path.iterdir()) == ["bridge.json", "campaign.json"]
    b = App(tmp_path)
    choose(b, TITLE)
    assert b.chair.bests == [3] * len(WATCHES) and b.selection == 4


def test_bridge_decision_only_pauses_mixer_channels(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.story = False
    choose(a, TITLE)
    press(a, "fire")
    with patch("echo.sound.mixer.music") as stream:
        run(a, 0, 120, until=29 * HZ)
        assert a.page == "watch" and a.chair.game.choice == 0
        stream.pause.assert_not_called()
        stream.unpause.assert_not_called()
        stream.stop.assert_not_called()
        stream.play.assert_not_called()


def test_retry_pausing_locked_routes_and_guest(tmp_path: Path) -> None:
    a = App(tmp_path)
    choose(a, TITLE)
    choose(a, "Blackout")
    assert a.page == "chair"
    choose(a, "Split Gate")
    a.advance(3)
    tap(a, pg.K_RIGHT)
    tap(a, pg.K_z)
    assert a.chair.game.feedback == "Switch to Navigation"
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    assert a.page == "watch_pause"
    a.advance(60)
    assert a.chair.game.tick == 3 * HZ
    choose(a, "Resume")
    tap(a, pg.K_ESCAPE)
    choose(a, "Restart watch")
    assert a.chair.game.tick == 0
    a.advance(27)
    assert a.page == "watch_result" and a.chair.game.status == "lost" and not a.chair.path.exists()
    choose(a, "Retry watch")
    run(a, 0, 60)
    choose(a, "Retry watch")
    run(a, 0, 60, skip=11 * HZ)
    assert a.chair.game.stars == 1 and records(a.chair.path) == [3]
    choose(a, "Watch list")
    choose(a, "Blackout")
    run(a, 0, 60, until=15 * HZ)
    assert a.chair.game.holding
    a.draw()
    a.event(pg.event.Event(pg.JOYDEVICEREMOVED, instance_id=1))
    tap(a, pg.K_ESCAPE)
    a.advance(5)
    a.draw()
    assert a.chair.rearm and a.chair.game.tick == 15 * HZ
    press(a, "focus")
    a.advance(3)
    press(a, "release")
    assert a.chair.game.pulses == 3 and a.page == "watch"
    tap(a, pg.K_ESCAPE)
    choose(a, "Watch list")
    tap(a, pg.K_ESCAPE)
    a.start_guest()
    assert a.chair.bests == []
    choose(a, TITLE)
    press(a, "fire")
    run(a, 0, 60, skip=3 * HZ)
    assert records(a.chair.path) == [1]
    a.end_guest()
    assert a.chair.bests == [3]


def test_bad_records_and_save_error_are_local(tmp_path: Path) -> None:
    path = tmp_path / "bridge.json"
    for invalid in ("{", "null", "[true]", "[4]", "[3,1,1,3,2,1]"):
        path.write_text(invalid)
        assert not records(path)
    a = App(tmp_path)
    choose(a, TITLE)
    press(a, "fire")
    a.chair.path = path / "unwritable"
    run(a, 0, 30)
    assert a.chair.bests == [3] and "bridge" in a.problem
    assert path.read_text() == "[3,1,1,3,2,1]"


def test_docking_panel_tracks_power_and_alignment(tmp_path: Path) -> None:
    (tmp_path / "bridge.json").write_text("[2,2]")
    a = App(tmp_path)
    choose(a, TITLE)
    press(a, "fire")
    run(a, 1, 60, until=56 * HZ)
    assert a.page == "watch" and not a.options()
    g = a.chair.game
    g.power[g.selected] = 21 * HZ
    press(a, "fire")
    assert g.feedback == "Keep charging"
    a.draw()
    a.advance(1)
    press(a, "fire")
    assert g.docked
    a.draw()
    a.advance(3)
    assert a.page == "watch_result" and g.stars == 3

    choose(a, "Retry watch")
    run(a, 1, 60, until=56 * HZ)
    press(a, "fire")
    assert a.chair.game.feedback == "Wait for center"
    a.draw()
    a.advance(4)
    assert a.chair.game.status == "lost" and not a.chair.game.docked


def test_crew_recordings_and_intercom_timing(tmp_path: Path) -> None:
    a = App(tmp_path)
    heard = set()
    for i, cues in enumerate(TRANSMISSIONS):
        for start, end, stem in cues:
            # Even without the slowdown at the lamp, leave room for the next cue.
            assert a.audio.voices[SCRIPT[stem]].get_length() + 0.2 < end - start
            heard.add(stem)
        for choice, path in enumerate(WATCHES[i].paths):
            heard.update(debrief(i, choice))
            heard.update(debrief(i, choice, nine=True))
            heard.update((path.command, path.reply))
    assert debrief(1, 0) == ("sol_watch_dog",)
    assert debrief(1, 1) == ("mara_chair_note",)
    for stem, duration in REPLY_AFTER.items():
        gap = duration - a.audio.voices[SCRIPT[stem]].get_length()
        assert 0.2 < gap < 0.5, stem
    for reunion in REUNIONS.values():
        heard.update(reunion)
    assert set(BRIDGE_LINES) <= heard
    choose(a, TITLE)
    press(a, "fire")
    a.advance(0.1)
    channel = pg.mixer.Channel(_VOICE)
    assert channel.get_sound() is a.audio.voices[SCRIPT["sol_online"]]
    press(a, "pause")
    choose(a, "Watch list")
    assert not channel.get_busy()
    a.settings.voice = 0
    a.mix()
    press(a, "fire")
    a.advance(0.1)
    assert not channel.get_busy() and a.chair.transmission() == SCRIPT["sol_online"]


def test_sol_waits_for_the_order_and_never_confirms_a_miss(tmp_path: Path) -> None:
    a = App(tmp_path)
    choose(a, TITLE)
    for attempt in range(2):
        press(a, "fire")
        run(a, 0, 60, until=33 * HZ, skip=32 * HZ)
        assert a.chair.transmission() is None
        if not attempt:
            a.advance(4)
            assert a.page == "watch_result" and a.chair.transmission() is None
            choose(a, "Watch list")
    press(a, "fire")
    a.advance(0.1)
    assert a.chair.transmission() == SCRIPT["sol_search"]
    press(a, "pause")
    a.advance(5)
    press(a, "pause")
    assert a.chair.transmission() == SCRIPT["sol_search"]
    a.advance(LINE_TIME)
    assert a.chair.transmission() is None
