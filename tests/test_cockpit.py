"""Exercise the same cut and line clocks used by the campaign and scene gallery."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import Progress
from echo.cinema import Cinema
from echo.controls import Settings
from echo.dialogue import SCRIPT
from echo.graphics import GOLD, LINE, Canvas, px
from echo.story import PROLOGUE, SIGNALS, TIMES

pytestmark = pytest.mark.usefixtures("desktop")


def frame(screen: pg.Surface) -> bytes:
    film = screen.subsurface(pg.Rect(px(0, 64), px(1280, 458)))
    return pg.image.tobytes(pg.transform.smoothscale(film, (320, 115)), "RGB")


@pytest.mark.parametrize(
    ("clip", "at"),
    [
        ("intro", 21.6),
        ("echo", -PROLOGUE + 1.2),
        ("home", 14.5),
        ("home", 15.94),
        ("graveyard", 9.3),
        ("recorder", 2.2),
        ("fracture", 3.3),
        ("nine", 8.6),
        ("lastlight", 0.72),
        ("burn", 8.3),
        ("keep", 13.1),
        ("convoy", 7.5),
        ("docking", 11.5),
    ],
)
def test_cockpit_cut_is_seekable_and_holds_a_still(clip: str, at: float) -> None:
    camera = Cinema(Canvas(), Settings())

    def view(t: float) -> bytes:
        camera.draw(clip, t)
        return frame(camera.c.screen)

    shot = view(at)
    assert shot != view(at + 0.2)
    assert shot == view(at)
    camera.settings.reduced = True
    assert view(at) == view(at + 0.2)


@pytest.mark.parametrize("clip", ["home", "docking"])
def test_switch_cuts_to_the_wing_on_the_first_flash(clip: str) -> None:
    camera = Cinema(Canvas(), Settings())
    on = SIGNALS[clip][0][0]
    with patch.object(camera, "signal", wraps=camera.signal) as signal:
        camera.draw(clip, on - 1 / 120)
        signal.assert_not_called()
        camera.draw(clip, on)
        signal.assert_called_once()
        assert signal.call_args.args[2:] == (on, clip)
        lit = frame(camera.c.screen)
        camera.settings.flashes = 0
        camera.draw(clip, on)
        assert lit != frame(camera.c.screen)


def test_cockpit_speech_and_listening_survive_focus_loss_and_muting(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.voice = 0
    a.mix()
    a.start_story("intro", "chapters")
    a.story.elapsed = TIMES["intro"][4] + 0.18
    talking = frame(a.draw())
    a.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    a.advance(8)
    assert frame(a.draw()) == talking
    a.event(pg.event.Event(pg.WINDOWFOCUSGAINED))
    a.audio.voices.pop(a.story.line)
    assert frame(a.draw()) != talking

    # Mara's plea is audible, but Kit stays silent until the wing light answers.
    a.start_story("home", "chapters")
    a.story.elapsed = 13.31
    assert a.story.line == SCRIPT["mara_plead"]
    listening = frame(a.draw())
    a.audio.voices.pop(a.story.line)
    assert frame(a.draw()) == listening


def test_older_recorder_uses_its_own_earlier_cut_for_reduced_motion(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.reduced = True
    a.start_story("recorder", "chapters")
    assert a.story.times[1] < TIMES["recorder"][1]
    a.story.elapsed = a.story.times[1] - 0.01
    kit = frame(a.draw())
    a.advance(0.02)
    mara = frame(a.draw())
    assert a.story.line[0] == "MARA" and mara != kit
    a.advance(2)
    assert frame(a.draw()) == mara


def test_every_gallery_preview_stays_on_one_frame_with_reduced_motion(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.progress = Progress(cleared=5, answered=True, endings=["burn", "keep"], rescue="keep")
    a.goto("chapters")
    area = pg.Rect(px(503, 249), px(696, 246))

    def preview(t: float) -> bytes:
        a.page_time = t
        return pg.image.tobytes(a.draw().subsurface(area), "RGB")

    for index, clip in enumerate(a.progress.chapters):
        a.selection = index
        a.settings.reduced = True
        assert preview(0) == preview(1.89) == preview(5.68), clip
        a.settings.reduced = False
        assert preview(0) != preview(1.89), clip


@pytest.mark.parametrize("clip", SIGNALS)
def test_captions_show_the_whole_signal_without_flashes_or_audio(tmp_path: Path, clip: str) -> None:
    a = App(tmp_path)
    a.settings.voice = a.settings.effects = a.settings.flashes = 0
    a.mix()
    a.start_story(clip, "chapters")

    def pattern(t: float) -> list[tuple[int, ...]]:
        a.story.elapsed = t
        screen = a.draw()
        return [screen.get_at(px(x, 565))[:3] for x in (955, 999, 1095)]

    first, second, last = (at for at, _ in SIGNALS[clip])
    assert pattern(first) == [GOLD, LINE, LINE]
    assert pattern(second) == [GOLD, GOLD, LINE]
    assert pattern(last) == [GOLD, GOLD, GOLD]
    assert pattern(first - 0.01) == [LINE, LINE, LINE]
    a.settings.reduced = True
    assert pattern(first - 0.01) == [GOLD, GOLD, GOLD]
