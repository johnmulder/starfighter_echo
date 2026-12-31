"""Mission briefings, route progress and Kit's private log."""

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from math import hypot
from pathlib import Path

from .convoy import CONVOY, SIDES, Convoy
from .sim import (
    COPY_LENGTH,
    CORE,
    CROSS_START,
    CROSS_X,
    HUNTER_WINDUP,
    HZ,
    NODE,
    NODE_LOCK,
    OPEN,
    RELAYS,
    REWIND,
    SPEED,
    SYNC,
    Game,
    Track,
    hunter_target,
    mirror_bursts,
    paired_window,
    sustained_relay,
)

AIM_LANE = 28
DIFFICULTIES = ("Story", "Arcade", "Ace")
ASSISTS = ("Two shields per flight", "One hit ends the flight", "Flankers after the link")
ENDINGS = {"burn": "Destroy the drive", "keep": "Share the drive"}
RESOLUTIONS = {
    "burn": "The drive is gone. Kit carries the memories home.",
    "keep": "Kit and Mara will remember the next flight together.",
}


@dataclass(frozen=True)
class Mission:
    name: str
    clip: str
    target: str
    purpose: str
    steps: tuple[tuple[str, str, str], ...]
    log_title: str
    log: tuple[str, ...]
    result: str
    rewinds: int = 0


MISSIONS = (
    Mission(
        "Split Gate",
        "intro",
        "Carrier",
        "You’re Kit. Your sister Mara has 86 people on the last ferry out of Lumen.",
        (
            (
                "First flight · Record one side",
                "Fly left and fire. Hold Focus under the relay from 16 to 18 s.",
                "While you’re still flying, hold {rewind} to rewind. Choose Save echo & fly.",
            ),
            (
                "Next flight · Take the other side",
                "Your echo repeats your shots. Fire from launch and fly right.",
                "Keep both relays lit together for half a second to open the armor.",
            ),
            (
                "Finish the carrier",
                "Release Focus to cross. Dodge with the white diamond.",
                "Focus fire in the center to destroy the turret and core.",
            ),
        ),
        "The porch light",
        (
            "From a mile up, every house on our street looked the same.",
            "Then Dad would flick the porch light. Two short, one long.",
            "I used to fly one more lap just to see him do it again.",
            "Don’t tell Mara. She was the one keeping supper warm.",
        ),
        "Marigold through",
    ),
    Mission(
        "Blackout",
        "blackout",
        "Jammer",
        "Mara got through the gate. Now the jammer is blinding her. Restore contact.",
        (
            (
                "Record the left switch",
                "Fly left and fire from launch. The radio dies at 4 s.",
                "Keep firing through 18 s. Save the left echo.",
            ),
            (
                "Follow Mara’s signal",
                "Next flight, wait in the middle. Two short flashes.",
                "On the long light at 14 s, release Focus and fly right.",
            ),
            (
                "Restore contact",
                "Only you can hold right. Fire together for half a second.",
                "Return to the center and destroy the jammer core.",
            ),
        ),
        "No answer",
        (
            "We used to race home with our radios off.",
            "First one to talk bought the orange soda.",
            "Took me years to figure out she was letting me win.",
            "She’d have two bottles cold before we even took off.",
        ),
        "Radio restored",
    ),
    Mission(
        "The Graveyard",
        "graveyard",
        "Vault",
        "The wrecks carry your serial number. Break into the vault and recover your flight recorder.",
        (
            (
                "Save two recordings",
                "Record the left wing, then the right on another flight.",
                "Fire from launch through 18 s. Save each recording.",
            ),
            (
                "Stay in the middle",
                "Check that the wings overlap for half a second.",
                "Use Fire and Focus to take out the turret early.",
            ),
            (
                "Link all three",
                "Shoot the center while your echoes hold the wings.",
                "Break the core to release the flight recorder.",
            ),
        ),
        "Seven scratches",
        (
            "Seven scratches on my first landing. I counted.",
            "Mara covered them in orange paint. “Racing stripe,” she said.",
            "There it was on a wreck. And on the one behind it.",
            "Somebody’s been picking up the pieces of my flights.",
        ),
        "Recorder recovered",
    ),
    Mission(
        "Fracture",
        "fracture",
        "Hunter",
        "The Hunter stole your flight path. Lead it away from Mara and break its tracking core.",
        (
            (
                "Leave a trail",
                "On both flights, fire center for 2 s before moving.",
                "Go left first. Fire from 16 to 18 s and save it.",
            ),
            (
                "Avoid your old route",
                "Record over the node at 8 s to bait a strike next flight.",
                "Leave the ring within 1.5 s. A node hit cuts trackers.",
            ),
            (
                "Break the lock",
                "Go right next. Draw tracker fire until the cue to cross.",
                "Release Focus to cross. Each retry drains the drive.",
            ),
        ),
        "The question",
        (
            "I could finish Mara’s sentences when we were kids.",
            "Used to make her laugh.",
            "Today I got the answer out before she asked the question.",
            "Just a little click. Her mic folding up.",
        ),
        "Hunter offline",
        6,
    ),
    Mission(
        "Last Light",
        "lastlight",
        "Beacon",
        "The recorder led you to the Beacon. It can copy your shots. Destroy it.",
        (
            (
                "Record one wing",
                "Fire from launch. Fly left. Save a pass through 18 s.",
                "Red copies mirror your shots during each scan.",
            ),
            (
                "Choose what to record",
                "Stop firing during scans at 4 and 12 s to silence them.",
                "Or dodge the marked lanes. Cross right around 14 s.",
            ),
            (
                "Silence the beacon",
                "Link both relays, then break the core in the middle.",
                "After the fight, the fate of the drive is yours.",
            ),
        ),
        "The other seat",
        (
            "The night before my first solo, Mara rode one circuit with me.",
            "Never touched the controls. Just sat there.",
            "Next morning I made a perfect turn and said, “How was that?”",
            "Asked an empty seat.",
        ),
        "Beacon destroyed",
        5,
    ),
)


