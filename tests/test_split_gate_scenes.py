"""Staging and continuity across the first mission's three scenes."""

from unittest.mock import patch

import pytest

from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import ORANGE, Canvas, px
from echo.sim import Track
from echo.story import TIMES


@pytest.fixture
def camera(desktop: None) -> Cinema:
    return Cinema(Canvas(), Settings(flashes=0))


def labels(
    camera: Cinema, clip: str, t: float, tracks: tuple[Track, ...] = (), side: str | None = None
) -> dict[str, float]:
    with patch.object(camera.c, "text", wraps=camera.c.text) as text:
        camera.draw(clip, t, tracks, side)
    return {call.args[0]: call.args[1] for call in text.call_args_list}


def test_intro_establishes_the_blockade_then_tracks_the_ferry(camera: Cinema) -> None:
    _, _, passengers, warning, promise, _ = TIMES["intro"]
    for reduced in (False, True):
        camera.settings.reduced = reduced
        assert "LUMEN   /   FINAL EVACUATION" in labels(camera, "intro", 0)
        assert {"SPLIT GATE", "CARRIER", "BLOCKADE ORDER", "All ships return to Lumen."} <= labels(
            camera, "intro", passengers
        ).keys()
        assert camera.c.screen.get_at(px(78, 121))[:3] == ORANGE
        with (
            patch.object(camera, "ferry", wraps=camera.ferry) as ferry,
            patch.object(camera.c, "line", wraps=camera.c.line) as line,
        ):
            assert "TARGET LOCK   /   MARIGOLD" in labels(camera, "intro", warning + 2)
            target = ferry.call_args.args[:2]
            assert any(call.args[1] == target for call in line.call_args_list)

    camera.settings.reduced = False
    with patch.object(camera, "dart", wraps=camera.dart) as fighter:
        assert "KIT   /   ECHO 07" in labels(camera, "intro", promise - 2)
        fighter.assert_called_once()


def test_mara_stops_at_the_interlock_before_kit_replies(camera: Cinema) -> None:
    with patch("echo.bridge.draw_hand") as hand:
        for reduced in (False, True):
            camera.settings.reduced = reduced
            assert {"86", "REVERSE"} <= labels(camera, "home", 12.7).keys()
            grip = hand.call_args.args[1:]
            assert grip[-1] == 0.5
            assert "REVERSE" not in labels(camera, "home", 16.5)
        # In Mara's later account of the same moment, we see her release the lever.
        camera.settings.reduced = False
        start, end = TIMES["ask"][2:4]
        camera.draw("ask", (start + end) / 2)
        assert hand.call_args.args[1:] == pytest.approx(grip)
        camera.draw("ask", end - 0.01)
        assert hand.call_args.args[-1] > 0.99


@pytest.mark.parametrize("reduced", [False, True])
def test_afterimage_distinguishes_saved_wings_from_proposed_flights(
    camera: Cinema, reduced: bool
) -> None:
    camera.settings.reduced = reduced
    at = TIMES["echo"][5]
    saved = (Track(),)
    example = labels(camera, "echo", at, saved)
    assert "EXAMPLE   /   NEW ECHO NEEDED" in example
    assert "NEXT ECHO" in example and "ECHO" not in example
    left = labels(camera, "echo", at, saved, "left")
    right = labels(camera, "echo", at, saved, "right")
    assert left["ECHO"] < 640 < left["YOU"]
    assert right["YOU"] < 640 < right["ECHO"]
    assert labels(camera, "echo", at) == left  # Neutral gallery demonstration.


def test_ferry_passes_the_gate_before_clearance(camera: Cinema) -> None:
    dawn = TIMES["home"][4]
    with patch.object(camera, "ferry", wraps=camera.ferry) as ferry:
        assert "SPLIT GATE" in labels(camera, "home", dawn + 2.5)
        x, _, scale = ferry.call_args.args[:3]
        assert x - 320 * scale < 640 < x
        for reduced in (False, True):
            camera.settings.reduced = reduced
            assert "MARIGOLD THROUGH" in labels(camera, "home", dawn + 4)
            x, _, scale = ferry.call_args.args[:3]
            assert x - 320 * scale > 740
