"""Echo Trials. The pilot and recordings use the same flight model as the campaign."""

from dataclasses import dataclass
from math import hypot, sin, tau
from typing import NamedTuple

from .sim import HZ, RELAY_HOLD, REWIND, SYNC, Event, Game, Input, Pose, Shot, Track

TRIAL_BASE = 6
TARGET_Y, TARGET_R = 175, 34
BLOCK_Y, BLOCK_H = 260, 18
FUSE_R = 44
LEFT, CENTER, RIGHT = 240, 640, 1040


class Wave(NamedTuple):
    """Light every target together for hold ticks within [start, end]."""

    start: int
    end: int
    targets: tuple[int, ...]
    hold: int = SYNC


class Field(NamedTuple):
    """A vertical strip lethal to the cockpit from start through end."""

    x: int
    radius: int
    start: int
    end: int


@dataclass(frozen=True, slots=True)
class Spec:
    name: str
    goal: str
    hint: str
    slots: int
    waves: tuple[Wave, ...]
    par_seconds: int
    par_volleys: int
    ammo: int = 0
    barrier: bool = False
    fields: tuple[Field, ...] = ()
    fuse: tuple[int, int] | None = None

    @property
    def limit(self) -> int:
        return self.waves[-1].end

    @property
    def mastery(self) -> tuple[str, str]:
        return f"Clear by {self.par_seconds} s", f"Squad volleys ≤ {self.par_volleys}"


_SPLIT = (LEFT, RIGHT)
_TRIO = (LEFT, CENTER, RIGHT)
_GATES = (Field(440, 42, 2 * HZ, 5 * HZ), Field(840, 42, 2 * HZ, 5 * HZ))

