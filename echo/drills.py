"""Shielded Split Gate lessons and the shared guided flight display."""

from math import hypot
from typing import TYPE_CHECKING

from . import mastery
from .campaign import AIM_LANE, ROUTES, coverage, interval
from .dialogue import SCRIPT
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas
from .sim import (
    CORE,
    CORE_HP,
    HZ,
    OPEN,
    RELAYS,
    REWIND,
    SHIELD_GRACE,
    SYNC,
    TURRET_HP,
    Game,
    Input,
    Track,
)
from .training import SAVE, prepared

if TYPE_CHECKING:
    from .ui import Interface

LESSONS = ("Flight controls", "Record a wing", "Link the relays")
_TARGET_Y = 570
_RADIUS = 44
_CALL = 7 * HZ // 2  # Mara's longest guided call runs for 3.39 seconds.


class Drill:
    def __init__(self, index: int, echo: Track | None = None, *, guided: bool = False):
        self.index = index
        self.guided = guided
        self._wrong_way = 0
        self.passed = False
        self.result = ""
        self.hold = 0
        if index == 2 and echo is None:
            if guided:
                raise ValueError("Guided flight two needs the pilot’s own recording.")
            echo = prepared(0, 1)[0]
        self.game = Game((echo,) if index == 2 and echo else ())

    @property
    def done(self) -> bool:
        return bool(self.result)

    @property
    def target(self) -> int:
        if self.guided and self.game.opened:
            return CORE[0]
        return RELAYS[int(self.index == 2)][0]

    def message(self) -> tuple[str, str] | None:
        """Keep the same radio line active for voice playback and captions."""
        g = self.game
        if not self.guided or self.done:
            return None
        if self.index == 1 and 2 * HZ <= g.tick < 2 * HZ + _CALL:
            return SCRIPT["mara_plan"]
        if self._wrong_way and g.tick < self._wrong_way + _CALL:
            return SCRIPT["mara_left"]
        if g.opened and g.tick < g.opened + _CALL:
            return SCRIPT["mara_brother"]
        return None

    @property
    def aligned(self) -> bool:
        p = self.game.pilot
        if self.index == 0:
            return hypot(self.target - p.x, _TARGET_Y - p.y) <= _RADIUS
        return abs(self.target - p.x) <= AIM_LANE

    def step(self, controls: Input) -> None:
        if self.done:
            return
        g = self.game
        # Retain the real waves, shot travel, collisions and relay timing. Keep
        # the Story shield active so missing a dodge never ends the exercise.
        g.invulnerable = SHIELD_GRACE + 1
        g.step(controls)
        if self.index == 0:
            aiming = self.aligned and controls.focus and controls.fire
            self.hold = self.hold + 1 if aiming else 0
            if self.hold == HZ:
                self.passed = True
                self.result = "You held focused fire on target. Release Focus to cross faster."
            elif g.outcome != "flying":
                self.result = "Stay inside the ring. Hold Focus and fire together for one second."
        elif self.index == 1:
            self.hold = self.hold + 1 if g.lit[0] else 0
            if g.outcome == "timeout":
                self.result = "Time expired. Hold Rewind once the left relay is recorded."
            elif g.outcome == "rewind":
                if wing := coverage((g.track,), wing="left"):
                    self.passed = True
                    window = interval(*wing[:2])
                    self.result = (
                        f"Shots hold left at {window}, even after your echo fades. Fly right next."
                        if wing[1] > g.tick
                        else f"Your echo holds left at {window}. Fly right next."
                    )
                elif g.tick < OPEN:
                    self.result = (
                        "You rewound early. Keep firing on the left through 16–18 seconds."
                    )
                elif g.stats[0].left:
                    self.result = "The signal broke. Keep the left relay lit for half a second."
                else:
                    self.result = (
                        "No left relay hits. Fire from the gold lane as the clock hits 16."
                    )
        elif self.guided and g.opened:
            if g.outcome == "won":
                self.passed = True
                self.result = "Carrier destroyed. Mara’s ferry is through. All 86 aboard are safe."
            elif g.outcome == "rewind":
                self.result = "Once the armor opens, stay in this flight. Fire at the center."
            elif g.outcome == "timeout":
                self.result = (
                    "Cross to center as the armor opens. Record again for an earlier link."
                )
        elif g.opened:
            self.passed = True
            self.result = "Both relays held for half a second. The center core is exposed."
        elif g.outcome == "rewind":
            self.result = "Your echo is ready. Stay on this flight and fire at the right relay."
        elif g.outcome == "timeout" or not coverage(g.echoes, g.tick + 1 - g.sync, "left"):
            if g.stats[0].right:
                self.result = "The overlap was too short. Fire before the echo lights the left."
            else:
                self.result = "Your echo took the left. Fly right and fire before the relays open."
        elif (
            self.guided
            and not self._wrong_way
            and controls.dx < 0
            and g.pilot.x < CORE[0] - 160
            and g.tick <= OPEN - _CALL
        ):
            # Leave time for the whole correction before the pilot can link.
            self._wrong_way = g.tick


