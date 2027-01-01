"""Marigold's bridge clock, generator, orders and crew decisions."""

from functools import cache
from typing import NamedTuple

from .blackout import crossing_tick
from .convoy import LIFETIME, SIDES, WAVES, Convoy
from .sim import (
    BLACKOUT_PULSES,
    COPY_LENGTH,
    CROSS_START,
    HUNTER_PERIOD,
    HUNTER_START,
    HUNTER_WINDUP,
    HZ,
    LIMIT,
    NODE_LOCK,
    OPEN,
    SYNC,
    Game,
    Input,
    hunter_target,
    mirror_bursts,
)
from .training import CROSSING, prepared

NAV, COMMS, EMERGENCY = range(3)
SYSTEMS = ("Navigation", "Comms", "Emergency")
DECISION = 28 * HZ
# One third speed in the lamp sequence. The light still follows Kit's ship clock.
LAMP_START = 10 * HZ
CONTACT = OPEN + SYNC
TOLERANCE = HZ // 3
FRACTURE = 3
LAST_LIGHT = 4
WARNING = 2 * HZ
# Plot before the relays open. Later strikes still appear on the glass.
LOCKS = (HUNTER_START, NODE_LOCK, NODE_LOCK + HUNTER_PERIOD)


@cache
def standard_fracture() -> Game:
    """Run the training formation through a real, repeatable Hunter victory."""
    flight = Game(prepared(3, 1), mission=3)
    while flight.outcome == "flying":
        t = flight.tick
        right = 2 * HZ <= t < 2 * HZ + CROSSING
        left = 19 * HZ <= t < 19 * HZ + CROSSING
        flight.step(Input(dx=int(right) - int(left), fire=True, focus=not (left or right)))
    assert flight.outcome == "won"
    return flight


@cache
def standard_light() -> Game:
    """Wait out both volleys before crossing to the starboard relay."""
    flight = Game(prepared(4, 1), mission=4)
    while flight.outcome == "flying":
        t = flight.tick
        right = 14 * HZ <= t < 14 * HZ + CROSSING
        left = flight.opened is not None and flight.opened <= t < flight.opened + CROSSING
        flight.step(Input(dx=int(right) - int(left), fire=True, focus=not (left or right)))
    assert flight.outcome == "won"
    return flight


class Scan(NamedTuple):
    """All copies in one scan share a single cabin shutter cycle."""

    start: int
    first_shot: int | None

    @property
    def warning(self) -> int:
        return (self.first_shot or self.start) - WARNING

    @property
    def end(self) -> int:
        return self.start + COPY_LENGTH + HZ


def beacon_scans(flight: Game) -> tuple[Scan, ...]:
    """Only volleys reached during the actual clear can threaten Marigold."""
    bursts = sorted(t for track in flight.echoes for t in mirror_bursts(track) if t <= flight.tick)
    return tuple(
        Scan(start, next((t for t in bursts if start <= t < start + COPY_LENGTH), None))
        for start in range(4 * HZ, flight.tick + 1, 8 * HZ)
    )


class Order(NamedTuple):
    start: int  # Whole ship seconds
    end: int
    circuit: int
    cost: int
    name: str
    critical: bool = False
    align: bool = False


class Assignment(NamedTuple):
    title: str
    order: Order
    command: str
    reply: str
    result: str


class Station(NamedTuple):
    title: str
    objective: str
    advice: str
    question: str
    paths: tuple[Assignment, Assignment]
    orders: tuple[Order, ...]


