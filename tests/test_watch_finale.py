"""Check the strip of the animated debrief visible above the watch results."""

from unittest.mock import patch

import pygame as pg
import pytest

from echo import watch_finale
from echo.acting import actor
from echo.cinema import Cinema
from echo.controls import Settings
from echo.escort_art import MINT
from echo.graphics import ASSETS, Canvas, px
from echo.sim import HZ, Game
from echo.watch_finale import draw
from tests.test_blackout import delayed_clear
from tests.test_convoy import clear_convoy, solo_convoy
from tests.test_missions import campaign_clear

pytestmark = pytest.mark.usefixtures("desktop")


@pytest.mark.parametrize("watch", (0, 1, 2))
def test_results_animate_and_hold_the_actual_clear(watch: int) -> None:
    c = Canvas()
    camera = Cinema(c, Settings(flashes=0))
    flight = solo_convoy() if watch == 2 else campaign_clear(watch)
    view = c.screen.subsurface(pg.Rect(px(0, 80), px(1280, 274)))

    def frame(t: float, choice: int = 0, speaker: str | None = "MARA") -> bytes:
        draw(camera, flight, choice, t, speaker, t, None)
        return pg.image.tobytes(pg.transform.smoothscale(view, (480, 103)), "RGB")

    first = frame(0.2)
    assert frame(2.7) != first == frame(0.2)
    assert frame(0.2, 1) != first
    wide = frame(16, speaker=None)
    assert frame(26, speaker=None) == wide != frame(16)
    camera.settings.reduced = True
    assert frame(0.2) == frame(2.7)
    assert frame(0.2, speaker=None) == frame(26, speaker=None)


def test_end_cards_report_recorded_timing_and_real_hull() -> None:
    c = Canvas()
    camera = Cinema(c, Settings())
    gate = campaign_clear(0)
    late = delayed_clear()
    assert late.opened
    with patch.object(c, "mono", wraps=c.mono) as label:
        draw(camera, gate, 0, 1.3, None, 0, None)
        assert label.call_args.args[0] == f"1 ECHO   /   {gate.tick / HZ:.2f} s"
        draw(camera, late, 0, 1.3, None, 0, None)
        assert label.call_args.args[0] == f"RADIO LIVE   /   {late.opened / HZ:.2f} s"
    for escort in (solo_convoy(), clear_convoy(1)):
        draw(camera, escort, 1, 6, "SOL", 1.2, None)
        for i in range(escort.max_hull):
            filled = c.screen.get_at(px(607 + i * 24, 320))[:3] == MINT
            assert filled == (i < escort.hull)


def test_only_the_speaker_moves_with_the_voice_sample() -> None:
    c = Canvas()
    camera = Cinema(c, Settings())
    sample = pg.mixer.Sound(ASSETS / "voices" / "kit_count.flac")
    gate = campaign_clear(0)

    def portraits(flight: Game, who: str, voice: pg.mixer.Sound | None) -> list[bytes]:
        draw(camera, flight, 0, 1.4, who, 0.12, voice)
        return [
            pg.image.tobytes(c.screen.subsurface(pg.Rect(px(x, 96), px(310, 244))), "RGB")
            for x in (0, 970)
        ]

    for flight, speaker in ((gate, "KIT"), (gate, "MARA"), (solo_convoy(), "SOL")):
        talking = portraits(flight, speaker, sample)
        silent = portraits(flight, speaker, None)
        side = int(speaker == "MARA")
        assert talking[side] != silent[side]
        assert talking[1 - side] == silent[1 - side]


def test_camera_waits_for_the_next_line_to_cut_to_sol() -> None:
    camera = Cinema(Canvas(), Settings())
    gate = campaign_clear(0)
    with patch.object(watch_finale, "actor", wraps=actor) as cast:
        draw(camera, gate, 0, 5.85, "MARA", 2.75, None)
        assert cast.call_args_list[0].args[1] == "PILOT"
        draw(camera, gate, 0, 4.60, "SOL", 0, None)
        assert cast.call_args_list[2].args[1] == "SOL"