def _instruction(ui: "Interface", d: Drill) -> tuple[str, str, float]:
    """Return the current task's label, prompt and progress."""
    g = d.game
    focus = ui.key("focus")
    fire = ("release " if ui.a.settings.auto_fire else "hold ") + ui.key("fire")
    if d.guided and g.opened and d.aligned:
        if not (g.pilot.focus and g.inputs[-1].fire):
            return "CENTER LANE", f"Hold {focus} to aim and {fire} to fire straight up.", 0
        if g.turret_hp:
            return "TURRET", "Stay on target. The core is behind it.", 1 - g.turret_hp / TURRET_HP
        return "CORE EXPOSED", "Keep firing.", 1 - g.core_hp / CORE_HP
    if d.index == 1 and (d.hold >= SYNC or coverage((g.track,), wing="left")):
        if g.tick < SAVE and not g.rewind and g.lit[0]:
            return "LEFT RECORDED", "Keep firing through 18 seconds for a longer window.", 1.0
        if d.guided:
            return (
                "LEFT RECORDED",
                f"You’re safe. Hold {ui.key('rewind')} for {REWIND / HZ:.1f} s to rewind now.",
                g.rewind / REWIND,
            )
        return (
            "LEFT RECORDED",
            f"Hold {ui.key('rewind')} for 0.6 seconds to end this recording.",
            g.rewind / REWIND,
        )
    if not d.aligned:
        dx, dy = d.target - g.pilot.x, _TARGET_Y - g.pilot.y
        direction = "left" if dx < 0 else "right"
        if d.index == 0 and abs(dy) > abs(dx):
            direction = "up" if dy < 0 else "down"
        key = ui.key(direction)
        if abs(dx) < 120 and (d.index or abs(dy) < 120):
            goal = "ring" if d.index == 0 else "lane"
            return "FINE CONTROL", f"Hold {focus} to slow down. Tap {key} to enter the {goal}.", 0
        if d.index == 0:
            return "STEER", f"Use {key} to move your white cockpit diamond into the ring.", 0
        release = f"Release {focus}. " if not d.guided or g.pilot.focus else ""
        if d.guided and g.opened:
            return "ARMOR OPEN", f"{release}Use {key} to cross to the center lane.", 0
        return (
            "TAKE THE RIGHT" if d.index == 2 else "TAKE THE LEFT",
            f"{release}Use {key} to reach the gold lane and {fire} to fire.",
            0,
        )
    if d.index == 0:
        return (
            "FOCUSED FIRE",
            f"Hold {focus} to tighten your shots and {fire} to fire for one second.",
            d.hold / HZ,
        )
    if g.tick < OPEN:
        tip = f"Hold {focus} to aim and {fire} to fire. Keep shooting through 16 seconds."
        if 5 * HZ <= g.tick < 11 * HZ and g.inputs[-1].fire:
            tip = (
                "Your echo will repeat these shots. On the next pass you can fly right."
                if d.index == 1
                else "Watch your echo on the left. It repeats every turn and shot."
            )
        return f"RELAYS OPEN IN {(OPEN - g.tick) / HZ:.1f} s", tip, g.tick / OPEN
    if d.index == 1:
        return (
            "RECORD LEFT",
            f"Hold {focus} and {fire}. Light the left for half a second.",
            d.hold / SYNC,
        )
    if d.guided and g.sync:
        return "BOTH LIT", "Keep firing together for half a second.", g.sync / SYNC
    return (
        "LINK BOTH",
        f"Hold {focus} and {fire}. Match your echo for half a second.",
        g.sync / SYNC,
    )


