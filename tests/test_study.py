"""Synthetic study fixtures exercise aggregation without creating player evidence."""

import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.reports import Flight, Report, load_report
from echo.sim import HZ
from echo.study import gate_window, main, outcome
from echo.version import VERSION
from tests.test_academy import choose
from tests.test_app import tap


@pytest.mark.usefixtures("desktop")
def test_answer_is_optional_and_only_saved_on_finish(tmp_path: Path) -> None:
    app = App(tmp_path)
    choose(app, "Flight Academy")
    choose(app, "Playtests")
    assert app.options()[app.selection] == "Back"
    with patch.object(app.canvas, "text", wraps=app.canvas.text) as text:
        app.draw()
    assert any("Arcade is the default difficulty" in c.args[0] for c in text.call_args_list)
    tap(app, pg.K_z)
    assert app.page == "academy" and not (tmp_path / "playtests").exists()
    choose(app, "Playtests")
    choose(app, "Start guest session")
    assert app.report
    assert app.settings.difficulty == 1 and app.options()[app.selection] == "Launch sortie"
    path = app.report.path
    initial = path.read_bytes()
    for cancel in (pg.K_ESCAPE, pg.K_z):
        choose(app, "End playtest")
        assert app.academy.feedback == ""
        tap(app, pg.K_LEFT)
        assert app.academy.feedback == "clear" and app.selection == 0
        tap(app, cancel)
        assert app.page == "title" and path.read_bytes() == initial
    choose(app, "End playtest")
    tap(app, pg.K_RIGHT)
    assert app.academy.feedback == "controls" and path.read_bytes() == initial
    choose(app, "Finish session")
    app.draw()
    assert app.page == "reports" and app.folder == tmp_path and app.report is None
    report = load_report(path)
    assert report and report.feedback == "controls" and report.build == VERSION
    assert report.system in ("Linux", "macOS", "Windows", "Other")
    tap(app, pg.K_ESCAPE)
    choose(app, "Start guest session")
    choose(app, "End playtest")
    choose(app, "Finish session")
    assert app.academy.view and not app.academy.view.feedback


@pytest.mark.usefixtures("desktop")
def test_failed_answer_restores_owner_and_preserves_original_report(tmp_path: Path) -> None:
    app = App(tmp_path)
    app.start_guest()
    assert app.report
    path = app.report.path
    before = path.read_bytes()
    choose(app, "End playtest")
    tap(app, pg.K_RIGHT)
    with patch.object(Path, "replace", side_effect=OSError):
        choose(app, "Finish session")
    assert "optional answer" in app.problem and app.guest is None and app.folder == tmp_path
    assert path.read_bytes() == before
    assert not path.with_suffix(".tmp").exists()


def test_only_known_fields_are_accepted_for_build_platform_and_answer(tmp_path: Path) -> None:
    report = Report(tmp_path)
    with pytest.raises(ValueError):
        report.answer("personal detail")
    data = json.loads(report.path.read_text())
    for field, value in (
        ("version", True),
        ("system", "desktop name"),
        ("build", None),
        ("build", "1.2.3\nname"),
        ("feedback", "personal detail"),
        ("feedback", []),
    ):
        report.path.write_text(json.dumps({**data, field: value}))
        assert load_report(report.path) is None


LOSS = Flight("Split Gate", "Arcade", False, False, [], outcome="hit", ticks=HZ)
LINK = replace(LOSS, echo_wings=["left"], ticks=20 * HZ, link_tick=18 * HZ)
EXIT = replace(LOSS, outcome="incomplete")
STORY = replace(LINK, difficulty="Story")
STORY_LOSS = replace(LOSS, difficulty="Story")
PRACTICE = replace(LINK, practice=True)


