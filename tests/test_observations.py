"""Exercise the host sheet with synthetic rows and temporary guest reports."""

import csv
from pathlib import Path
from unittest.mock import patch

import pytest

from echo.observations import main
from echo.reports import Flight, Report

BUILD = "1.0.0-beta.2"
PREVIEW = {"group": "preview", "system": "", "handout_version": "", "install_result": ""}


@pytest.fixture
def pilot(tmp_path: Path) -> dict[str, str]:
    report = Report(tmp_path / "001")
    report.build = BUILD
    report.system = "macOS"
    report.answer("")
    return {
        "session_code": "001",
        "group": "pilot",
        "build": BUILD,
        "handout_version": BUILD,
        "system": "macOS",
        "first_time": "yes",
        "notes_consent": "yes",
        "coached": "no",
        "install_result": "ok",
        "local_report_consent": "yes",
        "private_share_consent": "yes",
        "report_file": report.path.relative_to(tmp_path).as_posix(),
        "prompted_armor_response": "Secret quote,\nsecond line",
    }


def _sheet(folder: Path, *rows: dict[str, str]) -> Path:
    template = Path(__file__).parents[1] / "playtest-sheet.csv"
    path = folder / "confidential.csv"
    with (
        template.open(encoding="utf-8", newline="") as source,
        path.open("w", encoding="utf-8", newline="") as target,
    ):
        writer = csv.DictWriter(target, fieldnames=next(csv.reader(source)))
        writer.writeheader()
        writer.writerows(rows)
    return path


def _review(sheet: Path, capsys: pytest.CaptureFixture[str]) -> int:
    status = main([str(sheet)])
    out, err = capsys.readouterr()
    for private in ("Secret quote", sheet.name, str(sheet.parent), "playtest-0001.json"):
        assert private not in out + err
    return status


