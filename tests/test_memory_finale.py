"""Last Light keeps the drive's fate out of Mara and Sol's private exchange."""

from unittest.mock import patch

import pygame as pg
import pytest

from echo import bridge, films, watch_finale
from echo.acting import REST, SMILE, WORRIED, actor
from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import ASSETS, Canvas, px
from echo.sim import HZ
from echo.watch_finale import draw
from tests.test_missions import campaign_clear

pytestmark = pytest.mark.usefixtures("desktop")


def test_menu_and_private_view_hold_the_real_clear_then_cut_to_the_drive() -> None:
    c = Canvas()
    camera = Cinema(c, Settings(flashes=0))
    flight = campaign_clear(4, silent=True)
    view = c.screen.subsurface(pg.Rect(px(0, 80), px(1280, 274)))

    def frame(t: float, choice: int, ending: str = "") -> bytes:
        draw(camera, flight, choice, t, None, 0, None, ending=ending)
        return pg.image.tobytes(pg.transform.smoothscale(view, (480, 103)), "RGB")

    with (
        patch.object(c, "mono", wraps=c.mono) as label,
        patch.object(watch_finale, "_trail", wraps=films._trail) as link,
        patch.object(watch_finale, "_release", wraps=watch_finale._release) as release,
        patch.object(watch_finale, "actor", wraps=actor) as cast,
    ):
        menu = frame(6, -1)
        assert len({menu, frame(6, 0), frame(6, 1)}) == 3
        assert label.call_args.args[0] == f"BEACON DOWN   /   {flight.tick / HZ:.2f} s"
        assert frame(0, 1) != frame(12, 1)
        link.assert_not_called()
        release.assert_not_called()
        burn = frame(0, 0, "burn")
        assert label.call_args.args[0] == "DRIVE DESTROYED"
        release.assert_called_once()
        link.assert_not_called()
        assert frame(0, 0, "keep") != burn
        assert label.call_args.args[0] == "DRIVE SHARED"
        assert link.call_count == 2
        for ending in ("", "burn", "keep"):
            assert frame(1, 1, ending) != frame(23, 1, ending) == frame(60, 1, ending)
        cast.assert_not_called()


@pytest.mark.parametrize("choice", (0, 1))
def test_mara_takes_the_call_after_sol_has_the_helm(choice: int) -> None:
    camera = Cinema(Canvas(), Settings(voice=0))
    flight = campaign_clear(4)
    sample = pg.mixer.Sound(ASSETS / "voices" / "kit_count.flac")
    with (
        patch.object(watch_finale, "actor", wraps=actor) as cast,
        patch.object(bridge, "headset", wraps=bridge.headset) as mic,
    ):
        for ending, speaker, start, left_mood, mara_mood in (
            ("", "SOL", 0, REST, WORRIED),
            ("", "MARA", 16, SMILE, REST),
            ("burn", "KIT", 0, WORRIED, WORRIED),
            ("burn", "MARA", 10, REST, REST),
            ("keep", "MARA", 0, WORRIED, WORRIED),
            ("keep", "KIT", 7, REST, WORRIED),
            ("keep", "MARA", 10, REST, SMILE),
        ):
            draw(camera, flight, choice, start + 0.2, speaker, 0.2, sample, ending=ending)
            left, mara = cast.call_args_list
            assert left.args[1] == ("PILOT" if ending else "SOL")
            assert mara.args[1] == "MARA"
            assert left.kwargs["rest"] == left_mood and mara.kwargs["rest"] == mara_mood
            assert left.kwargs["sample"] is (None if speaker == "MARA" else sample)
            assert mara.kwargs["sample"] is (sample if speaker == "MARA" else None)
            assert mic.call_args.args[-1] == (not ending and choice == 1)
            cast.reset_mock()


def test_reduced_motion_keeps_a_distinct_still_for_each_part() -> None:
    c = Canvas()
    camera = Cinema(c, Settings(reduced=True))
    flight = campaign_clear(4)
    view = c.screen.subsurface(pg.Rect(px(0, 80), px(1280, 274)))

    def frame(t: float, who: str, ending: str) -> bytes:
        draw(camera, flight, 0, t, who, 0.5, None, ending=ending)
        return pg.image.tobytes(view, "RGB")

    assert len({frame(1, "MARA", end) for end in ("", "burn", "keep")}) == 3
    for ending in ("", "burn", "keep"):
        who = "KIT" if ending else "SOL"
        assert frame(0.5, who, ending) == frame(16, "MARA", ending)
