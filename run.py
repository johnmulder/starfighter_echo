"""Launch the game or run a smoke test with a temporary profile."""

import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame as pg

from echo.app import App
from echo.campaign import Progress
from echo.chair import TITLE
from echo.convoy import CONVOY, Convoy
from echo.dawn import TITLE as EPILOGUE
from echo.dialogue import VOICES
from echo.elite import Elite
from echo.graphics import SIZE
from echo.trials import Trial


def main(profile: Path, smoke: bool = False) -> None:
    pg.mixer.pre_init(44100, -16, 2, 512)
    pg.init()
    pg.display.set_caption("Starfighter Echo")
    width, height = pg.display.get_desktop_sizes()[0]
    unit = max(1, min(80, (width - 48) // 16, (height - 90) // 9))
    window = pg.display.set_mode((16 * unit, 9 * unit), pg.RESIZABLE)
    source = pg.Rect((0, 0), SIZE)
    game = App(profile)
    before = perf_counter()
    deadline = before
    if smoke:
        game.settings.story = True
        if game.audio.enabled and game.audio.voices.keys() != VOICES.keys():
            raise RuntimeError("The application is missing dialogue recordings")
    frame = 0
    while game.running:
        now = perf_counter()
        dest = source.fit(window.get_rect())
        if smoke:
            if frame == 1:
                pg.event.post(pg.event.Event(pg.KEYDOWN, key=pg.K_DOWN))
                pg.event.post(pg.event.Event(pg.KEYUP, key=pg.K_DOWN))
            if frame == 4 and game.page != "campaign":
                raise RuntimeError("Campaign menu failed")
            if frame in (2, 4, 9):
                pg.event.post(pg.event.Event(pg.KEYDOWN, key=game.settings.keys[4]))
            if frame in (3, 5):
                pg.event.post(pg.event.Event(pg.KEYUP, key=game.settings.keys[4]))
            if frame == 6:
                if game.page != "story" or game.story.clip != "intro":
                    raise RuntimeError("Opening scene failed")
                pg.event.post(pg.event.Event(pg.KEYDOWN, key=game.settings.keys[7]))
                pg.event.post(pg.event.Event(pg.KEYUP, key=game.settings.keys[7]))
            if frame == 36:
                if not game.game.track.volleys or not game.game.tick:
                    raise RuntimeError("Launch or fire failed")
                game.event(pg.event.Event(pg.KEYUP, key=game.settings.keys[4]))
                game.goto("title")
                game.selection = game.options().index("Flight Academy")
                game.handle("fire")
                game.draw()
                game.handle("fire")
                game.advance(1 / 60)
                game.draw()
                if not game.academy.drill or game.page != "play" or not game.game.tick:
                    raise RuntimeError("Flight Academy lesson failed")
                game.academy.hub()
                game.handle("pause")
                game.selection = game.options().index("Challenges")
                game.handle("fire")
                game.draw()
                game.handle("fire")
                game.advance(1 / 60)
                game.draw()
                if not game.challenges.mode or game.page != "play" or not game.game.tick:
                    raise RuntimeError("Daily challenge launch failed")
                game.advance(60)
                game.handle("rewind")
                game.draw()
                game.handle("focus")
                game.draw()
                if game.page != "timeline":
                    raise RuntimeError("Replay timeline failed")
                game.handle("rewind")
                game.draw()
                if game.page != "takeover" or game.game.outcome == "flying":
                    raise RuntimeError("Replay takeover failed")
                game.load_profile(profile)
                game.progress = Progress(cleared=5, endings=["burn"])
                game.begin(CONVOY)
                game.advance(12)
                game.draw()
                game.handle("pause")
                game.draw()
                game.handle("fire")
                game.advance(2)
                game.draw()
                if not isinstance(game.game, Convoy) or not game.game.raiders:
                    raise RuntimeError("Convoy launch failed")
                game.start_story("docking", "chapters")
                game.draw()
                game.goto("title")
                game.selection = game.options().index(EPILOGUE)
                game.handle("fire")
                game.draw()
                game.handle("focus")
                game.handle("fire")
                game.draw()
                if game.page != "dawn" or not game.dawn.met_sol:
                    raise RuntimeError("Dawn Run boarding or galley visit failed")
                game.handle("pause")
                game.handle("focus")
                game.selection = game.options().index("Echo Trials")
                game.handle("fire")
                game.draw()
                game.handle("fire")
                game.advance(1)
                game.draw()
                if not isinstance(game.game, Trial) or game.page != "play" or not game.game.tick:
                    raise RuntimeError("Echo Trials launch failed")
                game.advance(30)
                game.draw()
                if game.page != "trial_result":
                    raise RuntimeError("Trial time limit failed")
                game.handle("pause")
                game.handle("pause")
                game.selection = game.options().index("Challenges")
                game.handle("fire")
                game.selection = game.options().index("Elite encounters")
                game.handle("fire")
                game.draw()
                game.handle("fire")
                game.advance(3)
                game.draw()
                if not isinstance(game.game, Elite) or not any(u.cover for u in game.game.units):
                    raise RuntimeError("Elite shield deployment failed")
                game.load_profile(profile)
                game.activate(TITLE)
                game.draw()
                game.handle("fire")
                game.advance(2)
                game.handle("fire")
                game.draw()
                if game.page != "watch" or game.chair.game.completed != 1:
                    raise RuntimeError("Bridge order failed")
                break
        for event in pg.event.get():
            if event.type in (pg.MOUSEBUTTONDOWN, pg.MOUSEMOTION):
                x, y = event.pos
                event.pos = (
                    (x - dest.x) * SIZE[0] / max(dest.w, 1),
                    (y - dest.y) * SIZE[1] / max(dest.h, 1),
                )
            game.event(event)
        if not game.running:
            break
        game.advance(min(now - before, 0.1))
        before = now
        pg.mouse.set_visible(game.page not in ("play", "takeover", "watch"))
        screen = game.draw()
        if dest.w and dest.h:
            if dest.size != window.get_size():
                window.fill((0, 0, 0))
            if dest.size == SIZE:
                window.blit(screen, dest)
            else:
                pg.transform.smoothscale(screen, dest.size, window.subsurface(dest))
        pg.display.flip()
        frame += 1
        # Carry sub-frame timer error forward so it cannot slow the display clock.
        deadline += 1 / 60
        remaining = deadline - perf_counter()
        if remaining > 0:
            sleep(remaining)
        else:
            deadline = perf_counter()


if __name__ == "__main__":
    try:
        if "--smoke-test" in sys.argv:
            with TemporaryDirectory() as folder:
                main(Path(folder), smoke=True)
        else:
            main(Path.home() / "Library" / "Application Support" / "Starfighter Echo")
    finally:
        pg.quit()
