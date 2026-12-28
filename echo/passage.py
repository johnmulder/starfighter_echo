"""Guide the mailboat with the Marigold's landing lights."""

from math import ceil

from .console import MINT, PANEL
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas
from .sim import HZ

CUES = (2 * HZ, 9 * HZ // 2, 7 * HZ)
SHORT = HZ // 2
LONG = HZ
WINDOW = 3 * HZ // 5
SYNC_WINDOW = 2 * HZ // 5
SECTORS = ("LEFT", "CENTER", "RIGHT")


class Passage:
    """A manual sweep, or two passes with one lamp on each side of the ferry."""

    def __init__(self, shared: bool):
        self.shared = shared
        self.replaying = False
        self.status = "ready"
        self.tick = self.pulses = 0
        self.aim = 1
        self.failure = ""
        self.feedback = ""
        self.feedback_until = 0
        # A tap trips a fixed-duration relay. Only the third needs a held switch.
        self.recording: list[int] = []
        self.hold_start = 0
        self.lit_until = 0
        self._direction = 0
        self._fire = False

    @property
    def target(self) -> int:
        return min(self.pulses, 2)

    @property
    def due(self) -> int:
        return (self.recording if self.replaying else CUES)[self.target]

    @property
    def margin(self) -> int:
        return SYNC_WINDOW if self.replaying else WINDOW

    @property
    def holding(self) -> bool:
        return self.status == "running" and self.hold_start > 0

    @property
    def lamp(self) -> bool:
        return self.status == "running" and self.tick < self.lit_until

    @property
    def approach(self) -> float:
        """The pilot advances after each live short flash, never during recording."""
        if not self.pulses or (self.shared and not self.replaying):
            return 0.0
        if self.holding or self.pulses == 3:
            return 1.0
        travel = max(0, self.lit_until + SHORT - self.tick) / HZ
        return (self.pulses - travel) / 2

    @property
    def echo_lamp(self) -> bool:
        return (
            self.status == "running"
            and self.replaying
            and any(
                start <= self.tick < start + (LONG if i == 2 else SHORT)
                for i, start in enumerate(self.recording)
            )
        )

    def move(self, direction: int) -> None:
        """Move one detent on a press, including before a start or retry."""
        if not self.shared:
            self.aim = max(0, min(2, self.aim + direction))

    def start(self, *, left: bool = False, right: bool = False) -> None:
        """Latch held controls so confirming cannot fire or move a pre-aimed lamp."""
        if self.status not in ("ready", "next", "retry"):
            return
        if self.status == "next":
            self.replaying = True
        if self.shared:
            self.pulses = 0
            if not self.replaying:
                self.recording.clear()
        self.tick = CUES[self.target] - CUES[0]
        self.hold_start = self.lit_until = 0
        self._direction = int(right) - int(left)
        self._fire = True
        self.failure = self.feedback = ""
        self.status = "running"

    def step(self, left: bool, right: bool, fire: bool) -> None:
        """Sample held keys once per ship tick, including releases between taps."""
        if self.status != "running":
            return
        self.tick += 1
        if self.tick == self.feedback_until:
            self.feedback = ""
        pressed = fire and not self._fire
        self._fire = fire
        if self.holding:
            if self.tick >= self.lit_until:
                self.pulses = 3
                if self.shared and not self.replaying:
                    self.recording.append(self.hold_start)
                    self.status = "next"
                else:
                    self.status = "won"
            elif not fire:
                self.status = "retry"
                self.failure = "The long flash broke. Hold until the bar fills."
            return

        # Each press moves one detent. The beam stays put when the key is released.
        direction = int(right) - int(left)
        if direction and self._direction != direction:
            self.move(direction)
        self._direction = direction
        aligned = self.shared or self.aim == self.target
        if self.tick > self.due + self.margin:
            self.status = "retry"
            self.failure = (
                "Missed the flash. Press when the marker reaches the gold band."
                if aligned
                else "The beam was off target. Move it to the gold panel before firing."
            )
        elif pressed and (not aligned or self.tick < self.due - self.margin):
            self.feedback = "LAST PRESS TOO EARLY" if aligned else "LAST PRESS OFF TARGET"
            self.feedback_until = self.tick + HZ
        elif pressed:
            self.feedback = ""
            if self.pulses == 2:
                self.hold_start = self.tick
                # An early press must still cover the echo's entire long flash.
                self.lit_until = (max(self.tick, self.due) if self.replaying else self.tick) + LONG
            else:
                if self.shared and not self.replaying:
                    self.recording.append(self.tick)
                self.pulses += 1
                self.lit_until = self.tick + SHORT


def _instruments(c: Canvas, g: Passage) -> None:
    if not g.shared:
        for i, side in enumerate(SECTORS):
            x = 55 + 396 * i
            aiming = g.aim == i
            active = i == g.pulses
            color = MINT if i < g.pulses else GOLD if active else LINE
            c.box(x, 412, 378, 76, PANEL)
            c.box(x, 412, 378, 76, color, 2 if active else 1)
            c.text(side, x + 18, 438, 21, WHITE, "display")
            label = "SENT" if i < g.pulses else "TARGET" if active else "NEXT"
            c.mono(label, x + 358, 438, color if color != LINE else DIM, 14, "right")
            c.line((x + 18, 469), (x + 358, 469), LINE, 2)
            if aiming:
                c.box(x + 18, 467, 340, 4, TEAL)
                c.diamond(x + 189, 469, 10, WHITE)
            if g.lamp and i == (2 if g.holding else g.pulses - 1):
                c.disc(x + 189, 438, 10, GOLD)
                c.disc(x + 189, 438, 6, WHITE)
        return
    for i, side in enumerate(("PORT", "STARBOARD")):
        x = 55 + i * 594
        live = i == int(g.replaying)
        lit = g.lamp if live else g.echo_lamp
        color = GOLD if live else TEAL if g.replaying else DIM
        mode = "LIVE" if live else "ECHO" if g.replaying else "STANDBY"
        c.box(x, 412, 576, 76, PANEL)
        c.box(x, 412, 576, 76, color if live or lit else LINE, 2 if live else 1)
        c.text(side, x + 22, 438, 21, WHITE, "display")
        c.mono(mode, x + 22, 467, color, 14, tracking=2)
        for j in range(12):
            c.box(x + 245 + 22 * j, 440, 17, 20, color if lit else LINE)
        c.disc(x + 538, 450, 14, color, 2)
        c.disc(x + 538, 450, 9, WHITE if lit else DARK)


def _timing(c: Canvas, g: Passage, reduced: bool) -> None:
    """The gold band accepts a press. Replay marks follow the recorded switch times."""
    scale = 1150 / (9 * HZ)
    c.line((65, 546), (1215, 546), LINE, 2)
    for i in range(37):
        x = 65 + i * 1150 / 36
        height = 7 if i % 4 == 0 else 3
        c.line((x, 546 - height), (x, 546 + height), DIM if height == 7 else LINE)
    for i, cue in enumerate(g.recording if g.replaying else CUES):
        x = 65 + cue * scale
        color = MINT if i < g.pulses else GOLD if i == g.pulses else DIM
        c.mono("HOLD" if i == 2 else "TAP", x, 515, color, 15, "center", 2)
        c.box(x - g.margin * scale, 535, 2 * g.margin * scale, 22, color)
        c.line((x, 535), (x, 557), DARK, 2)
    for i, start in enumerate(g.recording):
        c.box(65 + start * scale, 564, (LONG if i == 2 else SHORT) * scale, 5, TEAL)
    x = 65 + g.tick * scale
    c.box(x - 4, 527, 8, 39, DARK)
    c.box(x - 2, 527, 4, 39, WHITE)
    if g.holding:
        fraction = (g.tick - g.hold_start) / (g.lit_until - g.hold_start)
        c.box(55, 575, 1170, 5, LINE)
        c.box(55, 575, 1170 * fraction, 5, MINT)
    if g.lamp and not reduced:
        c.glow(x, 546, 40, (116, 86, 32))


def _prompt(g: Passage) -> str:
    if g.status == "ready":
        if g.shared:
            return "Record two taps and a hold on port. Then match your echo on starboard."
        return "Aim at the gold target. Tap for left and center, then hold for right."
    if g.status == "next":
        return "Port recorded. Match the three flashes on starboard as your echo plays."
    if g.status == "retry":
        return g.failure
    if g.status == "won":
        return "The mailboat has the lights."
    if g.holding:
        return "Keep holding until the bar fills."
    if g._fire:
        if not g.shared and g.aim != g.target:
            return "Release and aim at the gold panel."
        return (
            "Release and press again."
            if g.tick >= g.due - g.margin
            else "Release before the next flash."
        )
    if not g.shared and g.aim != g.target:
        return "Move the beam " + ("left." if g.aim > g.target else "right.")
    action = "Hold" if g.pulses == 2 else "Tap"
    remaining = g.due - g.margin - g.tick
    if remaining > 0:
        return f"{action} in {ceil(10 * remaining / HZ) / 10:.1f} s"
    return action + " now"


def draw_passage(
    c: Canvas, g: Passage, fire_key: str, left_key: str, right_key: str, reduced: bool
) -> None:
    """Draw landing-light instruments below the forward window."""
    c.box(0, 352, 1280, 316, DARK)
    c.line((0, 352), (1280, 352), LINE)
    c.stripes(56, 382, ORANGE)
    title = "MANUAL BEAM"
    if g.shared:
        title = "SYNC STARBOARD" if g.replaying else "RECORD PORT"
    c.text(title, 88, 382, 23, WHITE, "display")
    if g.status == "running" and g.feedback:
        c.mono(g.feedback, 991, 382, ORANGE, 16, "right", 2)
    c.mono(f"{g.pulses} / 3   FLASHES", 1225, 382, TEAL, 16, "right", 2)
    _instruments(c, g)
    _timing(c, g, reduced)
    color = ORANGE if g.status == "retry" else MINT if g.pulses == 3 else GOLD
    c.text(_prompt(g), 55, 602, 24, color, max_w=1170)
    if g.status == "won":
        return
    action = "Hold on cue" if g.pulses == 2 else "Tap on cue"
    if g.status == "ready":
        action = "Start recording" if g.shared else "Start"
    elif g.status == "next":
        action = "Start starboard"
    elif g.status == "retry":
        action = "Retry pass" if g.shared else "Retry this flash"
    elif g.holding:
        action = "Hold until full"
    elif g._fire:
        action = "Release"
    x = c.key(fire_key, 55, 644, action)
    if not g.shared and not g.holding:
        c.key(left_key + " / " + right_key, x, 644, "Move beam")
    if g.holding:
        c.mono("KEEP HOLDING", 1225, 644, MINT, 14, "right", 2)
    elif g.status == "running" and not g._fire:
        hint = "PRESS IN GOLD" if g.shared or g.aim == g.target else "AIM FIRST"
        c.mono(hint, 1225, 644, DIM, 14, "right", 2)
