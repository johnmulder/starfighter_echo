"""Check briefing timing and the recorded routes in story scenes."""

from dataclasses import replace
from math import dist
from unittest.mock import patch

import pygame as pg
import pytest

from echo import films
from echo.cinema import Cinema, blockade_seal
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


def test_vault_takes_kits_recorder_before_the_flight_plan(desktop: None) -> None:
    camera = Cinema(Canvas(), Settings(flashes=0))
    with patch.object(films, "_trail", wraps=films._trail) as tow:
        gaps = []
        for t in (9.65, 10.7, 11.7, 9.65):
            camera.draw("graveyard", t)
            recorder, vault = tow.call_args.args[1:3]
            gaps.append(dist(recorder, vault))
        assert gaps[0] == gaps[-1] and gaps[0] > gaps[1] > 1 > gaps[2]


@pytest.mark.parametrize("reduced", [False, True])
def test_blockade_mark_follows_the_stolen_signal(desktop: None, reduced: bool) -> None:
    camera = Cinema(Canvas(), Settings(reduced=reduced, flashes=0))
    for clip, t in (
        ("blackout", 5.9),
        ("graveyard", 10.7),
        ("recorder", 10.8),
        ("fracture", 2.1),
        ("lastlight", 2.8),
    ):
        with patch.object(films, "blockade_seal", wraps=blockade_seal) as seal:
            camera.draw(clip, t)
            seal.assert_called_once()
            _, x, y = seal.call_args.args
            assert 19 < x < 1261 and 83 < y < 504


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