def test_first_flight_milestones_do_not_infer_understanding(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    useful = replace(LOSS, outcome="rewind", usable_wing="right")
    for flights in (
        [useful, useful, replace(LINK, first_wing_hit="right")],
        [replace(LOSS, usable_wing="left"), LINK, useful],
        [replace(useful, usable_wing=""), EXIT],
        [replace(useful, practice=True), LOSS, LOSS, LOSS, useful],
        [STORY, useful],
    ):
        report = Report(tmp_path)
        report.flights = flights
        report.answer("")
    assert main([str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert "manual rewind 2, useful rewind 1, usable wing 2, changed wings 1" in output
    assert "launch 1 0, launch 2 1, launch 3 1, linked without rewind 1" in output
    assert "usable wing after a fatal hit   1" in output
    assert "2/3 evaluable" in output


def test_link_ends_observation_before_a_later_rewind_or_hit(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for result in ("rewind", "hit"):
        report = Report(tmp_path)
        linked = replace(LINK, outcome=result, first_wing_hit="right", usable_wing="right")
        report.flights = [PRACTICE, linked, replace(LOSS, assisted=True)]
        report.answer("")
        assert gate_window(report) == [linked]
    assert main([str(tmp_path)]) == 0
    output = capsys.readouterr().out
    assert "manual rewind 0, useful rewind 0, usable wing 0, changed wings 2" in output
    assert "2/2 evaluable" in output


@pytest.mark.parametrize(
    "flights, expected",
    [
        ([], "no gate"),
        ([PRACTICE, replace(LINK, mission="Blackout")], "no gate"),
        ([STORY], "off Arcade"),
        ([LOSS, STORY, LINK], "mixed"),
        ([STORY, LOSS, LINK], "off Arcade"),
        ([STORY_LOSS, LOSS, LINK], "mixed"),
        ([STORY_LOSS, STORY_LOSS, STORY_LOSS, LINK], "off Arcade"),
        ([STORY_LOSS, replace(LINK, assisted=True)], "assisted"),
        ([LOSS, LOSS, LOSS, replace(LINK, assisted=True)], "missed"),
        ([LOSS, LINK, STORY], "linked"),
        ([PRACTICE, LOSS, LOSS, LINK], "linked"),
        ([EXIT, LOSS, replace(LINK, outcome="incomplete")], "linked"),
        ([LOSS, LOSS], "unresolved"),
        ([EXIT, LOSS, LOSS], "unresolved"),
        ([LOSS, LOSS, LOSS, LINK], "missed"),
        ([PRACTICE, LOSS, LOSS, LOSS], "missed"),
        ([replace(LOSS, assisted=True), LINK], "assisted"),
        ([LINK, replace(LOSS, assisted=True)], "linked"),
        ([replace(PRACTICE, assisted=True), LOSS, LOSS, LOSS], "missed"),
    ],
)
def test_three_campaign_attempts(flights: list[Flight], expected: str, tmp_path: Path) -> None:
    report = Report(tmp_path)
    report.flights = flights
    assert outcome(report) == expected


def test_summarize_groups_by_build_keeps_same_filename_and_counts_each_path_once(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for i, system in enumerate(("Windows", "Linux", "Linux", "macOS", "macOS")):
        report = Report(tmp_path / f"private-{i}")
        report.system = system
        report.flights = [LOSS, LOSS, LINK if i < 4 else LOSS]
        report.answer("link" if i < 2 else "")
    other = Report(tmp_path)
    other.build = "0.1.0"
    other.academy("lesson")
    other.academy("lesson")
    other.academy("demo")
    other.flights = [EXIT]
    other.answer("display")
    renamed = other.path.rename(tmp_path / "renamed.json")
    assert main([str(tmp_path), str(report.path), str(renamed)]) == 0
    output = capsys.readouterr().out
    assert "6 valid, 0 invalid" in output and "private" not in output
    assert f"{VERSION}   /   Sessions 5" in output
    assert "Windows (1)   linked 1" in output and "Linux (2)   linked 2" in output
    assert "macOS (2)   linked 1, missed 1" in output
    assert "4/5 evaluable" not in output and "At or above" not in output
    assert "1/2 evaluable. Insufficient" in output and "2/2 evaluable. Insufficient" in output
    assert output.count("Timing the link   1") == 2 and "0 answered, 2 unanswered" in output
    assert "0.1.0   /   Sessions 1" in output
    assert "unresolved 1" in output and "No evaluable sessions. Insufficient" in output
    assert "lesson 1, demo 1, practice 0" in output
    assert "interrupted campaign launch   1" in output
    assert "Reading the display   1" in output


def test_shortfalls_are_observations_and_invalid_files_are_errors(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main([str(tmp_path)]) == 1
    assert "No valid guest reports" in capsys.readouterr().out
    with patch.object(Path, "is_dir", side_effect=PermissionError):
        assert main([str(tmp_path)]) == 1
    assert "0 valid, 1 invalid" in capsys.readouterr().out
    for i in range(5):
        report = Report(tmp_path)
        report.flights = [LOSS, LOSS, LINK if i < 3 else LOSS]
        report.answer("")
    assert main([str(tmp_path)]) == 0
    assert "3/5 evaluable. Below" in capsys.readouterr().out
    legacy = Report(tmp_path)
    data = json.loads(legacy.path.read_text())
    for field in ("system", "feedback", "build"):
        del data[field]
    legacy.path.write_text(json.dumps({**data, "version": 1}))
    saved = legacy.path.read_bytes()
    (tmp_path / "playtest-invalid.json").write_bytes(b"\xff")
    assert main([str(tmp_path), str(tmp_path / "missing.json")]) == 1
    output = capsys.readouterr().out
    assert "6 valid, 2 invalid" in output and "3/5 evaluable" in output
    assert "Unknown build" in output and "feedback unavailable" in output
    assert legacy.path.read_bytes() == saved


def test_search_does_not_follow_a_report_symlink(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    report = Report(tmp_path)
    folder = tmp_path / "consented"
    folder.mkdir()
    try:
        (folder / report.path.name).symlink_to(report.path)
    except OSError:
        pytest.skip("Symlink creation unavailable on this machine")
    assert main([str(folder)]) == 1
    assert "0 valid, 1 invalid" in capsys.readouterr().out
