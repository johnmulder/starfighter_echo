"""Offline review of consented Flight Academy guest reports."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from .campaign import MISSIONS
from .reports import FEEDBACK, Flight, Report, load_report


def _gate(report: Report) -> list[Flight]:
    return [f for f in report.flights if not f.practice and f.mission == MISSIONS[0].name]


def outcome(report: Report) -> str:
    """Classify the first three Split Gate campaign launches, stopping at the first link."""
    gate = _gate(report)
    if not gate:
        return "no gate"
    for flight in gate[:3]:
        if flight.assisted:
            return "assisted"
        if flight.difficulty != "Arcade":
            return "mixed" if any(f.difficulty == "Arcade" for f in gate) else "off Arcade"
        if flight.link_tick is not None:
            return "linked"
    if len(gate) < 3 or any(f.outcome == "incomplete" for f in gate[:3]):
        return "unresolved"
    return "missed"


def _milestones(reports: list[Report]) -> None:
    """Count sessions, not attempts. Later practice and retries cannot improve this window."""
    counts: Counter[str] = Counter()
    for report in reports:
        if outcome(report) not in ("linked", "missed", "unresolved"):
            continue
        seen: set[str] = set()
        for flight in _gate(report)[:3]:
            if flight.outcome == "rewind":
                seen.add("manual rewind")
                if flight.usable_wing:
                    seen.add("useful rewind")
            if flight.usable_wing:
                seen.add("usable wing")
            if flight.changed_wings:
                seen.add("changed wings")
            if flight.link_tick is not None:
                break
        counts.update(seen)
    print(
        "  Arcade sessions through first link or launch three (includes unresolved)   "
        + ", ".join(
            f"{key} {counts[key]}"
            for key in ("manual rewind", "useful rewind", "usable wing", "changed wings")
        )
    )


def _summarize(build: str, reports: list[Report]) -> None:
    systems: defaultdict[str, Counter[str]] = defaultdict(Counter)
    for report in reports:
        systems[report.system][outcome(report)] += 1
    print(f"\n{build}   /   Sessions {len(reports)}")
    for system, counts in sorted(systems.items()):
        print(
            f"  {system} ({counts.total()})   "
            + ", ".join(
                f"{key} {counts[key]}"
                for key in (
                    "linked",
                    "missed",
                    "unresolved",
                    "assisted",
                    "no gate",
                    "mixed",
                    "off Arcade",
                )
            )
        )
    linked = sum(counts["linked"] for counts in systems.values())
    evaluated = linked + sum(counts["missed"] for counts in systems.values())
    if build == "legacy":
        verdict = "Unknown build. Study target unavailable."
    elif evaluated < 5:
        verdict = "Insufficient data. Need five evaluable sessions."
    elif 5 * linked >= 4 * evaluated:
        verdict = "At or above the 4/5 study target."
    else:
        verdict = "Below the 4/5 study target."
    result = f"{linked}/{evaluated} evaluable" if evaluated else "No evaluable sessions"
    print(f"  Linked within three   {result}. {verdict}")
    _milestones(reports)
    interrupted = sum(
        any(not f.practice and f.outcome == "incomplete" for f in r.flights) for r in reports
    )
    print(f"  Sessions with any interrupted campaign launch   {interrupted}")
    training = ", ".join(
        f"{mode} {sum(r.activities[mode] > 0 for r in reports)}"
        for mode in ("lesson", "demo", "practice")
    )
    print(f"  Sessions using training (may overlap)   {training}")
    if build == "legacy":
        print("  Optional feedback unavailable in legacy reports.")
        return
    answers = Counter(r.feedback for r in reports)
    print(
        f"  Hardest task (optional)   {len(reports) - answers['']} answered, {answers['']} unanswered"
    )
    for key, label in FEEDBACK.items():
        if key and answers[key]:
            print(f"    {label}   {answers[key]}")


def _collect(sources: list[Path]) -> tuple[dict[str, list[Report]], int]:
    """Count overlapping inputs once while preserving same-named files in different folders."""
    paths: set[Path] = set()
    invalid = 0

    def unreadable(error: OSError) -> None:
        nonlocal invalid
        invalid += 1

    for source in sources:
        try:
            if source.is_dir():
                for folder, _, files in source.walk(on_error=unreadable):
                    for name in files:
                        if Path(name).match("playtest-*.json"):
                            paths.add((folder / name).resolve())
            else:
                paths.add(source.resolve())
        except OSError as error:
            unreadable(error)
    builds: defaultdict[str, list[Report]] = defaultdict(list)
    for path in paths:
        report = load_report(path)
        if report is None:
            invalid += 1
        else:
            builds[report.build].append(report)

    return builds, invalid


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Summarize consented guest reports offline. Supply one report per first-time pilot."
    )
    parser.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="JSON reports or folders searched recursively for playtest-*.json",
    )
    builds, invalid = _collect(parser.parse_args(argv).paths)
    valid = sum(map(len, builds.values()))
    print(f"Guest sessions   {valid} valid, {invalid} invalid or unreadable inputs")
    if not builds:
        print("Insufficient data. No valid guest reports.")
        return 1
    print("Split Gate on Arcade   /   First three campaign launches. Practice excluded.")
    print(
        "A link counts even on exit. Short or interrupted sessions without a link are unresolved."
    )
    print(
        "Missing Split Gate runs, assisted flights and non-Arcade launches before the result are excluded."
    )
    print("Verify one session per first-time pilot and review unresolved sessions separately.")
    for build, reports in sorted(builds.items()):
        _summarize(build, reports)
    return int(invalid > 0)


if __name__ == "__main__":
    raise SystemExit(main())