# Boss rotations, grades and the main story still end at Last Light.
ESCORT = Mission(
    "The Convoy",
    "convoy",
    "Kestrel",
    "A blast tore a rescue launch from Marigold. Bring twelve of the 86 back to the ferry.",
    (
        (
            "Intercept the dive",
            "Fire from below each marked lane. Hold Focus to aim.",
            "Go left first, then center, then right. Watch for escorts.",
        ),
        (
            "Record a flank",
            "At 13 s, raiders attack both sides. Hold the left.",
            "Save your flight, even after a loss. Take the right next.",
        ),
        (
            "Take over",
            "All three lanes light up at 29 s. Watch your echoes fade.",
            "Fill the gaps. Keep Kestrel and your pilot alive for 60 s.",
        ),
    ),
    "The empty clamp",
    (
        "One of the lifeboat clamps was hanging open.",
        "Twelve windows drifting away. Too far to see faces.",
        "When they got back, a kid had her nose against the glass.",
        "Left a little print. It’s still there.",
    ),
    "Kestrel docked",
)
ROUTES = (*MISSIONS, ESCORT)
MEMORY_SCENES = {1: "both", 2: "recorder", CONVOY: "docking"}


def budget(mission: int, difficulty: int) -> int | None:
    base = ROUTES[mission].rewinds
    return base + (3, 0, -1)[difficulty] if base else None


def best_file(folder: Path, mission: int, difficulty: int) -> Path:
    if mission == 0 and difficulty == 1:
        return folder / "split-gate.gz"
    return folder / f"{ROUTES[mission].clip}-{DIFFICULTIES[difficulty].lower()}.gz"


