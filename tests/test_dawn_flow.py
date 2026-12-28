"""Board Marigold through the menus and guide the mailboat with SDL key events."""

from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import ESCORT, Progress
from echo.controls import ACTIONS
from echo.dialogue import DAWN_LINES
from echo.graphics import TEAL, px
from tests.test_academy import choose
from tests.test_app import key, tap

pytestmark = pytest.mark.usefixtures("desktop")
TITLE = "The Dawn Run"


def test_letter_remembers_the_last_ending_and_handles_legacy_saves(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.progress = Progress(
        cleared=5,
        endings=["burn", "keep"],
        deaths=7,
        memories={"burn": [0, 3, 0], "keep": [1, 3, 1]},
    )
    choose(a, TITLE)
    d = a.dawn
    assert "porch light" in d.inscription
    d.drawing = "race"
    assert "Nine" in d.inscription
    a.progress.memories.clear()
    assert "take" in d.inscription and "shake" in d.inscription
    d.drawing = ""
    assert "steady" in d.inscription
    a.progress.deaths = 0
    assert "coffee" in d.inscription


def signal(a: App) -> None:
    g = a.dawn.passage
    fire = a.settings.keys[ACTIONS.index("fire")]
    tap(a, fire)
    assert g.status == "running"
    for frame in range(9 * 60):
        if g.status != "running":
            break
        for action, held in (
            ("left", not g.shared and g.aim > g.target),
            ("right", not g.shared and g.aim < g.target),
            ("fire", g.holding or g.tick >= g.due),
        ):
            if a.controls.down(action) != held:
                key(a, a.settings.keys[ACTIONS.index(action)], held)
        a.advance(1 / 60)
        if frame % 60 == 0:
            a.draw()
    key(a, fire, False)
    assert g.pulses == 3 and g.status == ("next" if g.shared and not g.replaying else "won")
    a.draw()


@pytest.mark.parametrize("ending", ("keep", "burn"))
def test_unskipped_conversations_and_direct_route(tmp_path: Path, ending: str) -> None:
    a = App(tmp_path)
    a.progress = Progress(cleared=5, endings=[ending])
    a.settings.voice = 0
    a.mix()
    choose(a, TITLE)
    d = a.dawn
    heard = []

    def conversation(after: str) -> None:
        for cue in d.lines:
            assert d.phase == "talk" and d.cue == cue
            line = DAWN_LINES[cue]
            duration = d.duration
            assert duration >= a.audio.voices[line].get_length() + 0.37
            assert duration * 19 >= len(line[1]) - 0.001
            a.advance(duration - 0.01)
            assert d.cue == cue and d.phase == "talk"
            a.draw()
            heard.append(cue)
            a.advance(0.02)
        assert d.phase == after

    conversation("deck")
    tap(a, pg.K_RIGHT)
    tap(a, pg.K_z)
    tap(a, pg.K_x)
    assert d.phase == "deck" and not d.drawing
    tap(a, pg.K_RIGHT)
    a.draw()
    tap(a, pg.K_z)
    conversation("passage")
    signal(a)
    if d.shared:
        signal(a)
    a.advance(1.51)
    conversation("letter")
    a.draw()
    tap(a, pg.K_z)
    conversation("done")
    assert ("kit_dawn_once" in heard) == d.shared
    assert ("mara_dawn_first" in heard) != d.shared
    assert heard[-1] == "mara_dawn_sleep"


@pytest.mark.parametrize("ending", ("keep", "burn"))
@pytest.mark.parametrize("source", ("title", "campaign"))
def test_keyboard_epilogue_uses_latest_ending_without_saving(
    tmp_path: Path, ending: str, source: str
) -> None:
    # Kestrel was saved before the player replayed Last Light and changed their mind.
    earlier = "burn" if ending == "keep" else "keep"
    progress = Progress(cleared=5, endings=[earlier, ending], rescue=earlier)
    path = tmp_path / "campaign.json"
    progress.save(path)
    original = path.read_bytes()
    a = App(tmp_path)
    story = source == "title"
    a.settings.story = story
    if source == "campaign":
        a.settings.reduced = a.settings.auto_fire = True
        a.settings.voice = 0
        a.mix()
        choose(a, "Campaign")
        assert a.options().index(TITLE) == a.options().index(ESCORT.name) + 1
    choose(a, TITLE)
    if not story:
        for i, code in enumerate((pg.K_w, pg.K_s, pg.K_a, pg.K_d, pg.K_j, pg.K_k)):
            a.settings.bind(i, code)
    up, down, left, right, fire, focus, _, pause = a.settings.keys
    d = a.dawn
    assert a.page == "dawn" and d.shared == (ending == "keep")
    assert d.room == "galley" and len(d.drawing) == 0
    if story:
        assert d.phase == "talk"
        a.draw()
        tap(a, pause)
        assert d.paused
        a.advance(30)
        tap(a, fire)
        assert not d.paused and d.phase == "talk"
        tap(a, fire)
        tap(a, left)
        tap(a, right)
        tap(a, focus)
    assert d.phase == "deck"
    a.draw()
    tap(a, fire)
    assert d.phase == "talk"
    tap(a, focus)
    assert d.phase == "deck"
    deck = a.draw()
    assert deck.get_at(px(402, 569))[:3] == TEAL
    assert deck.get_at(px(799, 569))[:3] != TEAL
    tap(a, right)
    assert d.room == "window"
    tap(a, fire)
    assert d.phase == "card"
    a.draw()
    tap(a, right)
    assert d.choice == 1
    tap(a, left)
    assert d.choice == 0
    tap(a, down)
    if story:
        tap(a, up)
    tap(a, fire)
    assert d.drawing == ("race" if story else "ride")
    assert d.phase == "talk"
    a.draw()
    tap(a, focus)
    assert d.phase == "deck"
    deck = a.draw()
    assert deck.get_at(px(799, 569))[:3] == TEAL
    tap(a, right)
    assert d.room == "bridge"
    tap(a, fire)
    if story:
        assert d.phase == "talk"
        tap(a, focus)
    assert d.phase == "passage" and d.passage.status == "ready"
    assert d.passage.shared == d.shared
    a.draw()
    signal(a)
    if d.shared:
        assert len(d.passage.recording) == 3
        signal(a)
        assert d.passage.replaying
    assert d.passage.status == "won"
    a.advance(1.6)
    if story:
        assert d.phase == "talk"
        tap(a, focus)
    assert d.phase == "letter"
    a.draw()
    tap(a, fire)
    if story:
        assert d.phase == "talk"
        tap(a, focus)
    assert d.phase == "done"
    a.draw()
    tap(a, fire)
    assert a.page == source
    assert a.progress == progress and not a.game.tick
    assert list(tmp_path.iterdir()) == [path] and path.read_bytes() == original


def test_pause_retry_leave_and_guest_isolation(tmp_path: Path) -> None:
    # A single ending unlocks the ferry even without a Convoy record.
    Progress(cleared=5, endings=["burn"]).save(tmp_path / "campaign.json")
    a = App(tmp_path)
    a.settings.story = False
    choose(a, TITLE)
    tap(a, pg.K_LEFT)
    assert a.dawn.room == "bridge"
    tap(a, pg.K_z)
    tap(a, pg.K_z)
    g = a.dawn.passage
    a.advance(1)
    assert g.status == "running" and g.tick > 0
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    tick = g.tick
    a.advance(30)
    assert a.dawn.paused and g.tick == tick
    a.draw()
    tap(a, pg.K_z)
    assert not a.dawn.paused
    a.advance(3)
    assert g.status == "retry"
    a.draw()
    tap(a, pg.K_z)
    assert g.status == "running" and g.tick == 0
    tap(a, pg.K_ESCAPE)
    assert a.dawn.paused
    tap(a, pg.K_x)
    assert a.page == "title"
    choose(a, TITLE)
    assert a.dawn.phase == "deck" and a.dawn.room == "galley" and not a.dawn.paused
    tap(a, pg.K_ESCAPE)
    tap(a, pg.K_x)
    a.start_guest()
    assert TITLE not in a.options()
    choose(a, "Campaign")
    assert TITLE not in a.options()
    a.end_guest()
    assert a.progress.endings == ["burn"]


def test_manual_preaim_holds_across_start_and_retry(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.progress = Progress(cleared=5, endings=["burn"])
    a.settings.story = False
    choose(a, TITLE)
    for action, code in (("left", pg.K_a), ("right", pg.K_d), ("fire", pg.K_j)):
        a.settings.bind(ACTIONS.index(action), code)
    tap(a, pg.K_a)
    tap(a, pg.K_j)
    g = a.dawn.passage
    tap(a, pg.K_d)
    assert g.status == "ready" and g.aim == 2
    key(a, pg.K_a)
    assert g.aim == 1
    tap(a, pg.K_j)
    a.advance(1)
    assert g.aim == 1
    key(a, pg.K_a, False)
    a.advance(0.5)
    tap(a, pg.K_a)
    tap(a, pg.K_j)
    a.advance(4)
    assert g.status == "retry" and g.aim == 0 and g.pulses == 1
    key(a, pg.K_d)
    assert g.aim == 1
    tap(a, pg.K_j)
    a.advance(2)
    assert g.aim == 1
    tap(a, pg.K_j)
    a.advance(0.1)
    assert g.pulses == 2


@pytest.mark.parametrize("fire", (pg.K_z, pg.K_RETURN))
def test_taps_between_frames_and_focus_loss_during_long_signal(tmp_path: Path, fire: int) -> None:
    a = App(tmp_path)
    a.progress = Progress(cleared=5, endings=["burn"])
    a.settings.story = False
    choose(a, TITLE)
    tap(a, pg.K_LEFT)
    tap(a, fire)
    tap(a, fire)
    g = a.dawn.passage
    tap(a, pg.K_LEFT)
    a.advance(2)
    tap(a, fire)
    a.advance(0.1)
    assert g.pulses == 1 and g.lamp
    a.draw()
    tap(a, pg.K_RIGHT)
    a.advance(2.4)
    tap(a, fire)
    a.advance(0.1)
    assert g.pulses == 2
    tap(a, pg.K_RIGHT)
    a.advance(2.4)
    key(a, fire)
    a.advance(0.25)
    assert g.holding
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    tick = g.tick
    tap(a, pg.K_ESCAPE)
    assert a.dawn.rearm
    still = pg.image.tobytes(a.draw(), "RGB")
    a.advance(5)
    assert tick == g.tick and still == pg.image.tobytes(a.draw(), "RGB")
    key(a, fire)
    a.advance(1)
    assert g.status == "won" and not a.dawn.rearm
