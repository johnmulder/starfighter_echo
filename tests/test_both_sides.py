"""Inspect the final film through the same draw path as a laptop player."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo import both_sides
from echo.acting import BLINK, WORRIED
from echo.app import App
from echo.blackout import AFTER_LINK, REVEAL
from echo.cinema import hologram
from echo.graphics import GOLD, TEAL, px
from echo.sim import CROSS_START, HZ, Game, Track
from tests.test_blackout import delayed_clear
from tests.test_missions import campaign_clear, campaign_inputs

pytestmark = pytest.mark.usefixtures("desktop")


def test_screen_crosses_with_kit_then_restores_the_radio(tmp_path: Path) -> None:
    app = App(tmp_path)
    # The mixer meter alone follows wall time.
    app.settings.voice = 0
    app.mix()
    app.game = delayed_clear()
    app.start_story("both", "won")
    film = app.story.crossing
    assert film and not film.example

    def frame(t: float) -> pg.Surface:
        app.story.elapsed = t
        return app.draw()

    # The threshold line changes color on this pilot's actual crossing tick.
    stripe = px(1013, 266)
    assert frame((film.crossed - 1) / HZ).get_at(stripe)[:3] == GOLD
    assert frame(film.crossed / HZ).get_at(stripe)[:3] == TEAL
    # Both movements and lighting repeat after a seek.
    on = pg.image.tobytes(frame(14.25), "RGB")
    frame(app.story.times[5])
    assert pg.image.tobytes(frame(14.25), "RGB") == on
    app.settings.flashes = 0
    assert pg.image.tobytes(frame(14.25), "RGB") != on
    assert frame(14.25).get_at(stripe)[:3] == GOLD
    # Mara releases the lamp and blinks in the silence, before the radio opens.
    with patch.object(both_sides, "_mara", wraps=both_sides._mara) as captain:
        for offset, pose in ((0.1, BLINK), (0.25, WORRIED)):
            frame(film.cross_end / HZ + offset)
            assert captain.call_args.args[-2:] == (None, pose)
            assert app.story.spoken is None
    # The link grows outward, reaching the end of the ruler at the radio cut.
    contact = app.story.times[5]
    end = px(1230, 452)
    assert frame(contact - 1 / HZ).get_at(end)[:3] != TEAL
    assert frame(contact).get_at(end)[:3] == TEAL
    assert app.story.spoken and app.story.spoken[0] == "MARA"
    frame(contact + AFTER_LINK)
    assert app.story.spoken is None


def test_expired_echoes_leave_the_plot_and_third_slot_keeps_its_color(tmp_path: Path) -> None:
    app = App(tmp_path)
    left = campaign_clear(1).echoes[0]
    short = Track(poses=left.poses[:CROSS_START])
    game = Game((short, short, left), mission=1)
    while game.outcome == "flying":
        game.step(campaign_inputs(1, 1, game.tick))
    assert game.outcome == "won"
    app.game = game
    app.start_story("both", "won")
    with patch.object(both_sides, "hologram", wraps=hologram) as ghost:
        for tick, slots in ((CROSS_START, [3, 2, 1]), (CROSS_START + 1, [3])):
            app.story.elapsed = tick / HZ
            ghost.reset_mock()
            app.draw()
            assert [render.args[1] for render in ghost.call_args_list] == slots


def test_missing_record_has_visible_label_and_no_speech_is_cut_off(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.settings.voice = app.settings.effects = 0
    app.mix()
    app.start_story("both", "chapters")
    story = app.story
    assert story.crossing and story.crossing.example
    with patch.object(app.canvas, "mono", wraps=app.canvas.mono) as label:
        app.draw()
        assert any(c.args[0] == "SAMPLE FLIGHT" for c in label.call_args_list)
    # The quiet holds begin only after the whole line, including muted captions.
    for start in story.times[:-1]:
        story.elapsed = start
        line = story.line
        story.elapsed += app.audio.voices[line].get_length()
        assert story.spoken == line
    story.elapsed = story.times[7] + REVEAL
    assert story.spoken is None
    story.elapsed = story.duration - 0.2
    assert story.spoken is None
    app.settings.reduced = True
    story.elapsed = story.times[4]
    frame = app.draw()
    assert frame.get_at(px(1013, 266))[:3] == TEAL
    assert frame.get_at(px(955, 565))[:3] == GOLD
