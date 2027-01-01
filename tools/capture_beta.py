"""Run python -m tools.capture_beta from a development checkout to refresh draft stills."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pygame as pg

from echo.app import App
from echo.campaign import Progress
from echo.dawn import TITLE
from echo.sim import HZ
from echo.training import prepared
from tests.test_missions import campaign_inputs
from tests.test_watch import play


def capture(app: App, output: Path) -> None:
    """Render the normal game UI from fixed input sequences on a temporary profile."""
    output.mkdir(parents=True, exist_ok=True)

    def save(name: str) -> None:
        pg.image.save(app.draw(), output / f"Starfighter-Echo-{name}.png")

    app.progress = Progress(cleared=5, endings=["burn"])
    app.settings.voice = 0
    app.mix()
    app.settings.story = False
    for mission, tick, name in ((2, 1978, "01-Link"), (4, 2628, "02-Last-Light")):
        app.goto("title")
        app.begin(mission)
        echoes = prepared(mission, 1)
        app.flight_no = len(echoes)
        app.launch(echoes)
        game = app.game
        for _ in range(tick):
            game.step(campaign_inputs(mission, len(echoes), game.tick))
            app.scene.update(game)
        save(name)

    app.settings.story = True
    for clip, elapsed, name in (("intro", 21.8, "03-Kit"), ("convoy", 2.75, "04-Ferry")):
        app.start_story(clip, "chapters")
        app.story.elapsed = elapsed
        save(name)

    app.chair.launch(1)
    app.chair.game = play(1, until=6 * HZ)
    save("05-Bridge")

    app.goto("title")
    app.activate(TITLE)
    for _ in range(60):
        app.advance(1 / 30)
    save("06-Dawn-Run")


if __name__ == "__main__":
    os.environ.update(SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    pg.init()
    try:
        pg.display.set_mode((1280, 720))
        with TemporaryDirectory() as folder:
            capture(App(Path(folder)), Path("dist/beta7/screenshots"))
    finally:
        pg.quit()
