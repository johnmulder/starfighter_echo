"""Protected Split Gate exercises. Only the pilot's actual inputs advance a lesson."""

from math import hypot
from typing import TYPE_CHECKING

from .campaign import coverage, interval
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas
from .sim import HZ, OPEN, RELAYS, REWIND, SHIELD_GRACE, SYNC, Game, Input, Track
from .training import SAVE, prepared

if TYPE_CHECKING:
    from .ui import Interface

LESSONS = ("Flight controls", "Record a wing", "Link the relays")
_TARGET_Y = 570
_RADIUS = 44
_LANE = 28


class Drill:
    def __init__(self, index: int, echo: Track | None = None):
        self.index = index
        self.passed = False
        self.result = ""
        self.hold = 0
        if index == 2 and echo is None:
            echo = prepared(0, 1)[0]
        self.game = Game((echo,) if index == 2 and echo else ())

    @property
    def done(self) -> bool:
        return bool(self.result)

    @property
    def target(self) -> int:
        return RELAYS[int(self.index == 2)][0]

    @property
    def aligned(self) -> bool:
        p = self.game.pilot
        if self.index == 0:
            return hypot(self.target - p.x, _TARGET_Y - p.y) <= _RADIUS
        return abs(self.target - p.x) <= _LANE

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


def _instruction(ui: "Interface", d: Drill) -> tuple[str, str, float]:
    """The short label, next input and progress meter always describe the same task."""
    g = d.game
    focus = ui.key("focus")
    fire = ("release " if ui.a.settings.auto_fire else "hold ") + ui.key("fire")
    if d.index == 1 and (d.hold >= SYNC or coverage((g.track,), wing="left")):
        if g.tick < SAVE and not g.rewind and g.lit[0]:
            return "LEFT RECORDED", "Keep firing through 18 seconds for a longer window.", 1.0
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
        return (
            "TAKE THE RIGHT" if d.index == 2 else "TAKE THE LEFT",
            f"Release {focus}. Use {key} to reach the gold lane and {fire} to fire.",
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
    return (
        "LINK BOTH",
        f"Hold {focus} and {fire}. Match your echo for half a second.",
        g.sync / SYNC,
    )


def _aim(c: Canvas, d: Drill) -> None:
    x = d.target
    color = TEAL if d.aligned else GOLD
    if d.index == 0:
        c.glow(x, _TARGET_Y, 84, (32, 63, 64) if d.aligned else (85, 52, 12))
        for quarter in range(4):
            c.arc(x, _TARGET_Y, _RADIUS, quarter / 4 + 0.024, 0.202, color, 3)
        c.arc(x, _TARGET_Y, _RADIUS + 9, 0, d.hold / HZ, WHITE, 4)
    else:
        for edge in (x - _LANE, x + _LANE):
            for dash in range(260, 655, 22):
                if abs(dash - d.game.pilot.y) > 48:
                    c.line((edge, dash), (edge, dash + 9), color, 2)
    for sign in (-1, 1):
        tip = x + sign * 60
        y = _TARGET_Y if d.index == 0 else d.game.pilot.y
        if abs(tip - d.game.pilot.x) > 25:
            c.poly([(tip, y), (tip + 12 * sign, y - 8), (tip + 12 * sign, y + 8)], color)


def draw_drill(ui: "Interface", drill: Drill) -> None:
    c, g = ui.c, drill.game
    ui.a.scene.flight(g)
    _aim(c, drill)
    label, hint, fraction = _instruction(ui, drill)
    c.box(0, 0, 1280, 68, DARK)
    c.stripes(22, 19, ORANGE, h=9)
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
    if drill.index == 1:
        end = c.key(ui.key("rewind"), end, 695, "Rewind")
    c.key(ui.key("pause"), end, 695, "Pause")
    note = "Only the white diamond takes damage in combat."
    if drill.index == 1:
        note = "Each echo repeats your movement and shots."
    elif drill.index == 2:
        if wing := coverage(g.echoes, g.tick + 1 - g.sync, "left"):
            note = f"Echo on left   /   {interval(*wing[:2])}      You on right"
        else:
            note = "Hold both relays for half a second."
    c.text(note, 1255, 695, 18, DIM, align="right", max_w=440)