@dataclass
class Progress:
    cleared: int = 0
    deaths: int = 0
    endings: list[str] = field(default_factory=list)
    rewinds: int = 0
    first_echo: bool = False
    answered: bool = False
    # A later playthrough must not rewrite what Mara saw in an earlier ending.
    memories: dict[str, list[int]] = field(default_factory=dict)
    rescue: str = ""

    @property
    def available(self) -> int:
        return CONVOY if self.endings else self.current

    @property
    def current(self) -> int:
        return min(self.cleared, len(MISSIONS) - 1)

    @property
    def chapters(self) -> tuple[str, ...]:
        clips = ["intro"]
        if self.first_echo or self.cleared:
            clips.append("echo")
        if self.cleared:
            clips.append("home")
        for index, m in enumerate(MISSIONS[1 : self.current + 1], 1):
            clips.append(m.clip)
            if index < self.cleared and index in MEMORY_SCENES:
                clips.append(MEMORY_SCENES[index])
            if m.clip == "fracture" and self.answered:
                clips.append("nine")
        if self.endings:
            clips.append("ask")
            clips.extend(ending for ending in ENDINGS if ending in self.endings)
            clips.append("convoy")
        if self.rescue:
            clips.append(MEMORY_SCENES[CONVOY])
        return tuple(clips)

    @classmethod
    def load(cls, path: Path) -> "Progress":
        try:
            data = cls(**json.loads(path.read_text()))
            if (
                type(data.cleared) is int
                and 0 <= data.cleared <= len(MISSIONS)
                and type(data.deaths) is int
                and data.deaths >= 0
                and type(data.rewinds) is int
                and data.rewinds >= 0
                and type(data.first_echo) is bool
                and type(data.answered) is bool
                and (not data.answered or data.cleared >= 3)
                and isinstance(data.memories, dict)
                and isinstance(data.endings, list)
                and (data.rescue == "" or data.rescue in data.endings)
                and all(
                    key in data.endings
                    and isinstance(counts, list)
                    and len(counts) == 3
                    and all(type(v) is int and v >= 0 for v in counts)
                    and counts[2] <= 1
                    for key, counts in data.memories.items()
                )
                and all(key in ENDINGS for key in data.endings)
                and len(set(data.endings)) == len(data.endings)
                and bool(data.endings) == (data.cleared == len(MISSIONS))
            ):
                return data
        except (OSError, TypeError, ValueError, RecursionError):
            pass
        return cls()

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self)))
        tmp.replace(path)


DEADLINES = ("MAIN GUN", "NAV FAILURE", "RECORDER PURGE", "FERRY LOCK", "BROADCAST")
TIMEOUTS = ("MAIN GUN FIRED", "NAV LOST", "RECORDER ERASED", "FERRY LOCKED", "ROUTES SENT")


def coverage(
    tracks: tuple[Track, ...], start: int = 0, wing: str = ""
) -> tuple[int, int, str] | None:
    """Find the first usable relay window, including any projected hits."""
    return min(
        (
            (a, b, side)
            for tr in tracks
            for a, b, side in tr.relay_windows
            if (not wing or wing == side) and max(a, start) + SYNC <= b
        ),
        default=None,
    )


def interval(begin: int, end: int) -> str:
    return f"{begin / HZ:.1f}–{end / HZ:.1f} s"


def other_lane(side: str) -> str:
    return "right" if side == "left" else "left"


def _reachable_wing(g: Game) -> tuple[int, int, str] | None:
    """Allow shot spread and a full-speed crossing to either free relay."""
    choices = []
    for saved, (target, _) in (("left", RELAYS[1]), ("right", RELAYS[0])):
        distance = max(0.0, abs(target - g.pilot.x) - SPEED / 4)
        earliest = g.tick + 1 + int(distance * HZ / SPEED)
        if window := coverage(g.echoes, earliest, saved):
            choices.append(window)
    return min(choices, default=None)


def _line_up(g: Game, target: str, fire: str, auto: bool) -> str:
    """Guide a first-time pilot toward a centered shot, including after overshooting."""
    firing = g.inputs[-1].fire if g.inputs else auto
    if not firing:
        action = "Release" if auto else "Hold"
        return f"{action} {fire} to fire at the {target} relay."
    distance = RELAYS[0 if target == "left" else 1][0] - g.pilot.x
    direction = "left" if distance < 0 else "right"
    # Allow a quarter second at normal speed to slow down for fine adjustments.
    if abs(distance) > SPEED / 4:
        if direction != target:
            return f"Past the relay. Fly {direction} to line up."
        action = "Release Focus. Fly" if g.pilot.focus else "Keep firing. Fly"
        return f"{action} {direction} to the relay."
    if abs(distance) > AIM_LANE:
        return f"Hold Focus and nudge {direction} to line up."
    if not g.pilot.focus:
        return f"Hold Focus under {target.upper()}. Keep firing."
    return ""


def _center_aim(g: Game, key: Callable[[str], str]) -> str:
    offset = g.pilot.x - CORE[0]
    toward = key("left" if offset > 0 else "right")
    if abs(offset) > SPEED / 4:
        return f"Release {key('focus')}. Fly {toward} to center."
    aim = "" if g.pilot.focus else f"Hold {key('focus')}. "
    target = "turret" if g.turret_hp else "core"
    return f"{aim}Tap {toward} to line up with the {target}."