WATCHES = (
    Station(
        "Split Gate",
        "Keep 86 people clear of the carrier’s main gun.",
        "The lit circuit charges. Top up the others between orders.",
        "Kit’s signal is down to a whisper. Sol has one spare cell.",
        (
            Assignment(
                "Search for Kit",
                Order(30, 36, COMMS, 36, "Sweep the flight channel", True),
                "mara_chair_listen",
                "sol_search",
                "Sol found Kit’s engine in the static. You knew the rattle.",
            ),
            Assignment(
                "Seal the cabins",
                Order(30, 36, EMERGENCY, 36, "Close the inner doors", True),
                "mara_chair_inside",
                "sol_doors",
                "Sol sat with the children until the deck stopped shaking.",
            ),
        ),
        (
            Order(1, 8, NAV, 20, "Plot the evacuation lane"),
            Order(9, 15, COMMS, 24, "Relay Kit’s heading"),
            Order(17, 24, EMERGENCY, 28, "Brace the cabin deck"),
            Order(37, 43, NAV, 24, "Clear the carrier’s wake"),
            Order(44, 50, EMERGENCY, 28, "Vent the hot conduit"),
            Order(52, 60, COMMS, 30, "Call Kit home", True),
        ),
    ),
    Station(
        "Blackout",
        "Guide Kit through the jammer with the bow lamp.",
        "Divert cabin power. Tap twice on the marks, then hold the third.",
        "The radio’s back. People are asking to call home.",
        (
            Assignment(
                "Open the lines",
                Order(30, 36, COMMS, 40, "Connect the passenger line", True),
                "mara_chair_phone",
                "sol_calls",
                "A boy stayed on the line until he heard a bark.",
            ),
            Assignment(
                "Keep a reserve",
                Order(30, 36, EMERGENCY, 40, "Feed the backup lights", True),
                "mara_chair_aisle",
                "sol_reserve",
                "You filled both sides of a chart with messages for home.",
            ),
        ),
        (
            Order(1, 5, NAV, 22, "Fix the last visible star"),
            Order(5, 10, EMERGENCY, 34, "Divert power to the bow", True),
            Order(17, 22, COMMS, 30, "Report the safe channel"),
            Order(23, 28, NAV, 25, "Correct for drift"),
            Order(36, 41, EMERGENCY, 30, "Restart cabin lights"),
            Order(42, 47, NAV, 28, "Hold Kit’s bearing"),
            Order(48, 53, COMMS, 22, "Check every deck"),
            Order(54, 60, NAV, 30, "Leave the dark zone", True),
        ),
    ),
    Station(
        "Kestrel",
        "Guide twelve passengers back to the other 74.",
        "Time the approach and clamps as the marker enters the bracket.",
        "Sol’s niece is aboard Kestrel. The bay crew needs a hand.",
        (
            Assignment(
                "Send Sol to the winch",
                Order(30, 35, EMERGENCY, 38, "Rig a second winch", True),
                "mara_chair_rope",
                "sol_winch",
                "Sol caught the line. Her niece was first through the seal.",
            ),
            Assignment(
                "Keep Sol on comms",
                Order(30, 35, COMMS, 26, "Link the waiting families", True),
                "mara_chair_name",
                "sol_family",
                "Sol forgot the second verse. Her niece sang it for her.",
            ),
        ),
        (
            Order(0, 5, COMMS, 22, "Hail the launch"),
            Order(5, 10, NAV, 24, "Match Kestrel’s speed"),
            Order(11, 16, EMERGENCY, 30, "Isolate the torn clamp"),
            Order(17, 22, COMMS, 24, "Pass Kit the approach"),
            Order(23, 28, NAV, 28, "Track the launch"),
            Order(36, 41, NAV, 30, "Align the approach", True, True),
            Order(42, 46, COMMS, 24, "Check Kestrel’s manifest"),
            Order(47, 51, EMERGENCY, 25, "Prime the air seal"),
            Order(51, 55, NAV, 24, "Cancel the drift"),
            Order(56, 60, EMERGENCY, 32, "Catch the launch", True, True),
        ),
    ),
    Station(
        "Fracture",
        "Plot one Hunter strike to steer Marigold clear.",
        "Tap during a charging ring. You have three chances.",
        "Kit’s gone quiet. What should he hear on the way home?",
        (
            Assignment(
                "Leave my mic open",
                Order(30, 36, COMMS, 38, "Open a private channel", True),
                "mara_before_mic",
                "sol_before_open",
                "Sol kept the line open between you and Kit.",
            ),
            Assignment(
                "Let him hear the galley",
                Order(30, 36, EMERGENCY, 34, "Power the galley intercom", True),
                "mara_before_galley",
                "sol_before_toast",
                "Sol patched the breakfast rush through to Kit.",
            ),
        ),
        (
            Order(1, 8, NAV, 22, "Chart the debris field"),
            Order(9, 15, COMMS, 26, "Isolate Kit’s live signal"),
            Order(17, 24, EMERGENCY, 30, "Secure the cabin deck"),
            Order(37, 43, NAV, 24, "Skirt the debris field"),
            Order(44, 50, EMERGENCY, 28, "Release the cabin locks"),
            Order(52, 60, COMMS, 30, "Send Kit the rendezvous", True),
        ),
    ),
    Station(
        "Last Light",
        "Shield the cabin from the Beacon’s return fire.",
        "Tap once on each red warning. Quiet scans need no action.",
        "You’ll need both hands free. Where should Sol take the helm?",
        (
            Assignment(
                "From engineering",
                Order(30, 36, COMMS, 38, "Transfer helm control", True),
                "mara_weight_remote",
                "sol_weight_helm",
                "Sol steered from engineering and stayed on the line.",
            ),
            Assignment(
                "Beside me",
                Order(30, 36, EMERGENCY, 34, "Power the second station", True),
                "mara_weight_beside",
                "sol_weight_coat",
                "Sol took the seat beside you and brought Marigold through.",
            ),
        ),
        (
            Order(0, 8, NAV, 22, "Turn the cabin away from the Beacon"),
            Order(8, 15, COMMS, 24, "Warn the passenger deck"),
            Order(16, 24, EMERGENCY, 30, "Check the cabin seals"),
            Order(37, 43, NAV, 24, "Set the homeward course"),
            Order(44, 50, EMERGENCY, 28, "Restore the aisle lights"),
            Order(52, 60, COMMS, 30, "Give Kit a private channel", True),
        ),
    ),
)


