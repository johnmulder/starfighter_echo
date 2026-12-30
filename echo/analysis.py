"""Analyze the last flight and flag repeated mistakes within a sortie."""

from typing import TYPE_CHECKING

import pygame as pg

from .campaign import DIFFICULTIES, ROUTES, TIMEOUTS, coverage, next_plan, other_lane
from .convoy import SIDES, Convoy
from .graphics import DIM, GOLD, LINE, TEAL, WHITE, Canvas, px
from .scene import Scene
from .sim import (
    CADENCE,
    CROSS_START,
    CROSS_X,
    HZ,
    NODE_LOCK,
    OPEN,
    SYNC,
    Game,
    hunter_target,
    mirror_bursts,
    paired_window,
)

if TYPE_CHECKING:
    from .ui import Interface


def _coaching(g: Game) -> str:
    """Return advice that Coach compares across consecutive attempts."""
    if g.outcome in ("won", "flying") or (g.opened and g.outcome == "rewind"):
        return ""
    if isinstance(g, Convoy):
        if g.outcome == "hit":
            return "Dodge escort fire with a short vertical move to keep your aim."
        if not g.track.volleys:
            return "Record shots under a marked lane so your echo can intercept raiders."
        if g.outcome == "convoy":
            return "Record one flank through the triple waves. Fly center next."
        return ""
    if g.outcome == "beam":
        return "When the dashed line appears, release Focus and move off it."
    if g.outcome == "strike":
        return "Leave the ring within 1.5 s. The hunter aims at an old position."
    if g.mirror_hit:
        return "Stop firing during the 4 s and 12 s scans on a fresh recording."
    if g.fatal_source == "flanker":
        return "Once the flankers lock, release Focus and dodge out of their aim."
    if g.fatal_source == "barrage":
        return "The dashed lanes show the volley. Move into a gap before the guns fire."
    if g.fatal_source == "collision":
        return "Move the white diamond clear of the hull. Echoes cannot block it."
    if not g.track.volleys:
        return "Fire from launch to clear the escorts. An unarmed echo cannot fire."
    if g.outcome == "hit":
        if g.mission == 3 and g.opened and not g.node_down:
            return "Record over the tracking node at 8 s to disable a tracker wave."
        return "Release Focus to dodge. Only the white cockpit diamond takes damage."
    if g.opened:
        return "Once linked, concentrate fire on the turret and core in the middle."
    if g.tick < OPEN and not g.track.relay_windows:
        return "Rewind around 18 s so your shots reach a relay after it opens."
    if g.mission == 1:
        if coverage(g.echoes, wing="left") and not g.crossed:
            return "Start in the middle. Release Focus and fly right on the long light."
        if not coverage((g.track,), wing="left"):
            return "Only a saved echo can hold left. Only the live ship can hold right."
    if g.mission == 2 and paired_window(g.echoes):
        return "Stay in the middle. Break the turret and fire as both echoes link."
    if wing := coverage((g.track,)):
        if coverage(g.echoes, wing=wing[2]) and not paired_window((*g.echoes, g.track)):
            return "You repeated a wing. Match its timing on the opposite relay."
        if g.mission == 2 and coverage(g.echoes) and not paired_window((*g.echoes, g.track)):
            return "Record both wings firing through 16–18 s so their hits overlap."
        if g.outcome == "timeout":
            return "Once you hold a relay, rewind and save the wing before time runs out."
        # A useful wing is progress, including one held by airborne shots.
        return ""
    return "Line up under one relay and keep firing through 16–18 s."


class Coach:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._last = ""
        self._hint = ""

    def record(self, game: Game) -> None:
        advice = _coaching(game)
        self._hint = advice if advice == self._last else ""
        self._last = advice

    def hint(self, game: Game) -> str:
        return self._hint if self._hint and _coaching(game) == self._hint else ""


def _cause(g: Game) -> tuple[str, str]:
    if g.fatal_source == "mine":
        return "Mine blast", "Your cockpit was inside the blast radius when the mine detonated."
    if isinstance(g, Convoy) and g.outcome == "convoy" and g.last_hit:
        return "Kestrel lost", f"A raider from the {SIDES[g.last_hit[1]].lower()} broke the hull."
    if g.outcome == "rewind":
        return "Manual rewind", "You ended the recording. Your echo fades at this time."
    if g.outcome == "timeout":
        return TIMEOUTS[g.mission], f"The deadline passed with {g.core_hp} core HP left."
    if g.outcome == "strike":
        mark = f"Echo {g.hunter.owner}" if g.hunter else "an echo"
        return "Hunter strike", f"You were inside the strike zone marked on {mark}."
    if g.outcome == "beam":
        return "Turret sweep", "The sweeping beam passed through your cockpit."
    if g.mirror_hit:
        return "Reflected fire", "A red copy hit you with a recorded shot."
    if g.fatal_source == "collision":
        return "Collision", "Your cockpit touched an enemy ship."
    if g.fatal_source == "flanker":
        return "Flanking fire", "A flanker hit you after locking onto your position."
    if g.fatal_source == "barrage":
        return "Wing barrage", "A round from the exposed wing guns struck your cockpit."
    return "Escort fire", "An escort’s round hit the white cockpit diamond."


