"""Exercise the guest report without saving a replay or modifying a pilot profile."""

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from echo.app import App
from echo.reports import Report, draw_report, load_report, report_paths
from echo.sim import HZ, Game, Input, Shot
from tests.test_missions import campaign_clear, campaign_inputs


def test_numbered_sessions_preserve_launch_before_quit(tmp_path: Path) -> None:
    folder = tmp_path / "reports"
    assert report_paths(folder) == []
    first = Report(folder)
    first.launch(Game(), False)
    before = first.path.read_bytes()
    second = Report(folder)
    assert first.path.read_bytes() == before
    assert first.path.name == "playtest-0001.json"
    assert second.path.name == "playtest-0002.json"
    (folder / "playtest-backup.json").touch()
    assert report_paths(folder) == [second.path, first.path]
    restored = load_report(first.path)
    assert restored and restored.flights[0].outcome == "incomplete"
    assert not second.flights and not any(second.activities.values())


def test_guest_report_records_elapsed_time_cause_and_link_even_if_ended_early(
    tmp_path: Path,
) -> None:
    report = Report(tmp_path)
    first = Game()
    report.launch(first, False)
    first.bullets.append(Shot(first.pilot.x, first.pilot.y, 0, 0, -1))
    first.step(Input())
    report.finish(first, False, hinted=True)
    # Deliberate rewind with a usable wing.
    recording = Game()
    report.launch(recording, False)
    while recording.outcome == "flying":
        recording.step(campaign_inputs(0, 0, recording.tick))
    report.finish(recording, False)
    # A player visits the Academy before linking, then exits after the link.
    report.academy("lesson")
    report.academy("demo")
    active = Game([recording.track])
    report.launch(active, False)
    while not active.opened and active.outcome == "flying":
        active.step(campaign_inputs(0, 1, active.tick))
    report.finish(active, False)
    saved = load_report(report.path)
    assert saved and saved.activities == {"lesson": 1, "demo": 1, "practice": 0}
    fatal, rewind, linked = saved.flights
    assert (fatal.outcome, fatal.source, fatal.hinted) == ("hit", "shot", True)
    assert (rewind.outcome, rewind.ticks, rewind.usable_wing) == ("rewind", 18 * HZ, "left")
    assert not rewind.academy_used and linked.academy_used
    assert linked.link_tick and linked.link_tick == active.opened == linked.ticks
    assert linked.outcome == "incomplete" and linked.changed_wings
    text = report.path.read_text()
    assert not any(field in text for field in ("inputs", "poses", "keys", "volleys", str(tmp_path)))


@pytest.mark.usefixtures("desktop")
def test_campaign_milestones_exclude_other_levels_and_practice(tmp_path: Path) -> None:
    report = Report(tmp_path)
    report.academy("practice")
    for difficulty, practice in ((1, True), (0, False), (1, False)):
        game = campaign_clear(0, difficulty)
        report.launch(game, practice)
        report.finish(game, practice)
    app = App(tmp_path / "pilot")
    for level in range(3):
        app.selection = level
        with patch.object(app.canvas, "text", wraps=app.canvas.text) as text:
            draw_report(app.ui, report, 1, 1)
        labels = [call.args[0] for call in text.call_args_list]
        assert ("1/1" in labels) == (level == 1)
        assert [s for s in labels if s.startswith("#")] == (["#1"] * 3 if level != 2 else [])
    draw_report(app.ui, None, 1, 2)
    draw_report(app.ui, None, 0, 0)


def test_malformed_results_do_not_change_or_replace_a_guest_session(tmp_path: Path) -> None:
    report = Report(tmp_path)
    report.launch(Game(), False)
    data = json.loads(report.path.read_text())
    bad = {**data, "flights": [{**data["flights"][0], "ticks": -1}]}
    for raw in ("{", "[]", json.dumps(bad), json.dumps({**data, "activities": {}})):
        report.path.write_text(raw)
        assert load_report(report.path) is None
        assert report.path.read_text() == raw
    with pytest.raises(OSError):
        Report(report.path)
