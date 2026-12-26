"""The campaign films derive their cues and routes from the actual flight."""

from dataclasses import replace

import pygame as pg
import pytest

from echo.cinema import Cinema
from echo.controls import Settings
from echo.graphics import Canvas, px
from echo.sim import BLACKOUT_PULSES, CROSS_START, HUNTER_WINDUP, HZ, Pose, Track
from echo.story import CUES, SIGNALS


def test_demonstrations_match_playable_timing() -> None:
    flashes = SIGNALS["blackout"]
    offset = CROSS_START / HZ - flashes[-1][0]
    assert tuple((round((t + offset) * HZ), round(d * HZ)) for t, d in flashes) == BLACKOUT_PULSES
    cue = {name: t for t, name, _, _ in CUES["fracture"]}
    assert (cue["sweep"] - cue["lock"]) * HZ == HUNTER_WINDUP


@pytest.mark.parametrize(("clip", "time"), [("recorder", 3.6), ("burn", 5.7), ("keep", 11.2)])
def test_memory_shows_the_recorded_route_and_its_cause(
    desktop: None, clip: str, time: float
) -> None:
    camera = Cinema(Canvas(), Settings())
    winner = Track(poses=[Pose()] * 3 * HZ, cause="won")
    echo = Track(poses=[Pose(223, 570)] * HZ, cause="rewind")

    def view(track: Track, at: float = time) -> bytes:
        camera.draw(clip, at, (winner, track), deaths=3, rewinds=7)
        scope = camera.c.screen.subsurface(pg.Rect(px(52, 89), px(696, 399)))
        return pg.image.tobytes(scope, "RGB")

    # Only the interior changes. A difference cannot be due to a different
    # endpoint, elapsed time or lane label.
    turn = replace(echo, poses=[Pose(640, 526)] * (HZ // 2) + echo.poses[HZ // 2 :])
    assert view(echo) != view(turn)
    assert view(echo) != view(replace(echo, cause="hit"))
    if clip == "burn":
        assert view(echo, 7.6) == view(turn, 7.6)