class Response(NamedTuple):
    """One optional bridge action during a campaign recording."""

    start: int
    end: int
    prompt: str
    reply: str


def response(flight: Game) -> Response | None:
    if isinstance(flight, Convoy):
        if flight.missed:
            hit, lane = flight.missed[0]
            return Response(
                hit - LIFETIME[flight.difficulty], hit, f"Warn deck · {SIDES[lane]}", "Deck warned"
            )
        last = max(at for at, lanes in WAVES if len(lanes) == 3)
        safe = last + LIFETIME[flight.difficulty]
        return Response(safe, safe + 3 * HZ, "Flash thanks", "Thanks sent")
    if flight.mission == 0:
        assert flight.opened is not None
        return Response(
            flight.opened, min(flight.opened + 3 * HZ, flight.tick), "Mark the gap", "Gap marked"
        )
    return None


class Watch:
    """One attempt. Charge is stored in 120ths of a percent to avoid drift."""

    def __init__(
        self, index: int, flight: Game | None = None, *, nine: bool = False, ending: str = ""
    ):
        self.index = index
        self.spec = WATCHES[index]
        self.recorded = flight is not None
        self.nine = nine
        self.ending = ending
        if index == FRACTURE and not flight:
            flight = standard_fracture()
        self.scans: tuple[Scan, ...] = ()
        if index == LAST_LIGHT:
            flight = flight or standard_light()
            self.scans = beacon_scans(flight)
        self.guarded_until = 0
        self.blocked = 0
        self.flight = flight
        self.response = response(flight) if flight else None
        self.answered_at: int | None = None
        self.course = ""
        self.contact = CONTACT
        self.crossing: int | None = None
        self.hold_end = sum(BLACKOUT_PULSES[-1])
        if index == 1 and flight:
            self.crossing = crossing_tick(flight)
            assert self.crossing is not None and flight.opened is not None
            self.hold_end = flight.cross_end
            self.contact = flight.opened
            if self.contact > DECISION:
                phone, reserve = self.spec.paths
                phone = phone._replace(
                    title="Queue the calls",
                    order=phone.order._replace(name="Prepare the passenger line"),
                )
                self.spec = self.spec._replace(
                    question="Still jammed. Set up the phones for when the signal returns?",
                    paths=(phone, reserve),
                )
        self.tick = 0
        self.choice = -1
        self.selected = NAV
        self.power = [80 * HZ] * 3
        self.orders = self.spec.orders
        if self.contact > 17 * HZ:
            self.orders = tuple(
                o._replace(name="Check the intercom") if o.start == 17 else o for o in self.orders
            )
        self.completed = self.missed = 0
        self.pulses = 0
        self.holding = False
        self.lit_until = 0
        self.status = "running"
        self.failure = ""
        self.hint = ""
        self.feedback = ""
        self.until = 0

    def level(self, circuit: int) -> int:
        return self.power[circuit] // HZ

    @property
    def signal(self) -> bool:
        return self.index == 1 and LAMP_START <= self.tick < CONTACT

    @property
    def jammed(self) -> bool:
        return self.index == 1 and 4 * HZ <= self.tick < self.contact

    @property
    def last_press(self) -> int:
        """The bow must already be lit when the recorded pilot crosses."""
        latest = CROSS_START + TOLERANCE
        return latest if self.crossing is None else min(latest, self.crossing - 1)

    @property
    def answered(self) -> bool:
        return self.answered_at is not None

    @property
    def scan(self) -> Scan | None:
        return next((s for s in self.scans if s.warning <= self.tick < s.end), None)

    @property
    def guarded(self) -> bool:
        return self.tick < self.guarded_until

    @property
    def next_lock(self) -> int | None:
        """The pending or charging ring. The instant of impact is already too late."""
        if self.index != FRACTURE or self.answered:
            return None
        return next((t for t in LOCKS if self.tick < t + HUNTER_WINDUP), None)

    @property
    def can_respond(self) -> bool:
        cue = self.response
        return bool(cue and not self.answered and cue.start <= self.tick < cue.end)

    @property
    def lamp(self) -> bool:
        return self.tick < self.lit_until or self.holding

    @property
    def assignment(self) -> Assignment | None:
        return self.spec.paths[self.choice] if self.choice >= 0 else None

    @property
    def next_order(self) -> Order | None:
        i = self.completed + self.missed
        return self.orders[i] if i < len(self.orders) else None

    @property
    def active(self) -> Order | None:
        order = self.next_order
        return order if order and order.start * HZ <= self.tick < order.end * HZ else None

    @property
    def marker(self) -> float:
        """The launch crosses the center of the scope once per two seconds."""
        return abs(self.tick % (4 * HZ) / HZ - 2) - 1

    @property
    def width(self) -> float:
        return 0.55 if self.choice == 0 else 0.34

    @property
    def docked(self) -> bool:
        return (
            self.index == 2 and self.next_order is None and (not self.flight or self.tick == LIMIT)
        )

    @property
    def stars(self) -> int:
        if self.status != "won":
            return 0
        if self.missed:
            return 1
        return 3 if min(self.power) >= 35 * HZ else 2

    def note(self, text: str) -> None:
        self.feedback = text
        self.until = self.tick + HZ

    def fail(self, reason: str, hint: str) -> None:
        self.status = "lost"
        self.failure = reason
        self.hint = hint

    def decide(self, choice: int) -> None:
        if self.status != "decision":
            return
        self.choice = choice
        job = self.spec.paths[choice].order
        self.orders = tuple(sorted((*self.orders, job)))
        self.status = "running"

    def issue(self) -> bool:
        """Execute one order. A denied command never consumes charge."""
        order = self.active
        if self.status != "running" or not order:
            return False
        if self.selected != order.circuit:
            self.note("Switch to " + SYSTEMS[order.circuit])
        elif self.level(self.selected) <= order.cost:
            self.note("Keep charging")
        elif order.align and abs(self.marker) > self.width:
            self.note("Wait for center")
        else:
            self.power[self.selected] -= order.cost * HZ
            self.completed += 1
            self.note("Order confirmed")
            return True
        return False

    def flash(self) -> bool:
        """Operate the shutters, plotter or bow lamp on this watch."""
        if self.status != "running":
            return False
        if self.index == LAST_LIGHT:
            scan = self.scan
            if not scan or not scan.first_shot or self.guarded or self.tick >= scan.first_shot:
                return False
            self.guarded_until = scan.end
            self.blocked += 1
            self.note("Shutters closed")
            return True
        if (lock := self.next_lock) is not None and self.tick >= lock:
            # The ring stays where the Hunter first saw the echo, even if
            # it crosses the field or disappears before Mara presses the key.
            assert self.flight
            target = hunter_target(self.flight.echoes, lock)
            if not target:
                return False
            self.course = "starboard" if target.x < 640 else "port"
            self.orders = tuple(
                o._replace(name=f"Pass {self.course} of the debris") if o.start == 37 else o
                for o in self.orders
            )
            self.answered_at = self.tick
            self.note("Strike plotted")
            return True
        if self.response and self.can_respond:
            self.answered_at = self.tick
            self.lit_until = self.tick + HZ // 2
            self.note(self.response.reply)
            return True
        if not self.signal or self.pulses >= 3 or self.holding:
            return False
        at, duration = BLACKOUT_PULSES[self.pulses]
        if self.lamp or abs(self.tick - at) > TOLERANCE or self.tick > self.last_press:
            return False
        if self.pulses == 2:
            self.holding = True
        else:
            self.lit_until = self.tick + duration
            self.pulses += 1
        return True

    def _light(self, held: bool) -> None:
        if self.pulses == 3:
            return
        at = BLACKOUT_PULSES[self.pulses][0]
        if self.holding:
            if not held:
                self.fail(
                    "Long flash cut short", "Keep the button down until all three marks fill."
                )
            elif self.tick >= self.hold_end:
                self.holding = False
                self.pulses += 1
        elif self.pulses == 2 and self.crossing is not None and self.tick >= self.crossing:
            self.fail(
                "Kit crossed in the dark", "Start holding in the third band, before Kit crosses."
            )
        elif self.tick > at + TOLERANCE:
            self.fail(
                "Kit missed the light", "Tap on the first two marks. Hold the third until it fills."
            )

    def step(self, held: bool = False) -> None:
        if self.status != "running":
            return
        self.tick += 1
        if self.scans and not self.guarded and any(s.first_shot == self.tick for s in self.scans):
            self.fail(
                "Cabin exposed to return fire",
                "Close the shutters during each red warning, before the first shot.",
            )
            return
        if self.index == FRACTURE and self.tick == LOCKS[-1] + HUNTER_WINDUP and not self.answered:
            self.fail("No strike plotted", "Tap while one of the first three rings is charging.")
            return
        if self.signal:
            self._light(held)
            if self.status == "lost":
                return

        # Sol wires the spare cell as soon as Mara decides where to use it.
        path = self.assignment
        for circuit in range(3):
            if circuit == self.selected:
                self.power[circuit] = min(100 * HZ, self.power[circuit] + 16)
            elif path and circuit == path.order.circuit and self.tick < 48 * HZ:
                continue
            else:
                self.power[circuit] -= 3 + int(self.index == 2)
            if self.power[circuit] <= 0:
                self.fail(
                    SYSTEMS[circuit] + " offline",
                    "Rotate power between orders. Keep every circuit above zero.",
                )
                return

        order = self.next_order
        if order and self.tick == order.end * HZ:
            if order.critical:
                hint = (
                    "Issue the order while the launch is centered."
                    if order.align
                    else "Charge the requested circuit and confirm before time runs out."
                )
                self.fail(order.name + " missed", hint)
                return
            self.missed += 1
            self.note("Order missed")
            if self.missed == 3:
                self.fail(
                    "Safety margin exhausted",
                    "Three routine orders slipped by. Watch the countdown.",
                )
                return
        if self.tick == DECISION:
            self.status = "decision"
        elif self.tick == LIMIT:
            self.status = "won"
