"""Choose one correctable maneuver from a campaign flight and judge it on a copy."""

from dataclasses import dataclass, replace
from typing import Literal

from .analysis import _cause
from .campaign import coverage, other_lane
from .convoy import LIFETIME, SIDES, Convoy
from .sim import CROSS_START, CROSS_X, HZ, LIMIT, OPEN, SYNC, Game, paired_window

Goal = Literal["dodge", "cross", "link", "wing", "pair", "core", "intercept"]


@dataclass(frozen=True)
class Moment:
    """Flight ticks. Start is the frozen checkpoint, end is the last playable tick."""

    start: int
    at: int
    end: int
    title: str
    goal: str
    cue: str
    task: Goal
    lane: int = -1
    core_hp: int = 0

    def hint(self, g: Game) -> str:
        """Update timing cues as the pilot changes the original approach."""
        if g.mission == 1 and self.task in ("cross", "link"):
            if g.crossed:
                return "Across on time. Focus fire under the right switch."
            if g.pilot.x >= CROSS_X:
                return "Fly left of the dashed line so you can cross to the right."
            if g.tick >= CROSS_START:
                return "Long light! Release Focus and fly right now."
        if self.task == "link":
            if g.sync:
                return "Keep firing until the armor opens."
            if g.mission == 2 and not g.turret_hp:
                return "Turret down. Keep firing between your echoes."
        if self.task == "core" and not g.turret_hp:
            return f"Core at {g.core_hp} HP. Stay on target and hold Focus."
        return self.cue

    def evaluate(self, g: Game) -> bool | None:
        """Return a result only when the goal is met or play must stop."""
        if g.outcome not in ("flying", "won", "timeout"):
            return False
        if self.task == "intercept":
            assert isinstance(g, Convoy)
            if g.tick >= self.at:
                return (self.at, self.lane) not in g.missed
        elif self.task == "dodge":
            if g.tick >= self.end or g.outcome == "won":
                return True
        elif self.task == "cross":
            if g.crossed:
                return True
        elif self.task == "link":
            if g.opened:
                return True
            if g.mission == 1 and not g.crossed and g.tick + 1 >= g.cross_end:
                return False
        elif self.task == "wing":
            if coverage((g.track,), wing="left"):
                return True
        elif self.task == "pair":
            if paired_window((*g.echoes, g.track)):
                return True
        elif g.core_hp < self.core_hp:
            return True
        return False if g.tick >= self.end or g.outcome != "flying" else None


def _dodge(g: Game) -> Moment:
    title, _ = _cause(g)
    if g.outcome == "beam":
        cue = "Release Focus and move off the dashed line before the sweep."
    elif g.outcome == "strike":
        cue = "Move outside the Hunter’s ring before it closes."
    elif g.mirror_hit:
        cue = "Let the red copy aim down your lane, then move out of it."
    elif g.fatal_source == "barrage":
        cue = "Slip between the dashed lanes before the wing guns fire."
    elif g.fatal_source == "flanker":
        cue = "Wait for the flankers to lock, then change direction."
    elif g.fatal_source == "collision":
        cue = "Move your white cockpit diamond clear of the approaching hull."
    else:
        cue = "Make a short dodge. Keep the white cockpit diamond clear of fire."
    end = min(LIMIT, g.tick + HZ)
    return Moment(
        max(0, g.tick - 3 * HZ),
        g.tick,
        end,
        title,
        f"Survive until {end / HZ:.2f} s.",
        cue,
        "dodge",
    )