def danger_hint(g: Game) -> str:
    """Keep immediate warnings available even in a practice flight without coaching."""
    if g.beam and not g.beam.active:
        direction = "right" if g.beam.target[0] < 640 else "left"
        return f"Beam locked! Move {direction} of the dashed line."
    if g.hunter and hypot(g.pilot.x - g.hunter.x, g.pilot.y - g.hunter.y) < g.hunter.radius + 48:
        return "Release Focus. Leave the marked circle!"
    if g.mission == 4 and g.mirror_lanes:
        if any(abs(x - g.pilot.x) < 65 for x in g.mirror_lanes):
            return "Red shots on your lane! Release Focus and dodge."
        return "Keep clear of the red firing lanes."
    if g.flank_danger:
        if abs(g.pilot.x - CORE[0]) >= 50:
            return "Flankers locked! Release Focus and cross."
        return "Flankers locked! Release Focus and tap UP to dodge."
    return ""


def plan_hint(
    g: Game,
    *,
    last: bool = False,
    fire: str = "Z",
    auto: bool = False,
    takeover: bool = False,
    guide: bool = False,
    rewind: str = "R",
    speed: int = 100,
    key: Callable[[str], str] = str.upper,
) -> str:
    """Recommend a maneuver based on current threats and relay progress."""
    start = g.tick + 1 - g.sync
    wing = coverage(g.echoes, start)
    offset = g.pilot.x - CORE[0]
    middle = abs(offset) < 50
    if last and not g.opened and not wing:
        return "No link possible. Pause and choose Restart sortie."
    if warning := danger_hint(g):
        return warning
    if g.opened:
        if (
            g.mission == 3
            and (not g.node_down or g.difficulty == 2)
            and g.tick < 19 * HZ
            and not any(f.lock and f.kind == "tracker" for f in g.fighters)
        ):
            return "Trackers inbound. Hold the wing and draw their aim."
        if g.difficulty == 2 and not middle and g.tick < g.opened + HZ // 3:
            return "Link complete. Hold the wing a moment."
        if middle and any(f.flanker and f.age < HZ for f in g.fighters):
            return "Flankers closing. Tap Up when they lock."
        if guide and AIM_LANE < abs(offset) <= SPEED / 4:
            return _center_aim(g, key)
        if not middle:
            return "Release Focus and cross to the center."
        return (
            "Focus fire on the turret." if g.turret_hp else "Keep firing. Hold Focus on the core."
        )
    if takeover:
        # The formation is fixed here. Never suggest saving or replacing a recording.
        if g.mission == 1 and not g.legacy and not g.crossed and g.tick + 1 >= g.cross_end:
            return "Light missed. Take control before the long light."
        if g.mission == 2 and not paired_window(g.echoes, start):
            return "Practice your aim. Linking needs two recorded wings."
        if not wing or (g.mission == 1 and not coverage(g.echoes, start, "left")):
            return "Practice holding a wing. Your recordings stay fixed."
    if g.mission == 1:
        if left := coverage(g.echoes, start, "left"):
            if not g.crossed and not (takeover and g.legacy):
                if g.tick + 1 >= g.cross_end:
                    return "Missed the light. Rewind and keep your left echo."
                if g.pilot.x >= CROSS_X:
                    if guide:
                        return f"Past the line. Use {key('left')} to get back across."
                    return "Return to center. Cross right on the long light."
                if g.tick < CROSS_START:
                    return "Fire from center. Fly right on Mara’s long light."
                if guide:
                    return f"Long light! Release {key('focus')} and fly {key('right')} now."
                return "Long light! Release Focus and fly RIGHT now."
            return f"Fire at the right switch. Left echo holds {interval(*left[:2])}."
        if coverage((g.track,), wing="left"):
            return "Left switch recorded. Rewind and save this echo."
        if coverage(g.echoes, wing="left"):
            return "Missed the link. Rewind and keep your left echo."
        return "Fire now. Record LEFT through 18 s and save."
    if g.mission == 2:
        if shared := paired_window(g.echoes, start):
            if guide:
                if abs(offset) > AIM_LANE:
                    return _center_aim(g, key)
                if g.turret_hp:
                    return f"Hold {key('focus')} and fire. Break the center turret first."
                if g.sync:
                    return "All three lit. Keep firing down the center."
            return f"Fire down the center. Wings overlap {interval(*shared)}."
        if paired_window(g.echoes):
            return "Missed the link. Rewind and keep both wing echoes."
        if paired_window((*g.echoes, g.track)):
            return "Wings aligned. Rewind and save. Fly center next."
        if wing:
            return f"Record {other_lane(wing[2]).upper()} to match {interval(*wing[:2])}."
        if guide and coverage(g.echoes):
            return f"Overlap missed. Hold {rewind} and keep your first wing."
        if sustained_relay(g.track):
            return "Wing recorded. Rewind and save this echo."
        if coverage(g.echoes):
            return "Missed the overlap. Rewind to line up the next pass."
        return "Fire now. Record LEFT through 18 s and save."
    if g.mission == 3:
        if g.tick < 2 * HZ:
            return "Fire down the middle for 2 s before moving."
        if not wing and g.tick < NODE_LOCK:
            if guide and abs(g.pilot.x - NODE[0]) <= AIM_LANE:
                dy = NODE[1] - g.pilot.y
                if abs(dy) > AIM_LANE:
                    return f"Use {key('up' if dy < 0 else 'down')} to line up over the node."
                return "On the node. Hold here until 8 s to bait a strike."
            return "Fly left. Record over the node at 8 s to cut trackers."
        if guide and NODE_LOCK <= g.tick < NODE_LOCK + HUNTER_WINDUP:
            if g.hunter and g.hunter.over_node():
                return "Strike aimed at the node. Stay clear of the ring."
            if not wing and (mark := hunter_target((g.track,), NODE_LOCK)):
                if mark.over_node():
                    return "Node lined up. Keep firing on the left through 18 s."
                return "Node missed. You can still record a wing."
        if g.node_down and g.tick < 12 * HZ:
            return "Node down. The tracker wave is disabled."
    if g.mission == 4 and not coverage(g.echoes) and -HZ <= g.copy_age < COPY_LENGTH:
        action = "Hold" if auto else "Release"
        if guide and mirror_bursts(g.track):
            return f"Copy armed. {action} {fire} to limit red fire."
        return f"{action} {fire} through the scan to silence your copy."
    if paired_window(g.echoes, start):
        return "Echoes cover both relays. Focus fire on the center."
    if guide and not g.mission:
        # Both lights can still be on after the last viable sync start.
        recorded = wing or coverage(g.echoes)
        if g.sync and (wing or not recorded):
            return "Both lit. Keep firing until the armor opens."
        if recorded:
            wing = _reachable_wing(g)
            if not wing:
                hold = REWIND / HZ * 100 / speed
                return f"Link missed. Hold {rewind} for {hold:g} s to rewind."
    if wing:
        target = other_lane(wing[2])
        if guide and not g.mission and g.inputs and (hint := _line_up(g, target, fire, auto)):
            return hint
        if g.mission == 4 and g.tick < 14 * HZ:
            if g.silent_copy:
                return f"Silent copy. Take the {target} relay."
            return f"Watch for red lanes. Take the {target} relay at 14 s."
        return f"Fire at the {target} relay. Echo holds {interval(*wing[:2])}."
    if route := sustained_relay(g.track):
        if guide and not g.mission:
            if g.tick < 18 * HZ and not g.rewind:
                return "Wing recorded. Keep firing through 18 s."
            return f"{route[1].capitalize()} ready. Hold {rewind} for {REWIND / HZ * 100 / speed:g} s to rewind."
        return f"Wing recorded. Hold {rewind}, then save the echo."
    if coverage(g.echoes):
        return "Link missed. Keep your echo and try again."
    if guide and not g.mission:
        target = "right" if g.pilot.x > 640 and not middle else "left"
        if hint := _line_up(g, target, fire, auto):
            return hint
        if g.tick < OPEN:
            return "On target. Keep firing through 18 s."
        return "Keep firing to record the wing."
    if g.tick < OPEN:
        if middle or not g.inputs or not g.inputs[-1].fire:
            return "Fire from launch. Release Focus and fly left."
        return f"Keep firing. Focus under a wing. Relays in {(OPEN - g.tick) / HZ:.1f} s."
    return "Keep firing under a wing to record relay hits."


