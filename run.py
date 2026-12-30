"""Launch the game, a guest Dawn Run playtest, or the packaged smoke test."""

import os
import sys
from argparse import ArgumentParser
from collections.abc import Iterator
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter, sleep

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame as pg

from echo.app import TRANSITION, App
from echo.campaign import MISSIONS, Progress
from echo.chair import TITLE
from echo.controls import Settings
from echo.convoy import CONVOY, Convoy
from echo.dawn import TITLE as EPILOGUE
from echo.dialogue import VOICES
from echo.elite import Elite
from echo.graphics import ASSETS, SIZE
from echo.paths import profile_directory
from echo.sim import HZ, REWIND
from echo.trials import Trial


def main(profile: Path, smoke: bool = False) -> None:
    pg.mixer.pre_init(44100, -16, 2, 512)
    pg.init()
    pg.display.set_caption("Starfighter Echo")
    if sys.platform != "darwin":
        pg.display.set_icon(pg.image.load(ASSETS / "icon.png"))
    width, height = pg.display.get_desktop_sizes()[0]
    unit = max(1, min(80, (width - 48) // 16, (height - 90) // 9))
    window = pg.display.set_mode((16 * unit, 9 * unit), pg.RESIZABLE)
    game = App(profile)
    try:
        _loop(game, window, smoke)
    except Exception as error:
        game.diagnostics.stop(error)
        raise
    finally:
        game.diagnostics.stop()


def _smoke_rescue(game: App) -> Iterator[float]:
    """Send default keyboard events through SDL. Yield simulated time for each frame."""
    crossing = 1.05  # Center to a wing, without Focus.

    def key(code: int, down: bool = True) -> None:
        pg.event.post(pg.event.Event(pg.KEYDOWN if down else pg.KEYUP, key=code))

    def tap(code: int) -> None:
        key(code)
        key(code, False)

    def move(direction: int) -> Iterator[float]:
        key(direction)
        yield crossing
        key(direction, False)
        key(pg.K_x)

    yield 0.0
    tap(pg.K_DOWN)
    tap(pg.K_z)
    yield 0.0
    if game.page != "campaign":
        raise RuntimeError("Campaign menu failed")
    tap(pg.K_z)
    yield 0.0
    if game.page != "story" or game.story.clip != "intro":
        raise RuntimeError("Opening scene failed")
    yield game.story.times[-2]  # Load Kit's cockpit sheet before skipping.
    tap(pg.K_ESCAPE)
    yield 0.0
    if game.page != "brief":
        raise RuntimeError("Split Gate briefing failed")

    # Fly left from launch and record the first two seconds of relay fire.
    key(pg.K_z)
    yield from move(pg.K_LEFT)
    yield 18 - crossing
    if game.page != "play" or not game.game.track.volleys or game.game.lit != [True, False]:
        raise RuntimeError("Split Gate left relay failed")
    key(pg.K_r)
    yield REWIND / HZ
    for code in (pg.K_z, pg.K_x, pg.K_r):
        key(code, False)
    yield TRANSITION["lost"]
    if game.page != "lost" or game.game.outcome != "rewind":
        raise RuntimeError("Manual rewind failed")
    recorded = game.game.track
    tap(pg.K_z)
    yield 0.0
    if game.page != "story" or game.story.clip != "echo" or game.story.side != "left":
        raise RuntimeError("Saved echo scene failed")
    tap(pg.K_ESCAPE)
    key(pg.K_z)
    yield from move(pg.K_RIGHT)
    yield 18 - crossing
    if game.game.echoes != (recorded,) or not game.game.opened:
        raise RuntimeError("Split Gate echo link failed")

    # Cross to the center and destroy the turret and core.
    key(pg.K_x, False)
    yield from move(pg.K_LEFT)
    yield 12
    key(pg.K_x, False)
    key(pg.K_z, False)
    yield TRANSITION["won"]
    if game.page != "story" or game.story.clip != "home" or game.game.outcome != "won":
        raise RuntimeError("Split Gate rescue failed")
    tap(pg.K_ESCAPE)
    yield 0.0
    if game.page != "won" or game.flight_no != 2 or game.problem:
        raise RuntimeError(game.problem or "Split Gate debrief failed")
    clear = game.latest
    game.load_profile(game.owner)
    expected = Progress(cleared=1, rewinds=1, first_echo=True)
    if game.progress != expected or clear is None or game.best != clear:
        raise RuntimeError("Could not reload the Split Gate campaign and best replay")


def _smoke(game: App) -> Iterator[float]:
    """Exercise the extracted game without waiting for real-time play."""
    if os.environ.get("SDL_AUDIODRIVER") == "dummy" and not game.audio.enabled:
        raise RuntimeError("The test audio driver failed to initialize")
    if game.audio.enabled and game.audio.voices.keys() != VOICES.keys():
        raise RuntimeError("The application is missing dialogue recordings")
    yield from _smoke_rescue(game)
    game.selection = game.options().index("Flight Academy")
    game.handle("fire")
    yield 0.0
    game.handle("fire")
    yield 1 / 60
    if not game.academy.drill or game.page != "play" or not game.game.tick:
        raise RuntimeError("Flight Academy lesson failed")
    game.academy.hub()
    game.handle("pause")
    game.selection = game.options().index("Challenges")
    game.handle("fire")
    yield 0.0
    game.handle("fire")
    yield 1 / 60
    if not game.challenges.mode or game.page != "play" or not game.game.tick:
        raise RuntimeError("Daily challenge launch failed")
    yield 60
    game.handle("rewind")
    yield 0.0
    game.handle("focus")
    yield 0.0
    if game.page != "timeline":
        raise RuntimeError("Replay timeline failed")
    game.handle("rewind")
    yield 0.0
    if game.page != "takeover" or game.game.outcome == "flying":
        raise RuntimeError("Replay takeover failed")
    Progress(cleared=len(MISSIONS), endings=["burn"]).save(game.progress_path)
    game.load_profile(game.owner)
    if game.progress.endings != ["burn"]:
        raise RuntimeError("Could not reload the saved campaign")
    game.begin(CONVOY)
    yield 12
    game.handle("pause")
    yield 0.0
    game.handle("fire")
    yield 2
    if not isinstance(game.game, Convoy) or not game.game.raiders:
        raise RuntimeError("Convoy launch failed")
    game.start_story("docking", "chapters")
    yield 0.0
    game.goto("title")
    game.selection = game.options().index(EPILOGUE)
    game.handle("fire")
    yield 0.0
    game.handle("focus")
    game.handle("fire")
    yield 0.0
    if game.page != "dawn" or not game.dawn.met_sol:
        raise RuntimeError("Dawn Run boarding or galley visit failed")
    game.handle("pause")
    game.handle("focus")
    game.selection = game.options().index("Echo Trials")
    game.handle("fire")
    yield 0.0
    game.handle("fire")
    yield 1
    if not isinstance(game.game, Trial) or game.page != "play" or not game.game.tick:
        raise RuntimeError("Echo Trials launch failed")
    yield 30
    if game.page != "trial_result":
        raise RuntimeError("Trial time limit failed")
    game.handle("pause")
    game.handle("pause")
    game.selection = game.options().index("Challenges")
    game.handle("fire")
    game.selection = game.options().index("Elite encounters")
    game.handle("fire")
    yield 0.0
    game.handle("fire")
    yield 3
    if not isinstance(game.game, Elite) or not any(u.cover for u in game.game.units):
        raise RuntimeError("Elite shield deployment failed")
    game.load_profile(game.owner)
    game.activate(TITLE)
    yield 0.0
    game.handle("fire")
    yield 2
    game.handle("fire")
    yield 0.0
    if game.page != "watch" or game.chair.game.completed != 1:
        raise RuntimeError("Bridge order failed")


def _loop(game: App, window: pg.Surface, smoke: bool) -> None:
    source = pg.Rect((0, 0), SIZE)
    before = perf_counter()
    deadline = before
    checks = _smoke(game) if smoke else None
    while game.running:
        now = perf_counter()
        if game.page == "play":
            game.diagnostics.record(now - before)
        dest = source.fit(window.get_rect())
        dt = next(checks, None) if checks is not None else min(now - before, 0.1)
        for event in pg.event.get():
            if smoke and event.type in (pg.QUIT, pg.WINDOWCLOSE):
                raise RuntimeError("Smoke test interrupted before completion")
            if smoke and event.type not in (pg.KEYDOWN, pg.KEYUP):
                continue  # A moving mouse or focus change must not steer the scripted flight.
            if event.type in (pg.MOUSEBUTTONDOWN, pg.MOUSEMOTION):
                x, y = event.pos
                event.pos = (
                    (x - dest.x) * SIZE[0] / max(dest.w, 1),
                    (y - dest.y) * SIZE[1] / max(dest.h, 1),
                )
            game.event(event)
        if not game.running:
            break
        if dt is None:
            return
        game.advance(dt)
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
        if smoke:
            continue
        # Carry sub-frame timer error forward so it cannot slow the display clock.
        deadline += 1 / 60
        remaining = deadline - perf_counter()
        if remaining > 0:
            sleep(remaining)
        else:
            deadline = perf_counter()
    if smoke:
        raise RuntimeError("Smoke test interrupted before completion")


def launch(args: list[str]) -> None:
    endings = {"destroy": "burn", "share": "keep"}
    parser = ArgumentParser(allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--smoke-test", action="store_true")
    mode.add_argument(
        "--dawn-playtest",
        choices=endings,
        help="Start at the title with a temporary, muted, completed campaign.",
    )
    options = parser.parse_args(args)
    if not (options.smoke_test or options.dawn_playtest):
        main(profile_directory())
        return

    with TemporaryDirectory() as folder:
        profile = Path(folder)
        if options.dawn_playtest:
            ending = endings[options.dawn_playtest]
            Progress(cleared=len(MISSIONS), endings=[ending]).save(profile / "campaign.json")
            Settings(story=True, music=0, effects=0, voice=0).save(profile / "settings.json")
        main(profile, smoke=options.smoke_test)


if __name__ == "__main__":
    try:
        launch(sys.argv[1:])
    finally:
        pg.quit()
