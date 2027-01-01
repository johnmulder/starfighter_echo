"""Mara and Sol share the view after a specific Fracture crossing."""

from unittest.mock import patch

import pygame as pg
import pytest

from echo import watch_finale
from echo.acting import REST, SMILE, WORRIED, actor
from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import ASSETS, Canvas, px
from echo.sim import HZ
from echo.watch import standard_fracture
from echo.watch_finale import draw
from tests.test_hunter_glass import unbroken_node
from tests.test_missions import campaign_clear

pytestmark = pytest.mark.usefixtures("desktop")


def test_preview_and_aftermath_show_one_pilot_and_the_actual_node_result() -> None:
    c = Canvas()
    camera = Cinema(c, Settings(flashes=0))
    flight = campaign_clear(3)
    view = c.screen.subsurface(pg.Rect(px(0, 80), px(1280, 274)))

    def wide(choice: int, t: float) -> bytes:
        draw(camera, flight, choice, t, None, 0, None)
        return pg.image.tobytes(pg.transform.smoothscale(view, (480, 103)), "RGB")

    with (
        patch.object(c, "mono", wraps=c.mono) as label,
        patch.object(camera, "dart", wraps=camera.dart) as pilot,
        patch.object(watch_finale, "actor", wraps=actor) as cast,
    ):
        preview = wide(-1, 6)
        pilot.assert_called_once()
        assert flight.node_down
        assert label.call_args.args[0] == f"NODE HIT  /  CLEAR {flight.tick / HZ:.2f} s"
        assert len({preview, wide(0, 6), wide(1, 6)}) == 3
        assert wide(0, 2) != wide(0, 8)
        assert wide(1, 26) == wide(1, 60)
        flight = unbroken_node()
        assert wide(-1, 6) != preview
        assert label.call_args.args[0] == f"NODE INTACT  /  CLEAR {flight.tick / HZ:.2f} s"
        cast.assert_not_called()


@pytest.mark.parametrize("nine", (False, True))
@pytest.mark.parametrize("choice", (0, 1))
def test_sol_listens_from_the_first_line_and_mara_reacts_to_nine(nine: bool, choice: int) -> None:
    camera = Cinema(Canvas(), Settings(voice=0))
    flight = campaign_clear(3)
    with patch.object(watch_finale, "actor", wraps=actor) as cast:
        for at, who in ((0.5, "MARA"), (3.5, "SOL"), (15.5, "SOL")):
            stem = "mara_before_wrong" if who == "MARA" else "sol_before_nine"
            sample = pg.mixer.Sound(ASSETS / "voices" / f"{stem}.flac")
            draw(camera, flight, choice, at, who, 0.5, sample, nine=nine)
            sol, mara = cast.call_args_list
            assert (sol.args[1], mara.args[1]) == ("SOL", "MARA")
            assert sol.kwargs["sample"] is (sample if who == "SOL" else None)
            assert mara.kwargs["sample"] is (sample if who == "MARA" else None)
            if at < 4:
                assert mara.kwargs["rest"] == (WORRIED if nine else REST)
            else:
                assert sol.kwargs["rest"] == SMILE
                assert mara.kwargs["rest"] == (SMILE if choice == 1 else REST)
            cast.reset_mock()


def test_reduced_motion_holds_the_portraits_and_the_view_without_a_mixer_sample() -> None:
    c = Canvas()
    camera = Cinema(c, Settings(reduced=True))
    flight = standard_fracture()
    view = c.screen.subsurface(pg.Rect(px(0, 80), px(1280, 274)))

    def frame(t: float, nine: bool, speaker: str | None) -> bytes:
        draw(camera, flight, 1, t, speaker, 0.44, None, nine=nine)
        return pg.image.tobytes(view, "RGB")

    first = frame(1, True, "MARA")
    assert frame(17, True, "SOL") == first != frame(1, False, "MARA")
    assert frame(1, True, None) == frame(29, False, None) != first
