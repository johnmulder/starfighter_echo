"""Staging and continuity across the first mission's three scenes."""

from unittest.mock import patch

import pytest

from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import Canvas
from echo.sim import Track
from echo.story import TIMES


@pytest.fixture
def camera(desktop: None) -> Cinema:
    return Cinema(Canvas(), Settings(flashes=0))


def labels(
    camera: Cinema, clip: str, t: float, tracks: tuple[Track, ...] = (), side: str | None = None
) -> dict[str, float]:
    with patch.object(camera.c, "mono", wraps=camera.c.mono) as mono:
        camera.draw(clip, t, tracks, side)
    return {call.args[0]: call.args[1] for call in mono.call_args_list}


def test_intro_establishes_the_blockade_then_tracks_the_ferry(camera: Cinema) -> None:
    _, _, passengers, warning, promise, _ = TIMES["intro"]
    for reduced in (False, True):
        camera.settings.reduced = reduced
        assert {"SPLIT GATE", "CARRIER"} <= labels(camera, "intro", passengers).keys()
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
