"""The talking cels follow the scene clock, even with voice muted."""

from pathlib import Path

import pygame as pg
import pytest

from echo.acting import BLINK, OPEN, PARTED, REST, SMILE, WORRIED, actor, expression
from echo.app import App
from echo.dialogue import SCRIPT
from echo.graphics import Canvas

pytestmark = pytest.mark.usefixtures("desktop")


@pytest.mark.parametrize("person", ["KIT", "MARA", "SOL", "PILOT"])
def test_cast_has_distinct_poses_and_stable_reduced_motion(person: str) -> None:
    c = Canvas()

    def shot(t: float, pose: int, reduced: bool) -> bytes:
        c.screen.fill("black")
        actor(c, person, 240, 0, 320, t, rest=pose, reduced=reduced)
        crop = c.screen.subsurface((120, 0, 480, 480))
        assert crop.get_at((0, 0))[:3] == (0, 0, 0)
        return pg.image.tobytes(pg.transform.smoothscale(crop, (80, 80)), "RGB")

    assert len({shot(1, pose, True) for pose in range(6)}) == 6
    assert shot(0, WORRIED, True) == shot(4, WORRIED, True)
    assert shot(2, BLINK, False) != shot(2, REST, False)
    if person == "MARA":
        assert shot(1.75, REST, False) == shot(1.75, BLINK, False)


def test_performance_uses_recorded_samples_without_playing_audio(tmp_path: Path) -> None:
    a = App(tmp_path)
    a.settings.voice = 0
    a.mix()
    sound = a.audio.voices[SCRIPT["kit_dawn_coffee"]]
    frames = {expression(sound, i / 12, SMILE, False) for i in range(36)}
    assert {SMILE, REST, PARTED, OPEN} <= frames
    assert expression(sound, 0.55, WORRIED, True) == WORRIED
    assert expression(sound, 3, SMILE, False) == SMILE
    assert expression(None, 0.5, REST, False) == REST