def test_private_notes_and_paths_stay_private(
    tmp_path: Path, pilot: dict[str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    fallback = pilot | {"session_code": "002", "install_result": "fallback", "report_file": ""}
    blocked = pilot | {"session_code": "003", "install_result": "blocked", "report_file": ""}
    assert _review(_sheet(tmp_path, pilot, fallback, blocked), capsys) == 0


@pytest.mark.parametrize(
    "change",
    [
        PREVIEW,
        {"first_time": "no"},
        {"coached": "yes"},
        {"coached": "unknown"},
        {"help_given_at": "Secret quote"},
        {"install_result": "blocked"},
        {"notes_consent": "no"},
        {"local_report_consent": "no"},
        {"private_share_consent": "no"},
        {"local_report_consent": ""},
        {"private_share_consent": ""},
    ],
)
def test_excluded_or_unshared_reports_are_never_opened(
    tmp_path: Path,
    pilot: dict[str, str],
    change: dict[str, str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    with patch("echo.observations.load_report") as read:
        assert _review(_sheet(tmp_path, pilot | change), capsys) == 0
        read.assert_not_called()


@pytest.mark.parametrize(
    "second",
    [
        PREVIEW | {"report_file": ""},
        {"session_code": "002", "report_file": "./001/playtest-0001.json"},
    ],
)
def test_duplicate_session_across_groups_or_reused_report(
    tmp_path: Path,
    pilot: dict[str, str],
    second: dict[str, str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _review(_sheet(tmp_path, pilot, pilot | second), capsys) != 0


@pytest.mark.parametrize(
    "change",
    [
        {"build": "1.0.0-beta.3", "handout_version": "1.0.0-beta.3"},
        {"handout_version": "1.0.0-beta.3"},
        {"system": "Linux"},
        {"system": "Secret quote"},
        {"group": "Secret quote"},
        {"install_result": "Secret quote"},
        {"seconds_to_title": "-5"},
        {"build": "Secret quote"},
        {"explains_maneuver": "yes", "explains_repeated_shots": "no"},
        {"coached": "Secret quote"},
        {"private_share_consent": "maybe"},
    ],
)
def test_mismatched_metadata_or_invalid_flags(
    tmp_path: Path,
    pilot: dict[str, str],
    change: dict[str, str],
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _review(_sheet(tmp_path, pilot | change), capsys) != 0


@pytest.mark.parametrize("symlink", [False, True])
def test_outside_report_rejected_before_open(
    tmp_path: Path, pilot: dict[str, str], capsys: pytest.CaptureFixture[str], symlink: bool
) -> None:
    folder = tmp_path / "host"
    folder.mkdir()
    if symlink:
        try:
            (folder / "001").symlink_to(tmp_path / "001", target_is_directory=True)
        except OSError:
            pytest.skip("Symlink creation unavailable on this machine")
    else:
        pilot["report_file"] = "../" + pilot["report_file"]
    with patch("echo.observations.load_report") as read:
        assert _review(_sheet(folder, pilot), capsys) != 0
        read.assert_not_called()


@pytest.mark.parametrize("bad_row", ['"Secret quote', "001,Secret quote"])
def test_malformed_csv(tmp_path: Path, capsys: pytest.CaptureFixture[str], bad_row: str) -> None:
    sheet = _sheet(tmp_path)
    with sheet.open("a", encoding="utf-8") as stream:
        stream.write(bad_row)
    assert _review(sheet, capsys) != 0


def test_first_five_answers_stay_separate_from_all_evaluable_reports(
    tmp_path: Path, pilot: dict[str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    rows = [
        pilot | {"session_code": "closed", "install_result": "blocked"},
        pilot | {"session_code": "repeat", "first_time": "no"},
        pilot | {"session_code": "help", "coached": "yes"},
        pilot | {"session_code": "viewer", **PREVIEW, "identifies_pilot": "yes"},
    ]
    loss = Flight("Split Gate", "Arcade", False, False, [], "hit", ticks=2200)
    link = Flight("Split Gate", "Arcade", False, False, ["left"], "won", 3300, 2000)
    for i in range(6):
        report = Report(tmp_path / f"p{i}")
        report.build = BUILD
        report.system = "macOS"
        report.flights = [loss, loss, loss if i == 1 else link]
        report.answer("")
        rows.append(
            pilot
            | {
                "session_code": f"p{i}",
                "report_file": report.path.relative_to(tmp_path).as_posix(),
                "seconds_to_title": str(10 + i),
                "seconds_to_first_launch": "75" if not i else "",
                "install_result": "fallback" if i == 2 else "ok",
                "explains_rescue": "no" if i == 0 else "yes",
                "explains_voluntary_rewind": "no" if i == 1 else "yes",
                "explains_repeated_shots": "yes",
                "explains_simultaneous_fire": "unknown" if i == 0 else "yes",
                "stopped_early": "yes" if i == 0 else "no",
            }
        )
    assert main([str(_sheet(tmp_path, *rows))]) == 0
    output = capsys.readouterr().out
    assert "Excluded   2" in output and "Fresh viewers   1" in output
    assert "Pilot role   1/1 yes" in output
    assert "7 attempted, 2 blocked, 1 used fallback" in output
    assert "median 12.5 s across 6" in output and "median 75 s across 1" in output
    assert "Stopped early   1/6 yes" in output
    assert "Ferry rescue   4/5 yes, 1 no, 0 unknown. Met 4/5" in output
    assert "Maneuver   3/5 yes, 1 no, 1 unknown. Inconclusive" in output
    assert "Separate prompted answers   5" in output
    assert "5/6 evaluable. At or above" in output and "Secret quote" not in output


def test_notes_without_json_cannot_establish_links_or_pool_cohorts(
    tmp_path: Path, pilot: dict[str, str], capsys: pytest.CaptureFixture[str]
) -> None:
    row = pilot | {"report_file": "", "explains_rescue": "no"}
    sheet = _sheet(
        tmp_path,
        *(row | {"session_code": str(n)} for n in range(5)),
        row | {"session_code": "other", "system": "Linux"},
        row | {"session_code": "earlier", "build": "1.0.0", "handout_version": "1.0.0"},
    )
    assert main([str(sheet)]) == 0
    output = capsys.readouterr().out
    assert "Ferry rescue   0/5 yes, 5 no, 0 unknown. Below 4/5" in output
    assert output.count("Ferry rescue   0/1 yes, 1 no, 0 unknown. Inconclusive") == 2
    assert output.count("Link target pending") == 3


def test_bad_header_and_missing_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    sheet = tmp_path / "missing.csv"
    assert _review(sheet, capsys) != 0
    sheet.write_text("session_code,session_code\n")
    assert _review(sheet, capsys) != 0
