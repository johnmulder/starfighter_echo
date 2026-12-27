"""Index the combat events that actually occurred in a replay."""

from bisect import bisect_left, bisect_right
from typing import NamedTuple

from .convoy import SIDES, Convoy
from .replay import Playback
from .sim import CADENCE, CORE, HZ, Track
from .trials import CENTER, Trial


class Mark(NamedTuple):
    tick: int
    lane: int
    label: str
    end_tick: int  # Inclusive. A point event ends on its first tick.


THREAT, DAMAGE, RELAY = range(3)
_EVENTS = {
    "warning": (THREAT, "Beam warning"),
    "sweep": (THREAT, "Beam sweep"),
    "hunter": (THREAT, "Hunter lock"),
    "strike": (THREAT, "Hunter strike"),
    "carrier": (THREAT, "Shield carrier inbound"),
    "cover": (THREAT, "Carrier shield up"),
    "layer": (THREAT, "Mine layer inbound"),
    "mine": (THREAT, "Mine deployed"),
    "blast": (THREAT, "Mine blast"),
    "interceptors": (THREAT, "Interceptors inbound"),
    "mirror": (THREAT, "Copy fire"),
    "shield": (DAMAGE, "Shield lost"),
    "destroy": (DAMAGE, "Turret destroyed"),
    "breach": (DAMAGE, "Armor breached"),
    "node": (DAMAGE, "Node disabled"),
    "cross": (RELAY, "Gate crossed"),
    "relays": (RELAY, "Relays online"),
    "unlock": (RELAY, "Relays linked"),
}
_FINISH = {
    "won": "Core destroyed",
    "rewind": "Manual rewind",
    "timeout": "Time expired",
    "beam": "Beam strike",
    "strike": "Hunter impact",
    "shot": "Hit by escort",
    "copy": "Reflected hit",
    "flanker": "Flanker hit",
    "barrage": "Wing gun hit",
    "collision": "Collision",
    "mine": "Caught in mine blast",
    "sector": "Sector clear",
    "convoy": "Kestrel lost",
}


def trial_finish(g: Trial) -> str:
    if g.outcome == "hit":
        return "Fuse triggered" if g.fatal_source == "fuse" else "Field strike"
    if g.outcome == "won":
        return "Trial clear"
    return "Window missed" if g.outcome == "timeout" else "Manual rewind"