def _aim(c: Canvas, d: Drill | mastery.Rehearsal) -> None:
    x = d.target
    color = TEAL if d.aligned else GOLD
    if isinstance(d, Drill) and d.index == 0:
        c.glow(x, _TARGET_Y, 84, (32, 63, 64) if d.aligned else (85, 52, 12))
        for quarter in range(4):
            c.arc(x, _TARGET_Y, _RADIUS, quarter / 4 + 0.024, 0.202, color, 3)
        c.arc(x, _TARGET_Y, _RADIUS + 9, 0, d.hold / HZ, WHITE, 4)
    else:
        for edge in (x - AIM_LANE, x + AIM_LANE):
            for dash in range(260, 655, 22):
                if abs(dash - d.game.pilot.y) > 48:
                    c.line((edge, dash), (edge, dash + 9), color, 2)
    for sign in (-1, 1):
        tip = x + sign * 60
        y = _TARGET_Y if d.index == 0 else d.game.pilot.y
        if abs(tip - d.game.pilot.x) > 25:
            c.poly([(tip, y), (tip + 12 * sign, y - 8), (tip + 12 * sign, y + 8)], color)


def draw_drill(ui: "Interface", drill: Drill | mastery.Rehearsal) -> None:
    c, g = ui.c, drill.game
    ui.a.scene.flight(g)
    if not (drill.guided and drill.aligned and g.pilot.focus and g.inputs[-1].fire):
        _aim(c, drill)
    if isinstance(drill, mastery.Rehearsal):
        label, hint, fraction = mastery.instruction(ui, drill)
        total = drill.total
        recording = drill.recording
    else:
        label, hint, fraction = _instruction(ui, drill)
        total = 2
        recording = drill.index == 1
    c.box(0, 0, 1280, 68, DARK)
    c.stripes(22, 19, ORANGE, h=9)
    if drill.guided:
        c.mono(f"GUIDED   /   {drill.index} OF {total}", 50, 19, TEAL, 13, tracking=2)
        c.text(ROUTES[g.mission].name.upper(), 23, 44, 20, WHITE, "display")
    else:
        c.mono(f"ACADEMY   /   0{drill.index + 1}", 50, 19, TEAL, 13, tracking=2)
        c.text(LESSONS[drill.index].upper(), 23, 44, 20, WHITE, "display")
    c.box(251, 13, 1, 42, LINE)
    c.mono(label, 276, 19, GOLD, 14, tracking=2)
    c.text(hint, 276, 45, 20, WHITE, max_w=783)
    c.box(276, 65, 783, 3, LINE)
    c.box(276, 65, 783 * fraction, 3, TEAL)
    c.mono("SHIELD ON", 1253, 18, TEAL, 13, "right")
    c.text(f"{g.tick / HZ:05.2f} s", 1255, 44, 25, WHITE, "display", "right")
    c.box(0, 671, 1280, 49, DARK)
    end = c.key(ui.key("fire"), 24, 695, "Hold to stop" if ui.a.settings.auto_fire else "Fire")
    end = c.key(ui.key("focus"), end, 695, "Focus")
    if recording:
        end = c.key(ui.key("rewind"), end, 695, "Rewind")
    end = c.key(ui.key("pause"), end, 695, "Pause")
    if ui.a.settings.story and (line := drill.message()):
        c.text(line[0] + "   /   " + line[1], 1255, 695, 19, GOLD, align="right", max_w=1255 - end)
        return
    note = "Only the white diamond takes damage in combat."
    if isinstance(drill, mastery.Rehearsal):
        note = mastery.note(drill)
    elif drill.guided and g.opened:
        note = "Destroy the carrier to get Mara’s ferry through."
    elif drill.index == 1:
        note = "Each echo repeats your movement and shots."
    elif drill.index == 2:
        if wing := coverage(g.echoes, g.tick + 1 - g.sync, "left"):
            note = f"Echo on left   /   {interval(*wing[:2])}      You on right"
        else:
            note = "Hold both relays for half a second."
    c.text(note, 1255, 695, 18, DIM, align="right", max_w=min(440, 1255 - end))