def flight_evidence(g: Game) -> tuple[str, str]:
    """Explain the actual result, including shots that can land after a rewind."""
    if isinstance(g, Convoy):
        return (
            f"Kestrel hull   {g.hull} / {g.max_hull}",
            f"Interceptions and escort kills   {g.stats[0].kills} pilot   /   {sum(s.kills for s in g.stats[1:])} echoes",
        )
    if g.opened:
        return (
            f"Armor opened at {g.opened / HZ:.2f} s.",
            f"The core had {g.core_hp} HP left when the flight ended.",
        )
    if (
        g.mission == 1
        and not g.crossed
        and g.tick + 1 >= g.cross_end
        and coverage(g.echoes, wing="left")
    ):
        # The first crossing tick compares the position one tick before the flash.
        if g.track.duration >= CROSS_START and g.track.poses[CROSS_START - 2].x >= CROSS_X:
            return (
                "You were past the line before the long light.",
                "Wait in the middle until 14 s. Then cross right.",
            )
        return (
            "You missed the long light.",
            "Release Focus at 14 s and cross the line to the right.",
        )
    if g.mission == 1 and g.crossed and g.tick >= OPEN and coverage(g.echoes, wing="left"):
        if not g.stats[0].right:
            return (
                "You crossed on cue. No shots hit right.",
                "Keep firing as you cross to the switch.",
            )
        return (
            "You crossed on cue and hit the right switch.",
            "Keep it lit with the left for half a second.",
        )
    if g.mission == 2 and (shared := paired_window(g.echoes)) and g.tick >= shared[0]:
        if g.turret_hp:
            return (
                "The turret blocked the center.",
                "Fire from the middle to break it before the wings light.",
            )
        if g.peak_sync:
            return (
                "The three-way link fell short of half a second.",
                "Keep firing down the center while both wings are lit.",
            )
        return (
            f"Your echoes cover {shared[0] / HZ:.1f}–{shared[1] / HZ:.1f} s.",
            "Your own shots must reach the center at the same time.",
        )
    if wing := coverage((g.track,)):
        start, end, side = wing
        if (
            g.mission in (0, 2)
            and coverage(g.echoes, wing=side)
            and not coverage((*g.echoes, g.track), wing=other_lane(side))
        ):
            if g.mission == 2:
                return (
                    f"You recorded the {side} wing twice.",
                    f"Keep one {side} echo. Record the {other_lane(side)} wing next.",
                )
            return (
                f"You and your echo both held the {side} relay.",
                f"Let your echo take {side}. Fly {other_lane(side)}.",
            )
        if (
            g.mission in (0, 2)
            and coverage(g.echoes, wing=other_lane(side))
            and not paired_window((*g.echoes, g.track))
        ):
            return (
                "The relays need more time together.",
                "Match your echo’s fire for half a second.",
            )
        if g.mission == 1 and side == "right":
            return "You reached the right switch.", "That switch rejects shots from recordings."
        held = f"Your echo can hold the {side} relay for {(end - start) / HZ:.2f} s."
        if g.mission == 3 and (mark := hunter_target((g.track,), NODE_LOCK)):
            if mark.over_node():
                return held, "This route was over the tracking node at 8 s."
            return held, "This route missed the node at 8 s. You can still link."
        if g.mission == 4:
            if bursts := mirror_bursts(g.track):
                return (
                    held,
                    f"This copy first fires at {min(bursts) / HZ:.2f} s. Dodge its red shots.",
                )
            return held, "This recording fired no shots during a scan."
        return (
            held,
            "Shots still in flight can land after you fade."
            if end > g.tick
            else "That gives you time to link for half a second.",
        )
    if g.peak_sync:
        return (
            "The link fell short of half a second.",
            "The relays need uninterrupted fire together.",
        )
    if not g.track.volleys:
        return "You fired no shots.", "This recording repeats only your movement."
    if g.tick < OPEN:
        return "Your flight ended before the relays opened.", "Keep firing as they open at 16 s."
    if g.stats[0].left or g.stats[0].right:
        return (
            "Your relay hold fell short of half a second.",
            "Keep firing at the same relay to keep it lit.",
        )
    return "Your shots missed both relays.", "This recording cannot hold a wing."