def _relay(g: Game) -> Moment | None:
    """Prefer a closed firing window over a later, unrelated hit."""
    left = "left" if g.mission == 1 else ""
    wing = coverage(g.echoes, wing=left)
    if not wing:
        return None
    if g.mission == 1 and not g.crossed:
        if g.tick + 1 < g.cross_end:
            return None
        return Moment(
            CROSS_START - 3 * HZ,
            CROSS_START,
            g.cross_end - 1,
            "Long light missed",
            "Cross the line to the right on the long light.",
            "Wait in the middle. At 14 s, release Focus and fly right.",
            "cross",
        )

    start, stop, side = wing
    target = other_lane(side)
    task: Goal = "link"
    lead = 3 * HZ
    title = "Missed link"
    goal = f"Hold {target} while your echo holds {side} for half a second."
    cue = f"Cross to the {target} and fire early. Your echo covers {side}."
    if g.mission == 2:
        if shared := paired_window(g.echoes):
            start, stop = shared
            # Crossing from the edge and destroying an intact turret takes over 4 s.
            lead = 6 * HZ
            title = "Center fire"
            goal = "Link the center while both echoes hold their wings."
            cue = "Focus fire down the middle to break the turret before the overlap."
        else:
            if paired_window((*g.echoes, g.track)):
                return None
            task = "pair"
            title = "Wing timing"
            goal = f"Record {target} alongside the {side} echo for half a second."
            cue = f"Fire from the {target} lane before the {side} echo lights its wing."
    if g.tick + 1 < stop:
        return None
    # A gap between salvos is not a missed final opportunity.
    remaining = g.tick + 1 if g.opened else g.tick + 1 - g.sync
    if g.mission == 2 and task == "link":
        if paired_window(g.echoes, remaining):
            return None
    elif coverage(g.echoes, remaining, left):
        return None
    checkpoint = start - lead
    if g.mission == 1:
        # Keep a successful crossing if there is time to reach the switch from it.
        # Otherwise rehearse the approach as well as firing on the right.
        checkpoint = min(start - HZ, max(checkpoint, g.cross_end - 1))
        if checkpoint < g.cross_end - 1:
            checkpoint = CROSS_START - 2 * HZ
            cue = "Cross right on the long light at 14 s and keep firing."
    return Moment(checkpoint, start, min(stop - 1, start + 4 * HZ), title, goal, cue, task)


def diagnose(g: Game) -> Moment | None:
    """Select a campaign exercise without changing scores, tracks or the retry decision."""
    if g.outcome in ("won", "flying"):
        return None
    if isinstance(g, Convoy):
        if g.outcome == "convoy":
            # The last hull hit can be unavoidable if several lanes dive together.
            # Go back to the first loss of hull instead, with time to line up.
            impact, lane = g.missed[0]
            side = SIDES[lane].lower()
            return Moment(
                max(0, impact - LIFETIME[g.difficulty] - 2 * HZ),
                impact,
                impact,
                "Kestrel’s first hit",
                f"Stop the {side} raider before impact.",
                f"Line up under the {side} lane. Fire before the raider dives.",
                "intercept",
                lane=lane,
            )
        return None if g.outcome == "rewind" else _dodge(g)

    if not g.opened and (relay := _relay(g)):
        return relay
    if g.outcome in ("hit", "beam", "strike"):
        return _dodge(g)
    if g.opened:
        if g.outcome == "rewind":
            return None
        if g.opened > LIMIT - 5 * HZ:
            # A late link may leave no time even for a single shot. Practice
            # opening earlier only if this formation actually permits it.
            link = _relay(g)
            if not link or link.at + SYNC - 1 >= g.opened:
                return None
            return replace(
                link,
                title="Late link",
                end=min(link.end, g.opened - 1),
                goal=f"Open the armor before {g.opened / HZ:.2f} s.",
            )
        return Moment(
            max(g.opened, LIMIT - 8 * HZ),
            LIMIT,
            LIMIT,
            "Time expired",
            f"Get the core below {g.core_hp} HP before time runs out.",
            "Get under the center and focus fire through the turret.",
            "core",
            core_hp=g.core_hp,
        )

    # A recording may already cover a wing through shots still in flight.
    if coverage((g.track,), wing="left" if g.mission == 1 else ""):
        return None
    if coverage(g.echoes, wing="left" if g.mission == 1 else ""):
        # The pilot voluntarily ended a flight while the opportunity was still open.
        return None
    return Moment(
        max(0, min(g.tick, OPEN) - 3 * HZ),
        OPEN,
        OPEN + 3 * HZ,
        "Wing recording",
        "Record half a second of left relay hits.",
        "Fire under the left relay before it opens at 16 s. Keep firing.",
        "wing",
    )
