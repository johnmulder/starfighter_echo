"""Offline review of consented Flight Academy guest reports."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from .campaign import MISSIONS
from .reports import FEEDBACK, Flight, Report, load_report


def gate_window(report: Report) -> list[Flight]:
    """Return Split Gate campaign launches through the first link or launch three."""
    window: list[Flight] = []
    for flight in report.flights:
        if flight.practice or flight.mission != MISSIONS[0].name:
            continue
        window.append(flight)
        if flight.link_tick is not None or len(window) == 3:
            break
    return window


def outcome(report: Report) -> str:
    """Classify the first three Split Gate campaign launches, stopping at the first link."""
    gate = gate_window(report)
    if not gate:
        return "no gate"
    if any(f.assisted for f in gate):
        return "assisted"
    difficulties = {f.difficulty for f in gate}
    if difficulties != {"Arcade"}:
        return "mixed" if "Arcade" in difficulties else "off Arcade"
    if gate[-1].link_tick is not None:
        return "linked"
    if len(gate) < 3 or any(f.outcome == "incomplete" for f in gate):
        return "unresolved"
    return "missed"


def _milestones(reports: list[Report]) -> None:
    """Count sessions, not attempts. Later practice and retries cannot improve this window."""
    counts: Counter[str] = Counter()
    for report in reports:
        if outcome(report) not in ("linked", "missed", "unresolved"):
            continue
        seen: set[str] = set()
        window = gate_window(report)
        for launch, flight in enumerate(window, 1):
            if flight.changed_wings:
                seen.add("changed wings")
            # A rewind or usable recording is an end-of-flight event, after any link.
            if flight.link_tick is not None:
                seen.add(f"launch {launch}")
                if "manual rewind" not in seen:
                    seen.add("linked without rewind")
                break
            if flight.outcome == "rewind":
                seen.add("manual rewind")
                if flight.usable_wing:
                    seen.add("useful rewind")
            if flight.usable_wing:
                seen.add("usable wing")
                if flight.outcome in ("hit", "beam", "strike"):
                    seen.add("wing after hit")
        counts.update(seen)
    print(
        "  Arcade sessions through first link or launch three (includes unresolved)   "
        + ", ".join(
            f"{key} {counts[key]}"
            for key in ("manual rewind", "useful rewind", "usable wing", "changed wings")
        )
    )
    print(
        "  First link   "
        + ", ".join(f"launch {i} {counts[f'launch {i}']}" for i in (1, 2, 3))
        + f", linked without rewind {counts['linked without rewind']}"
    )
    print(f"  Sessions with a usable wing after a fatal hit   {counts['wing after hit']}")


def summarize(reports: list[Report]) -> None:
    """Review one build and system. Hosts verify experience and consent separately."""
    build = reports[0].build
    counts = Counter(map(outcome, reports))
    categories = ("linked", "missed", "unresolved", "assisted", "no gate", "mixed", "off Arcade")
    print(
        f"  {reports[0].system} ({counts.total()})   "
        + ", ".join(f"{key} {counts[key]}" for key in categories)
    )
    linked = counts["linked"]
    evaluated = linked + counts["missed"]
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
                            candidate = folder / name
                            if candidate.is_symlink():
                                invalid += 1
                            else:
                                paths.add(candidate.resolve())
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
        print(f"\n{build}   /   Sessions {len(reports)}")
        systems: defaultdict[str, list[Report]] = defaultdict(list)
        for report in reports:
            systems[report.system].append(report)
        for _, group in sorted(systems.items()):
            summarize(group)
    return int(invalid > 0)


if __name__ == "__main__":
    raise SystemExit(main())
