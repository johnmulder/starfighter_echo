"""Staging and continuity across the first mission's three scenes."""

from unittest.mock import patch

import pytest

from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import Canvas
from echo.story import TIMES


@pytest.fixture
def camera(desktop: None) -> Cinema:
    return Cinema(Canvas(), Settings(flashes=0))


def labels(camera: Cinema, clip: str, t: float, side: str | None = None) -> set[str]:
    with patch.object(camera.c, "mono", wraps=camera.c.mono) as mono:
        camera.draw(clip, t, side=side)
    return {call.args[0] for call in mono.call_args_list}


def test_intro_establishes_the_blockade_then_tracks_the_ferry(camera: Cinema) -> None:
    _, _, passengers, warning, promise, _ = TIMES["intro"]
    for reduced in (False, True):
        camera.settings.reduced = reduced
        assert {"SPLIT GATE", "CARRIER"} <= labels(camera, "intro", passengers)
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
