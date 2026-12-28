from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

import run
from echo.app import App
from tests.test_app import tap


@pytest.mark.parametrize(("route", "shared"), [("destroy", False), ("share", True)])
def test_dawn_guest_starts_at_title(desktop: None, route: str, shared: bool) -> None:
    def visit(profile: Path, smoke: bool) -> None:
        assert not smoke
        app = App(profile)
        assert app.owner == profile and app.report is None and not app.academy.paths
        assert app.page == "title" and app.selection == 0
        assert app.options()[:3] == ("Replay Last Light", "Campaign", "The Dawn Run")
        assert app.settings.story
        assert app.audio.music == app.audio.effects == app.audio.voice == 0
        tap(app, pg.K_DOWN)
        tap(app, pg.K_DOWN)
        tap(app, pg.K_z)
        assert app.page == "dawn" and app.dawn.phase == "talk"
        assert app.dawn.shared is shared

    with (
        patch.object(Path, "home", side_effect=AssertionError("accessed owner profile")),
        patch.object(run, "main", side_effect=visit) as game,
    ):
        run.launch(["--dawn-playtest", route])
        assert not game.call_args.args[0].exists()


def test_last_light_replay_remains_distinct_from_the_epilogue(
    desktop: None, tmp_path: Path
) -> None:
    app = App(tmp_path)
    app.progress.cleared = 5
    app.progress.endings = ["burn"]
    tap(app, pg.K_z)
    assert app.mission == 4 and app.page == "story" and app.story.clip == "lastlight"


@pytest.mark.parametrize("args", [[], ["other"], ["share", "--smoke-test"]])
def test_invalid_playtest_never_opens_a_profile(args: list[str]) -> None:
    with patch.object(run, "main") as game, pytest.raises(SystemExit) as error:
        run.launch(["--dawn-playtest", *args])
    assert error.value.code == 2
    game.assert_not_called()
