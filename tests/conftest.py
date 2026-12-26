from collections.abc import Iterator

import pygame as pg
import pytest

from echo.graphics import font


@pytest.fixture(scope="module")
def desktop() -> Iterator[None]:
    with pytest.MonkeyPatch.context() as env:
        env.setenv("SDL_VIDEODRIVER", "dummy")
        env.setenv("SDL_AUDIODRIVER", "dummy")
        pg.mixer.pre_init(44100, -16, 2, 512)
        pg.init()
        pg.display.set_mode((1280, 720))
        yield
        font.cache_clear()
        pg.quit()