def _telemetry(c: Canvas, g: Game) -> None:
    # Tick marks show when a volley actually launched, including gaps during scans.
    c.mono("YOUR FIRE", 660, 266, TEAL, 14)
    volleys = len(g.track.volleys)
    c.mono("1 VOLLEY" if volleys == 1 else f"{volleys} VOLLEYS", 1196, 266, WHITE, 14, "right")
    c.box(660, 287, 536, 15, LINE)
    scale = 536 / max(1, g.tick)
    for tick in g.track.volleys:
        c.box(
            660 + (tick - 1) * scale, 287, min(CADENCE, g.tick + 1 - tick) * scale * 0.75, 15, TEAL
        )
    # Show where firing lined up with the first scans and the opening.
    marks = [(OPEN, "RELAY")]
    if isinstance(g, Convoy):
        marks = [(tick, "HIT") for tick, _ in g.missed]
    if g.mission == 4:
        marks += [(4 * HZ, "SCAN"), (12 * HZ, "SCAN")]
    label_end = 690.0
    for at, name in sorted(marks):
        if at < g.tick:
            x = 660 + scale * at
            c.box(x - 1, 282, 2, 25, GOLD)
            if label_end + 50 < x < 1080:
                label_end = c.mono(f"{name} {at / HZ:g} s", x, 321, GOLD, 12, "center", 0)
            elif x >= 1080 and label_end < 1052:
                label_end = c.mono(f"{name} {at / HZ:g} s", min(x, 1128), 321, GOLD, 12, "right", 0)
    c.mono("0 s", 660, 321)
    c.mono(f"{g.tick / HZ:.2f} s", 1196, 321, DIM, 13, "right")
    c.mono("HITS", 660, 358, DIM, 14)
    if isinstance(g, Convoy):
        for i, name in enumerate(SIDES):
            x = 814 + 135 * i
            c.mono(name.upper(), x, 358, DIM, 14)
            losses = sum(lane == i for _, lane in g.missed)
            c.mono(str(losses), x, 389, GOLD if losses else WHITE, 19)
        c.text("Kestrel", 660, 389, 19)
        c.mono("LAST IMPACTS", 660, 439, DIM, 14)
        hits = "   ".join(f"{SIDES[i][0]} {tick / HZ:.1f}s" for tick, i in g.missed[-3:])
        c.mono(hits or "NONE", 1196, 439, WHITE, 15, "right")
        return
    c.text("Pilot", 660, 388, 19)
    c.text("Echoes", 660, 417, 19, TEAL)
    for i, field in enumerate(("left", "right", "turret", "core")):
        x = 840 + 105 * i
        c.mono(field.upper(), x, 358, DIM, 14, "center")
        c.mono(str(getattr(g.stats[0], field)), x, 388, WHITE, 17, "center")
        total = sum(getattr(s, field) for s in g.stats[1:])
        c.mono(str(total), x, 417, TEAL, 17, "center")
    c.mono("BEST LINK", 660, 457, DIM, 14)
    c.box(775, 452, 218, 9, LINE)
    c.box(775, 452, 218 * g.peak_sync / SYNC, 9, TEAL if g.opened else GOLD)
    c.mono(f"{g.peak_sync / HZ:.2f} / {SYNC / HZ:.2f} s", 1196, 457, WHITE, 16, "right")


def draw_analysis(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    g = a.game
    # The final battlefield without camera shake, death particles or flash.
    Scene(c, a.settings).flight(g)
    color = TEAL if g.outcome == "rewind" else GOLD
    x, y = g.ship if isinstance(g, Convoy) and g.outcome == "convoy" else (g.pilot.x, g.pilot.y)
    for n in range(4):
        c.arc(x, y, 52, n / 4 + 0.03, 0.19, color, 4)
    c.diamond(x, y, 12, WHITE, 3)
    still = pg.transform.smoothscale(c.screen, px(544, 306))
    a.scene.background(g.tick / HZ, mission=g.mission)
    c.shade(210)
    c.heading(
        f"{ROUTES[g.mission].name.upper()}   /   {DIFFICULTIES[g.difficulty].upper()}",
        "FLIGHT ANALYSIS",
        84,
        63,
    )
    c.mono(f"FLIGHT {a.flight_no:02}", 1196, 63, TEAL, 15, "right", 2)
    c.text(f"{g.tick / HZ:05.2f} s", 1196, 111, 39, WHITE, "display", "right")
    c.img(still, 356, 321)
    c.box(84, 168, 544, 306, LINE, 1)
    title, reason = _cause(g)
    c.text(title.upper(), 660, 185, 30, color, "display", max_w=536)
    c.text(reason, 660, 225, 20, WHITE, max_w=536)
    _telemetry(c, g)
    c.line((84, 500), (1196, 500), LINE)
    c.mono("FLIGHT RECORD", 84, 528, TEAL, 15)
    c.mono("NEXT   /   " + a.analysis_choice.upper(), 660, 528, TEAL, 15)
    plan = next_plan(g, a.analysis_echoes, a.rewinds_left)
    if a.analysis_choice == "End sortie":
        plan = "Clear this squadron and leave the sortie.", "Your campaign progress is safe."
    elif a.analysis_choice == "End practice":
        plan = "Leave the simulator.", "Practice flights do not affect the campaign."
    for x, lines in ((84, flight_evidence(g)), (660, plan)):
        for n, line in enumerate(lines):
            c.text(line, x, 562 + n * 30, 20, WHITE if n == 0 else DIM, max_w=540)
    c.line((84, 631), (1196, 631), LINE)
    if a.settings.hints and a.rewinds_left != 0 and (hint := a.coach.hint(g)):
        c.mono("COACH", 84, 667, GOLD, 15)
        c.text(hint, 163, 667, 18, WHITE, max_w=548)
    c.key(ui.key("rewind"), 737, 667, "Squadron paths")
    key = ui.key("fire") + " / " + ui.key("pause")
    c.key(key, 1134 - 9 * len(key), 667, "Back")