TRIALS = (
    Spec(
        "Duet",
        "Hold both wings together for half a second.",
        "Fire left at 2 s. Save the flight, then match it on the right.",
        1,
        (Wave(2 * HZ, 9 * HZ, _SPLIT),),
        4,
        24,
    ),
    Spec(
        "Fork",
        "Light the center, then split to hold both wings.",
        "Record center first. Move left while your next flight takes right.",
        1,
        (Wave(HZ, 4 * HZ, (CENTER,)), Wave(5 * HZ, 10 * HZ, _SPLIT)),
        7,
        34,
    ),
    Spec(
        "Triad",
        "Keep all three targets lit at once.",
        "Give each flight one lane. Start each burst on the same count.",
        2,
        (Wave(3 * HZ, 8 * HZ, _TRIO),),
        5,
        30,
    ),
    Spec(
        "Shutter",
        "Hold left and center past the moving shot barrier.",
        "Wait for the bar to slide between the lanes around 4 s.",
        1,
        (Wave(2 * HZ, 11 * HZ, (LEFT, CENTER)),),
        5,
        24,
        barrier=True,
    ),
    Spec(
        "Homecoming",
        "Escape the center field, link both wings, then return.",
        "Split before 2 s. Bring one ship back after the field drops.",
        1,
        (Wave(3 * HZ, 5 * HZ, _SPLIT), Wave(6 * HZ, 10 * HZ, (CENTER,))),
        8,
        33,
        fields=(Field(CENTER, 110, 2 * HZ, 5 * HZ),),
    ),
    Spec(
        "Crossover",
        "Shift the link from left and center to center and right.",
        "Leave one ship in the middle. Cross both gates after 5 s.",
        1,
        (Wave(2 * HZ, 5 * HZ, (LEFT, CENTER)), Wave(6 * HZ, 11 * HZ, (CENTER, RIGHT))),
        9,
        44,
        barrier=True,
        fields=_GATES,
    ),
    Spec(
        "Four Rounds",
        "Link both wings with four volleys per ship.",
        "Wait for the opening. A short burst at 3 s is enough.",
        1,
        (Wave(3 * HZ, 8 * HZ, _SPLIT, HZ // 5),),
        5,
        7,
        ammo=4,
    ),
    Spec(
        "Reserve",
        "Split your ammo between two links on opposite wings.",
        "Keep the center pilot still. Save half a magazine for the right.",
        1,
        (
            Wave(2 * HZ, 4 * HZ, (LEFT, CENTER), HZ // 5),
            Wave(6 * HZ, 9 * HZ, (CENTER, RIGHT), HZ // 5),
        ),
        7,
        16,
        ammo=10,
    ),
    Spec(
        "Rotation",
        "Cover three pairs with just one echo and limited ammo.",
        "Fly left, left, center. Match it with center, right, right.",
        1,
        (
            Wave(2 * HZ, 4 * HZ, (LEFT, CENTER), 3 * HZ // 10),
            Wave(5 * HZ, 7 * HZ, _SPLIT, 3 * HZ // 10),
            Wave(8 * HZ, 11 * HZ, (CENTER, RIGHT), 3 * HZ // 10),
        ),
        10,
        36,
        ammo=22,
    ),
    Spec(
        "Ignition",
        "Sacrifice a flight to the fuse, then light the center.",
        "Fly straight up into the ring. Save the loss to power the target.",
        1,
        (Wave(2 * HZ, 7 * HZ, (CENTER,)),),
        4,
        12,
        fuse=(CENTER, 360),
    ),
    Spec(
        "Last Volley",
        "Light both wings with one echo that must hit the fuse.",
        "Fire left as you fly into the ring. Your shots outlive your ship.",
        1,
        (Wave(2 * HZ, 9 * HZ, _SPLIT, HZ // 10),),
        5,
        18,
        fuse=(LEFT, 460),
    ),
    Spec(
        "Final Chord",
        "Power the fuse, link left and center, then hold all three.",
        "Send one flight to the ring. Split early and shoot past the bar.",
        3,
        (Wave(2 * HZ, 5 * HZ, (LEFT, CENTER)), Wave(7 * HZ, 12 * HZ, _TRIO)),
        10,
        50,
        ammo=24,
        barrier=True,
        fields=_GATES,
        fuse=(RIGHT, 360),
    ),
)


class Trial(Game):
    """A timed sequence of links. Missed waves still allow recording later shots."""

    def __init__(self, index: int, echoes: tuple[Track, ...] = ()):
        if type(index) is not int or index not in range(len(TRIALS)):
            raise ValueError("unknown trial")
        self.index = index
        self.spec = TRIALS[index]
        if len(echoes) > self.spec.slots:
            raise ValueError("too many echoes for this trial")
        super().__init__(echoes)
        self.mission = TRIAL_BASE + index
        self.phase = 0
        self.missed = 0
        self.reason = ""
        self.ammo = self.spec.ammo
        self.volleys = 0
        self.powered = self.spec.fuse is None
        self.blocks = self._barriers()
        self._start_wave()

    @property
    def wave(self) -> Wave:
        return self.spec.waves[self.phase]

    @property
    def earned(self) -> tuple[bool, bool]:
        return (
            self.outcome == "won" and self.tick <= self.spec.par_seconds * HZ,
            self.outcome == "won" and self.volleys <= self.spec.par_volleys,
        )

    @property
    def medal(self) -> int:
        return int(self.outcome == "won") + sum(self.earned)

    @property
    def rank(self) -> tuple[int, int, int, int]:
        return -self.medal, len(self.echoes), self.volleys, self.tick

    def _start_wave(self) -> None:
        self.sync = 0
        self._last_hit = [-HZ] * len(self.wave.targets)
        self.lights = (False,) * len(self.wave.targets)

    def _barriers(self) -> tuple[tuple[float, int], ...]:
        if not self.spec.barrier:
            return ()
        return ((440 + 200 * sin(tau * self.tick / (8 * HZ)), 156),)

    def _impact(self, shot: Shot) -> str:
        if abs(shot.y - BLOCK_Y) <= BLOCK_H / 2 and any(
            abs(shot.x - x) <= width / 2 for x, width in self.blocks
        ):
            return "hit"
        if abs(shot.y - TARGET_Y) <= TARGET_R:
            for i, x in enumerate(self.wave.targets):
                if shot.inside(x, TARGET_Y, TARGET_R):
                    if self.tick >= self.wave.start and self.powered:
                        if self.tick - self._last_hit[i] > RELAY_HOLD:
                            self.events.append(Event("relay", x, TARGET_Y, shot.owner))
                        self._last_hit[i] = self.tick
                    return "hit"
        return ""

    def _in_fuse(self, pose: Pose) -> bool:
        fuse = self.spec.fuse
        return fuse is not None and hypot(pose.x - fuse[0], pose.y - fuse[1]) <= FUSE_R

    def _check_fields(self) -> None:
        if fuse := self.spec.fuse:
            if self._in_fuse(self.pilot):
                self.fatal_source = "fuse"
                self.reason = "Fuse struck. Save this flight to power the next one."
            if not self.powered and any(
                echo.duration == self.tick and echo.cause == "hit" and self._in_fuse(echo.poses[-1])
                for echo in self.echoes
            ):
                self.powered = True
                self.events.append(Event("cross", *fuse))
        for field in self.spec.fields:
            if self.tick == field.start:
                self.events.append(Event("warning", field.x, 360))
            if (
                field.start <= self.tick <= field.end
                and abs(self.pilot.x - field.x) <= field.radius
            ):
                self.fatal_source = "field"
                self.reason = "Caught in a live field. Cross before it lights or after it drops."

    def _check_wave(self) -> None:
        self.lights = tuple(self.tick - last < RELAY_HOLD for last in self._last_hit)
        self.sync = self.sync + 1 if all(self.lights) else 0
        self.peak_sync = max(self.peak_sync, self.sync)
        if self.sync == self.wave.hold:
            self.events.append(Event("unlock", CENTER, TARGET_Y))
        elif self.tick == self.wave.end:
            self.missed += 1
            self.events.append(Event("miss", CENTER, TARGET_Y))
            if not self.reason:
                self.reason = self._miss_reason()
        else:
            return
        if self.phase + 1 < len(self.spec.waves):
            self.phase += 1
            self._start_wave()
        elif self.missed:
            self.outcome = "timeout"
        else:
            self.outcome = "won"
            self.reason = "Every wave linked."
            self.events.append(Event("won", CENTER, TARGET_Y))

    def _miss_reason(self) -> str:
        if not self.powered:
            return "No power. Save a flight that hits the fuse before the link."
        wave = f"Wave {self.phase + 1} missed."
        if self.spec.ammo and not self.ammo:
            return f"{wave} Ammo spent. Save a burst for the opening."
        if len(self.echoes) + 1 < len(self.wave.targets):
            return f"{wave} Save this lane and cover another on the next pass."
        return f"{wave} Match all bursts for {self.wave.hold / HZ:.1f} s without a gap."

    def step(self, controls: Input) -> None:
        self.events = []
        if self.outcome != "flying":
            return
        self.tick += 1
        self.inputs.append(controls)
        self._fly(controls._replace(fire=False) if self.spec.ammo and not self.ammo else controls)
        self.volleys += sum(event.kind == "fire" for event in self.events)
        if self.spec.ammo and self.tick in self.track.volleys:
            self.ammo -= 1
        self.blocks = self._barriers()
        if self.tick == self.wave.start:
            self.events.append(Event("relays", CENTER, TARGET_Y))
        self._check_fields()
        self._tracers()
        if self.fatal_source:
            self.outcome = "hit"
            self.events.append(Event("death", self.pilot.x, self.pilot.y, 0))
        else:
            self._check_wave()
        if self.outcome == "flying" and self.rewind == REWIND:
            self.outcome = "rewind"
            self.reason = "Rewound. Save this flight to replay its shots."
        if self.outcome != "flying":
            self.track.cause = self.outcome
