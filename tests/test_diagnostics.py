"""Exercise consent, flight sampling, failure paths and temporary guests."""

import json
from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

import run
from echo.app import App
from echo.diagnostics import Diagnostics
from echo.version import VERSION


def test_disabled_by_default_and_storage_failure(tmp_path: Path) -> None:
    d = Diagnostics(tmp_path / "diagnostics")
    d.record(1)
    d.stop(RuntimeError("private"))
    assert not d.frames and not d.folder.exists()
    d.folder.touch()
    d.start()
    d.stop()
    assert "Could not save" in d.status
    assert not d.active


def test_repeated_confirm_cannot_consent_before_drawing(tmp_path: Path, desktop: None) -> None:
    app = App(tmp_path)
    app.activate("Settings")
    app.selection = app.options().index("Diagnostics")
    for _ in range(2):
        app.event(pg.event.Event(pg.KEYDOWN, key=pg.K_z))
        app.event(pg.event.Event(pg.KEYUP, key=pg.K_z))
    assert app.page == "settings" and not app.diagnostics.active
    assert not app.diagnostics.folder.exists()


def test_pause_consent_and_return(tmp_path: Path, desktop: None) -> None:
    app = App(tmp_path)
    app.launch()
    app.handle("pause")
    app.activate("Settings")
    app.selection = app.options().index("Diagnostics")
    app.draw()
    app.handle("fire")
    app.draw()
    assert not app.diagnostics.active
    app.handle("up")
    app.handle("fire")
    assert app.diagnostics.active
    app.draw()
    app.handle("fire")
    app.handle("pause")
    assert app.page == "pause"
    app.handle("pause")
    assert app.page == "play"
    # Frame intervals are uncapped, even when physics would cap a long frame.
    with (
        patch.object(run, "perf_counter", side_effect=[1.0, 1.02, 1.03, 1.03, 1.23]),
        patch.object(pg.event, "get", side_effect=[[], [pg.event.Event(pg.QUIT)]]),
    ):
        run._loop(app, pg.display.get_surface(), False)
    assert app.diagnostics.frames == 2
    assert app.diagnostics.slow == 1
    app.activate("Settings")
    app.activate("Diagnostics")
    app.handle("fire")
    report = json.loads((tmp_path / "diagnostics/performance.json").read_text())
    assert report["seconds"] == 0.23 and report["longest_ms"] == 210
    assert report["fps"] == 8.7 and report["version"] == VERSION
    assert not App(tmp_path).diagnostics.active
    app.diagnostics.start()
    assert app.diagnostics.fps == app.diagnostics.slow == 0


def test_guest_does_not_inherit_permission_or_results(tmp_path: Path, desktop: None) -> None:
    app = App(tmp_path)
    app.diagnostics.start()
    app.diagnostics.record(0.1)
    app.start_guest()
    app.activate("Settings")
    app.activate("Diagnostics")
    app.draw()
    assert app.options() == ("Back",)
    app.handle("fire")
    assert app.page == "settings" and not app.diagnostics.active
    app.end_guest()
    assert not app.diagnostics.active
    assert (tmp_path / "diagnostics/performance.json").is_file()


@pytest.mark.parametrize("crash", [True, False])
def test_quit_or_crash_after_consent(tmp_path: Path, desktop: None, crash: bool) -> None:
    error = ValueError("Private name /some/secret/path")

    def play(app: App, window: pg.Surface, smoke: bool) -> None:
        app.diagnostics.start()
        app.diagnostics.record(1 / 60)
        if crash:
            raise error

    with patch.object(run, "_loop", play):
        if crash:
            with pytest.raises(ValueError) as caught:
                run.main(tmp_path)
            assert caught.value is error
        else:
            run.main(tmp_path)
    folder = tmp_path / "diagnostics"
    (file,) = folder.iterdir()
    raw = file.read_text()
    report = json.loads(raw)
    assert report["fps"] == 60 and "secret" not in raw and str(tmp_path) not in raw
    if crash:
        assert file.name == "crash.json" and report["error"] == "ValueError"
        assert [module for module, _ in report["stack"]] == ["run"]
    else:
        assert file.name == "performance.json" and "error" not in report
