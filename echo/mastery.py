"""Protected rehearsals for the later campaign flight plans."""

from typing import TYPE_CHECKING

from .campaign import AIM_LANE, ROUTES, coverage, interval
from .convoy import CONVOY, LANES, SIDES, Convoy
from .dialogue import SCRIPT
from .escort_lesson import escort_lane, escort_note, prepared_escort
from .radio import Line, call_ticks
from .sim import (
    COPY_LENGTH,
    CORE,
    CORE_HP,
    CROSS_START,
    CROSS_X,
    HUNTER_START,
    HZ,
    LIMIT,
    NODE,
    NODE_LOCK,
    OPEN,
    RELAYS,
    REWIND,
    SHIELD_GRACE,
    SYNC,
    TURRET_HP,
    Game,
    Input,
    Track,
    hunter_target,
    mirror_bursts,
    paired_window,
)
from .training import SAVE

if TYPE_CHECKING:
    from .ui import Interface


class Rehearsal:
    """One protected pass. Only confirmed recordings carry into the next pass."""

    guided = True

    def __init__(self, mission: int, difficulty: int, echoes: tuple[Track, ...] = ()):
        self.game: Game
        if mission == CONVOY:
            self.game = prepared_escort(difficulty)
            self.index = self.total = 1
        else:
            self.game = Game(echoes, mission=mission, difficulty=difficulty)
            self.index = len(echoes) + 1
            self.total = 3 if mission == 2 else 2
        self.passed = False
        self.result = ""
        self._left_end = max(
            (end for tr in echoes for _, end, side in tr.relay_windows if side == "left"),
            default=0,
        )

    @property
    def done(self) -> bool:
        return bool(self.result)

    @property
    def recording(self) -> bool:
        return self.index < self.total

    @property
    def side(self) -> str:
        return "left" if self.index == 1 else "right"

    def message(self) -> Line | None:
        """Time existing tactical calls locally, without triggering campaign conversations."""
        if self.recording or self.done:
            return None
        g = self.game
        if g.opened:
            cue = {1: "mara_back", 2: "kit_vault", 4: "kit_signal"}.get(g.mission)
            start = g.opened
        elif isinstance(g, Convoy):
            start, cue = (56 * HZ, "mara_cv_dock") if g.tick >= 56 * HZ else (HZ, "mara_cv_inbound")
        else:
            start, cue = {
                1: (0, "mara_cross"),
                2: (0, "kit_middle"),
                3: (HUNTER_START, "kit_mark"),
                4: (0, "kit_quiet"),
            }[g.mission]
        if cue and start <= g.tick < start + call_ticks(SCRIPT[cue]):
            return SCRIPT[cue]
        return None

    @property
    def wait_on_right(self) -> bool:
        g = self.game
        return bool(
            g.opened
            and (
                (g.mission == 3 and g.tick < 19 * HZ)
                or (g.difficulty == 2 and g.mission != 2 and g.tick < g.opened + HZ // 3)
            )
        )

    @property
    def target(self) -> int:
        g = self.game
        if isinstance(g, Convoy):
            return LANES[escort_lane(g)]
        if self.wait_on_right:
            return RELAYS[1][0]
        if g.opened:
            return CORE[0]
        if g.mission == 3 and g.tick < 2 * HZ:
            return CORE[0]
        if self.recording:
            return RELAYS[self.index - 1][0]
        if g.mission == 2 or (
            g.mission == 1 and not g.crossed and (g.tick < CROSS_START or g.pilot.x >= CROSS_X)
        ):
            return CORE[0]
        return RELAYS[1][0]

    @property
    def aligned(self) -> bool:
        return abs(self.target - self.game.pilot.x) <= AIM_LANE

    def step(self, controls: Input) -> None:
        if self.done:
            return
        g = self.game
        g.invulnerable = SHIELD_GRACE + 1
        g.step(controls)
        if g.outcome == "won":
            self.passed = True
            self.result = f"{ROUTES[g.mission].result}. Return to the flight plan to fly for real."
        elif isinstance(g, Convoy):
            if g.outcome == "convoy":
                assert g.last_hit
                tick, lane = g.last_hit
                self.result = f"Kestrel lost at {tick / HZ:g} s. Cover the {SIDES[lane].lower()} lane before the dive."
            elif g.outcome == "rewind":
                self.result = "Keep this formation. Stay with Kestrel until docking at 60 s."
        elif self.recording:
            self._record()
        elif g.outcome == "rewind":
            self.result = "Your recordings are safe. Stay on the final flight to destroy the core."
        elif g.outcome == "timeout":
            self.result = "After the link, focus fire on the center until the core breaks."
        elif not g.opened:
            self._check_link()

    def _record(self) -> None:
        g = self.game
        if g.mission == 3 and g.tick == NODE_LOCK:
            mark = hunter_target((g.track,), NODE_LOCK)
            if not mark or not mark.over_node():
                self.result = (
                    "Your 8 s position missed the node. Hold the left lane at the marked height."
                )
                return
        if (
            g.mission == 4
            and 0 <= g.copy_age < COPY_LENGTH
            and g.tick in g.track.volleys
            and mirror_bursts(g.track)
        ):
            self.result = f"Scanned shot at {g.tick / HZ:.2f} s. Stop firing just before the scan and wait for it to end."
            return
        if g.outcome == "timeout":
            self.result = "Time ran out. Hold Rewind when the recording is ready."
        elif g.outcome == "rewind" or g.tick + 1 == self._left_end:
            # The left window is half-open. Check it as the last lit tick ends,
            # even if the trainee has not pressed Rewind yet.
            wing = coverage((g.track,), wing=self.side)
            shared = paired_window((*g.echoes, g.track)) if g.echoes else None
            if g.echoes and not shared and (wing or g.outcome != "rewind"):
                self.result = (
                    "The wings need half a second together. Match the left echo’s firing window."
                )
            elif not wing:
                self.result = (
                    f"No sustained {self.side} hits. Fire through 16–18 s before rewinding."
                )
            elif g.outcome == "rewind":
                self.passed = True
                self.result = (
                    f"Wings overlap at {interval(*shared)}. Stay in the middle and fire on the next flight."
                    if shared
                    else f"Left echo ready for {interval(*wing[:2])}. Save this flight to keep it."
                )

    def _check_link(self) -> None:
        g = self.game
        start = g.tick + 1 - g.sync
        if g.mission == 1 and not g.crossed and g.tick + 1 >= g.cross_end:
            self.result = (
                "The long light passed. Start in the middle. Cross the line to the right at 14 s."
            )
        elif g.mission == 2 and not paired_window(g.echoes, start):
            self.result = (
                "The turret blocked your shots. Hold focused fire in the middle from launch."
                if g.turret_hp
                else "Center fire missed the overlap. Keep firing as both echoes light their wings."
            )
        elif not coverage(g.echoes, start, "left"):
            self.result = (
                "The left echo ran out of time. Fire on the right as the relays open at 16 s."
            )


def _steer(ui: "Interface", d: Rehearsal) -> str:
    g = d.game
    dx = d.target - g.pilot.x
    direction = ui.key("left" if dx < 0 else "right")
    focus = ui.key("focus")
    if abs(dx) <= 110:
        return f"Hold {focus} and tap {direction} to line up."
    release = f"Release {focus}. " if g.pilot.focus else ""
    return f"{release}Fly {direction} to the marked lane."


def instruction(ui: "Interface", d: Rehearsal) -> tuple[str, str, float]:
    """Give one immediate task and a progress bar, even with radio and scenes off."""
    g = d.game
    auto = ui.a.settings.auto_fire
    fire = ("Release " if auto else "Hold ") + ui.key("fire")
    aim = ui.key("focus")
    firing = g.inputs[-1].fire if g.inputs else auto
    if isinstance(g, Convoy):
        lane = SIDES[escort_lane(g)].upper()
        hint = (
            _steer(ui, d)
            if not d.aligned
            else f"{fire} to fire. Hold {aim} to intercept the raiders."
        )
        return f"{lane}   /   KESTREL {g.hull}/{g.max_hull}", hint, g.tick / LIMIT
    if d.wait_on_right:
        return "DRAW THEIR AIM", "Stay right for a moment. Cross when the center lane lights up.", 1
    if g.opened:
        if not d.aligned:
            return "ARMOR OPEN", _steer(ui, d), 0
        if g.turret_hp:
            return (
                "TURRET",
                f"{fire} to fire. Hold {aim} to clear the turret.",
                1 - g.turret_hp / TURRET_HP,
            )
        return (
            "CORE EXPOSED",
            f"{fire} to fire. Hold {aim} until the core breaks.",
            1 - g.core_hp / CORE_HP,
        )
    if d.recording and g.mission == 4 and -HZ <= g.copy_age < COPY_LENGTH:
        stop = "Hold" if auto else "Release"
        remaining = (COPY_LENGTH - g.copy_age) / HZ
        return (
            "SILENT PASS",
            f"{stop} {ui.key('fire')} now. Wait for the scan to end.",
            1 - remaining / (1 + COPY_LENGTH / HZ),
        )
    if d.recording and (
        paired_window((*g.echoes, g.track)) if g.echoes else coverage((g.track,), wing=d.side)
    ):
        if g.tick < SAVE and not g.rewind:
            return "WING RECORDED", "Keep firing through 18 s to give yourself more time.", 1
        return (
            "READY TO SAVE",
            f"Hold {ui.key('rewind')} for {REWIND / HZ:g} s to rewind now.",
            g.rewind / REWIND,
        )
    if g.mission == 1 and not d.recording and not g.crossed:
        if g.pilot.x >= CROSS_X:
            return (
                "RETURN LEFT",
                f"Fly {ui.key('left')} back across the line before crossing right.",
                0,
            )
        if g.tick >= CROSS_START:
            return "LONG LIGHT", f"Release {aim}. Fly {ui.key('right')} now. Keep firing.", 1
        hint = f"{fire} to fire. Stay here until 14 s." if d.aligned else _steer(ui, d)
        return "WAIT FOR THE LONG LIGHT", hint, g.tick / CROSS_START
    if g.mission == 3 and g.tick < 2 * HZ:
        return "CLEAR THE CENTER", f"{fire} to fire down the middle for 2 s.", g.tick / (2 * HZ)
    if g.mission == 3 and d.recording and g.tick < NODE_LOCK and d.aligned:
        dy = NODE[1] - g.pilot.y
        if abs(dy) > 50:
            key = ui.key("up" if dy < 0 else "down")
            return "BAIT THE HUNTER", f"Tap {key} to move onto the node.", 0
        return (
            "BAIT THE HUNTER",
            f"{fire} to fire. Keep the diamond here at 8 s.",
            g.tick / NODE_LOCK,
        )
    if g.sync:
        return "LINKING", "Keep firing until the armor opens.", g.sync / SYNC
    if g.mission == 2 and not d.recording:
        if not d.aligned:
            return "RETURN TO CENTER", _steer(ui, d), 0
        if g.turret_hp:
            return (
                "CLEAR THE TURRET",
                f"{fire} to fire. Hold {aim} to concentrate your shots.",
                1 - g.turret_hp / TURRET_HP,
            )
        return (
            "HOLD CENTER",
            f"{fire} to fire between both echoes. Stay in the middle.",
            min(1, g.tick / OPEN),
        )
    label = f"RECORD {d.side.upper()}" if d.recording else "TAKE THE RIGHT"
    if not d.aligned:
        action = "" if firing else f" {fire} to fire."
        return label, _steer(ui, d) + action, 0
    return (
        label,
        f"{fire} to fire. Hold {aim} to stay on target through 16–18 s.",
        min(1, g.tick / OPEN),
    )


def note(d: Rehearsal) -> str:
    g = d.game
    if isinstance(g, Convoy):
        return escort_note(g)
    if g.opened:
        return "Finish the core on this flight."
    if g.mission == 1:
        return "Only an echo can hold left. Only you can hold right."
    if g.mission == 2:
        if shared := paired_window(g.echoes):
            return f"Both echoes fire together at {interval(*shared)}."
        if left := coverage(g.echoes):
            return f"Match the left wing at {interval(*left[:2])}."
        return "Save both wings. Only you can hold center."
    if g.mission == 3:
        if d.recording:
            return (
                "The Hunter locks onto your 8 s position."
                if g.tick < NODE_LOCK
                else "Your echo will draw a strike onto the node."
            )
        return (
            "Node down. Fewer trackers."
            if g.node_down
            else "The Hunter marks your echo. Stay clear."
        )
    return (
        "The Beacon scans at 4 s, then every 8 s."
        if d.recording
        else "Your silent echo draws no return fire."
    )
