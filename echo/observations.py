"""Score private, host-coded first-look interviews alongside consented guest reports."""

import argparse
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

from .reports import Report, load_report
from .study import summarize

Row = dict[str, str]
_COMPONENTS = ("explains_voluntary_rewind", "explains_repeated_shots", "explains_simultaneous_fire")
_FLAGS = (
    "first_time",
    "coached",
    "notes_consent",
    "local_report_consent",
    "private_share_consent",
    "explains_rescue",
    "identifies_pilot",
    "useful_first_action",
    *_COMPONENTS,
    "explains_maneuver",
    "stopped_early",
)
_TIMES = ("seconds_to_title", "seconds_to_first_launch")
_REQUIRED = {
    "session_code",
    "group",
    "build",
    "handout_version",
    "system",
    "install_result",
    "report_file",
    "prompted_armor_response",
    "help_given_at",
    *_FLAGS,
    *_TIMES,
}


class SheetError(Exception):
    """Only constant diagnostics and record numbers may appear in the output."""


def _maneuver(row: Row) -> str:
    components = {row[key] for key in _COMPONENTS}
    if "no" in components:
        return "no"
    return "yes" if components == {"yes"} else ""


def _read_rows(path: Path) -> tuple[list[Row], Counter[str]]:
    rows = []
    excluded: Counter[str] = Counter()
    codes: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        fields = reader.fieldnames or []
        if len(set(fields)) != len(fields) or not _REQUIRED.issubset(fields):
            raise SheetError("Use the current playtest-sheet.csv header, with each field once.")
        for n, raw in enumerate(reader, 2):
            if None in raw or None in raw.values():
                raise SheetError(f"Row {n} has the wrong number of cells.")
            row = {k: raw[k].strip() for k in _REQUIRED}
            code = row["session_code"].casefold()
            if not code or code in codes:
                raise SheetError(f"Row {n} needs a unique session code.")
            codes.add(code)
            for key in _FLAGS:
                value = row[key].lower()
                if value not in ("", "unknown", "yes", "no"):
                    raise SheetError(f"Row {n} needs yes, no or a blank in {key}.")
                row[key] = "" if value == "unknown" else value
            if row["notes_consent"] != "yes":
                excluded["no notes permission"] += 1
                continue
            if row["first_time"] != "yes":
                excluded["repeat or unknown"] += 1
                continue
            if row["coached"] != "no" or row["help_given_at"]:
                excluded["coached or unknown"] += 1
                continue
            if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-beta\.[0-9]+)?", row["build"]):
                raise SheetError(f"Row {n} needs the game version.")
            if row["group"] == "pilot":
                if row["handout_version"] != row["build"]:
                    raise SheetError(f"Row {n} needs the matching handout version.")
                if row["system"] not in ("macOS", "Linux", "Windows"):
                    raise SheetError(f"Row {n} needs the system family.")
                if row["install_result"] not in ("ok", "blocked", "fallback"):
                    raise SheetError(f"Row {n} needs an install result.")
                for key in _TIMES:
                    if row[key] and not re.fullmatch(r"[0-9]{1,6}", row[key]):
                        raise SheetError(f"Row {n} needs whole seconds or a blank in {key}.")
                score = _maneuver(row)
                if row["explains_maneuver"] and row["explains_maneuver"] != score:
                    raise SheetError(f"Row {n} has conflicting maneuver scores.")
                row["explains_maneuver"] = score
            elif row["group"] != "preview":
                raise SheetError(f"Row {n} needs group preview or pilot.")
            row["number"] = str(n)
            rows.append(row)
    return rows, excluded