class Timeline:
    def __init__(self, pb: Playback):
        self.duration = pb.replay.duration
        self.track = Track()
        self.relay_hits: dict[int, list[tuple[int, str]]] = {
            slot: [] for slot in range(len(pb.replay.echoes) + 1)
        }
        marks: list[Mark] = []
        latest: dict[str, int] = {}
        copy_warning = False

        def mark(lane: int, label: str, gap: int = 0) -> None:
            # Group a continuous attack or hold into one navigable interval.
            if label in latest:
                i = latest[label]
                if g.tick - marks[i].end_tick <= gap:
                    marks[i] = marks[i]._replace(end_tick=g.tick)
                    return
            latest[label] = len(marks)
            marks.append(Mark(g.tick, lane, label, g.tick))

        for g in pb.frames():
            self.track = g.track
            if isinstance(g, Trial):
                for field in g.spec.fields:
                    if field.start <= g.tick <= field.end:
                        mark(THREAT, "Field active", 1)
                    elif g.tick == field.end + 1:
                        mark(THREAT, "Field clear")
                for event in g.events:
                    if event.kind == "fire":
                        ship = f"Echo {event.owner}" if event.owner else "Pilot"
                        mark(DAMAGE, f"{ship} fire", CADENCE)
                    elif event.kind == "cross":
                        mark(RELAY, "Fuse powered")
                    elif event.kind == "relays":
                        mark(RELAY, f"Wave {g.phase + 1} open")
                    elif event.kind == "relay":
                        side = (
                            "Left"
                            if event.x < CENTER
                            else "Right"
                            if event.x > CENTER
                            else "Center"
                        )
                        mark(RELAY, f"{side} lit")
                    elif event.kind == "unlock":
                        mark(RELAY, "Wave linked")
                    elif event.kind == "miss" and g.outcome == "flying":
                        mark(RELAY, "Wave missed")
                    elif event.kind == "fade":
                        mark(RELAY, f"Echo {event.owner} faded")
                # On an intermediate link the new wave has already reset the hold.
                if g.sync or any(event.kind == "unlock" for event in g.events):
                    mark(RELAY, "Sync", 1)
                if g.outcome != "flying":
                    mark(THREAT if g.outcome == "hit" else RELAY, trial_finish(g))
                continue
            for index, event in enumerate(g.events):
                kind = event.kind
                if kind in _EVENTS:
                    mark(*_EVENTS[kind])
                elif kind in ("lead", "crossfire"):
                    target = f"Echo {event.owner}" if event.owner else "pilot"
                    attack = "Lock" if kind == "lead" else "Crossfire"
                    mark(THREAT, f"{attack} on {target}")
                elif kind in ("generator", "defuse"):
                    ship = f"Echo {event.owner}" if event.owner else "Pilot"
                    action = "broke generator" if kind == "generator" else "defused mine"
                    mark(DAMAGE, f"{ship} {action}")
                elif kind == "raid":
                    mark(THREAT, f"{SIDES[event.owner]} raid")
                elif kind == "hull":
                    mark(DAMAGE, f"Kestrel hit from {SIDES[event.owner].lower()}")
                elif kind in ("lock", "bullet"):
                    if (event.x, event.y) == CORE:
                        mark(THREAT, "Wing warning" if kind == "lock" else "Wing volley")
                    elif kind == "lock":
                        flank = any(f.flanker and f.age == HZ for f in g.fighters)
                        mark(THREAT, "Flanker lock" if flank else "Escort lock", HZ // 6)
                    else:
                        mark(THREAT, "Escort fire", HZ // 6)
                elif kind in ("turret", "core"):
                    mark(DAMAGE, "Turret hit" if kind == "turret" else "Core hit", CADENCE + 1)
                elif kind in ("left", "right"):
                    if g.accepts_relay(int(kind == "right"), event.owner):
                        self.relay_hits[event.owner].append((g.tick, kind))
                elif kind == "kill":
                    # A named destruction is followed by the generic tracer impact.
                    if index and g.events[index - 1].kind in ("generator", "defuse"):
                        continue
                    if isinstance(g, Convoy):
                        ship = f"Echo {event.owner}" if event.owner else "Pilot"
                        mark(RELAY, f"{ship} kill", HZ // 6)
                    else:
                        mark(DAMAGE, "Escort down", HZ // 6)
                elif kind == "fade":
                    mark(RELAY, f"Echo {event.owner} faded")
            if g.mission == 4:
                forecast = bool(g.mirror_lanes)
                if forecast and not copy_warning:
                    mark(THREAT, "Copy warning")
                copy_warning = forecast
            # The live flags include mission-specific ownership and crossing checks.
            # They freeze after the link, so stop counting the holds at that instant.
            if not g.opened or g.opened == g.tick:
                if g.lit[0]:
                    mark(RELAY, "Left held", 1)
                if g.lit[1]:
                    mark(RELAY, "Right held", 1)
                if g.center_lit:
                    mark(RELAY, "Center held", 1)
                if g.sync == 1:
                    mark(RELAY, "Link started")
            if g.outcome != "flying":
                reason = g.fatal_source if g.outcome == "hit" else g.outcome
                if isinstance(g, Convoy) and g.outcome == "won":
                    mark(RELAY, "Kestrel docked")
                else:
                    mark(DAMAGE, _FINISH.get(reason, "Flight ended"))

        self.marks = tuple(marks)
        self._ticks = tuple(m.tick for m in marks)

    def jump(self, tick: int, direction: int) -> int:
        """Skip simultaneous markers together. The flight boundaries are always reachable."""
        if direction < 0:
            index = bisect_left(self._ticks, tick)
            return self._ticks[index - 1] if index else 0
        index = bisect_right(self._ticks, tick)
        return self._ticks[index] if index < len(self._ticks) else self.duration