def next_plan(g: Game, tracks: tuple[Track, ...], rewinds: int | None) -> tuple[str, str]:
    """Plan the next flight for the selected formation and remaining rewinds."""
    if isinstance(g, Convoy):
        if not tracks:
            return (
                "Follow left, center, right. Hold left at 13 s.",
                "Save that pass to cover a flank next time.",
            )
        if not any(track.volleys for track in tracks):
            return (
                "This formation has no recorded fire.",
                "Fire under a marked lane on your next pass.",
            )
        if g.last_hit:
            tick, lane = g.last_hit
            return (
                f"{SIDES[lane]} got through at {tick / HZ:.1f} s.",
                "Focus under that lane before the dive. Check Squadron paths.",
            )
        return (
            "Watch for the next gap when a recording ends.",
            "Cover the other flank, then reinforce the center at 29 s.",
        )
    if rewinds == 0:
        return "Drive empty. Restart with a full charge.", "Your campaign progress is safe."
    wing = coverage(tracks)
    if g.mission == 1:
        if left := coverage(tracks, wing="left"):
            return (
                f"Left echo holds {interval(*left[:2])}.",
                "Fly right on the long light. Only you can link right.",
            )
        return (
            "Only a recording can hold left.",
            "Fire at the left switch through 18 s and save it.",
        )
    if g.mission == 2:
        if shared := paired_window(tracks):
            return (
                f"Wings overlap {interval(*shared)}.",
                "Fly center. Focus on the turret, then the core.",
            )
        if wing:
            side = other_lane(wing[2])
            first = (
                "Your wings do not overlap for half a second."
                if coverage(tracks, wing=side)
                else "One wing covered. Save another recording."
            )
            return first, f"Record the {side} wing during {interval(*wing[:2])}."
        return "Record the left wing through 18 s.", "Both wings need separate echoes."
    if rewinds == 1 and not wing:
        return (
            "Last rewind. This selection cannot link.",
            "Choose a wing recording or restart the sortie.",
        )
    if g.outcome == "strike":
        return "The hunter fired at your recording.", "Release Focus. Leave the ring within 1.5 s."
    if g.mirror_hit:
        return (
            "A red copy hit you with your recorded fire.",
            "Dodge the red lanes or record silent scans.",
        )
    if shared := paired_window(tracks):
        return (
            f"Both relays covered {interval(*shared)}.",
            "Focus fire on the center turret and core.",
        )
    if wing:
        side = other_lane(wing[2])
        if not g.mission:
            return (
                f"Your echo takes {wing[2]}. You take {side}.",
                f"Fire from launch. Keep {side} lit {interval(*wing[:2])}.",
            )
        first = f"{wing[2].capitalize()} echo holds {interval(*wing[:2])}."
        if g.mission == 3:
            if mark := hunter_target(tracks, NODE_LOCK):
                node = "draws fire onto" if mark.over_node() else "misses"
                first += f" Echo {mark.owner} {node} the node."
            return first, f"Fire center for 2 s. Fly {side}. Watch for trackers."
        if g.mission == 4:
            if not any(mirror_bursts(t) for t in tracks):
                return first, f"Silent formation. Fly {side} and fire from launch."
            return first, f"Take the {side} wing. Dodge any marked lanes."
        return first, f"Fly {side} and fire. Release Focus to cross."
    if not g.mission and (recorded := coverage((g.track,))):
        return (
            "This selection leaves both relays open.",
            f"Save this flight to keep the {recorded[2]} relay.",
        )
    if g.stats[0].left or g.stats[0].right:
        return "No wing held in this selection.", "Keep firing on one wing for half a second."
    if g.outcome == "beam":
        return (
            "Shoot the center turret before it fires.",
            "Hold Focus while firing to break it faster.",
        )
    if g.mission == 3:
        return (
            "Fire down the middle for two seconds.",
            "Go left. Fire through 18 s and save your route.",
        )
    if not g.mission:
        return (
            "Fire from launch. Stop under the left relay.",
            "Hold Focus and fire through 18 s, then rewind.",
        )
    return (
        "Fire from launch. Fly left and hold through 18 s.",
        "Save the recording for your next flight.",
    )