def _reports(folder: Path, rows: list[Row]) -> dict[str, Report]:
    reports = {}
    seen: set[tuple[int, int]] = set()
    for row in rows:
        if (
            row["group"] != "pilot"
            or row["install_result"] == "blocked"
            or row["local_report_consent"] != "yes"
            or row["private_share_consent"] != "yes"
            or not row["report_file"]
        ):
            continue
        prefix = f"Row {row['number']}"
        relative = Path(row["report_file"])
        if (
            relative.anchor
            or ".." in relative.parts
            or not re.fullmatch(r"playtest-[0-9]{4,9}\.json", relative.name)
        ):
            raise SheetError(f"{prefix} needs a relative guest report filename.")
        path = (folder / relative).resolve()
        if not path.is_relative_to(folder):
            raise SheetError(f"{prefix} points outside the private folder.")
        stat = path.stat()
        key = stat.st_dev, stat.st_ino
        if key in seen:
            raise SheetError(f"{prefix} reuses a report.")
        seen.add(key)
        report = load_report(path)
        if not report or report.build != row["build"] or report.system != row["system"]:
            raise SheetError(f"{prefix} needs a valid report with the same build and system.")
        reports[row["session_code"]] = report
    return reports


def _answers(rows: list[Row], label: str, key: str, *, target: bool = False) -> None:
    answers = Counter(r[key] for r in rows)
    yes, unknown = answers["yes"], answers[""]
    result = f"  {label}   {yes}/{len(rows)} yes, {answers['no']} no, {unknown} unknown"
    if target:
        if len(rows) < 5 or (yes < 4 <= yes + unknown):
            result += ". Inconclusive."
        elif yes >= 4:
            result += ". Met 4/5."
        else:
            result += ". Below 4/5."
    print(result)


def _pilots(rows: list[Row], reports: dict[str, Report]) -> None:
    installs = Counter(r["install_result"] for r in rows)
    pilots = [r for r in rows if r["install_result"] != "blocked"]
    print(
        f"  Installs   {len(rows)} attempted, {installs['blocked'] + installs['fallback']} blocked,"
        f" {installs['fallback']} used fallback"
    )
    if not pilots:
        return
    for label, key in zip(("Time to title", "Guest title to launch"), _TIMES):
        times = [int(r[key]) for r in pilots if r[key]]
        if times:
            print(f"  {label}   median {median(times):g} s across {len(times)} timed sessions")
    _answers(pilots, "Stopped early", "stopped_early")
    interviews = pilots[:5]
    print(f"  First five interviews   {len(interviews)}/5 recorded")
    _answers(interviews, "Ferry rescue", "explains_rescue", target=True)
    _answers(interviews, "Maneuver", "explains_maneuver", target=True)
    for label, key in zip(
        ("Voluntary rewind", "Repeating shots", "Simultaneous fire"), _COMPONENTS
    ):
        _answers(interviews, label, key)
    prompted = sum(bool(r["prompted_armor_response"]) for r in interviews)
    print(f"  Separate prompted answers   {prompted}")
    linked = [reports[r["session_code"]] for r in pilots if r["session_code"] in reports]
    print(f"  Reports available   {len(linked)}/{len(pilots)}")
    if linked:
        summarize(linked)
    else:
        print("  No evaluable reports. Link target pending.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path, help="Private copy of playtest-sheet.csv")
    sheet = parser.parse_args(argv).sheet
    try:
        rows, excluded = _read_rows(sheet)
        reports = _reports(sheet.parent.resolve(), rows)
    except SheetError as error:
        print(error)
        return 1
    except (OSError, ValueError, csv.Error):
        print("Cannot read the private sheet or a referenced report. Check CSV format and paths.")
        return 1
    print(f"Eligible rows   {len(rows)}. Excluded   {excluded.total()}.")
    for reason, count in sorted(excluded.items()):
        print(f"  {reason}   {count}")
    cohorts: defaultdict[tuple[str, str], list[Row]] = defaultdict(list)
    for row in rows:
        system = row["system"] if row["group"] == "pilot" else "preview"
        cohorts[row["build"], system].append(row)
    for (build, system), group in sorted(cohorts.items()):
        print(f"\n{build}   /   {system}")
        if system == "preview":
            print(f"  Fresh viewers   {len(group)} (aim for 2–3)")
            _answers(group, "Ferry rescue", "explains_rescue")
            _answers(group, "Pilot role", "identifies_pilot")
            _answers(group, "Useful first action", "useful_first_action")
        else:
            _pilots(group, reports)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
