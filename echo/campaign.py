"""Mission briefings, route progress and Kit's private log."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .sim import HZ, Game, Track, paired_relays, sustained_relay

DIFFICULTIES = ("Story", "Arcade", "Ace")
ASSISTS = ("Two shields per flight", "One hit ends the flight", "Faster fire and extra waves")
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
        "Save the 86 people aboard the last ferry out of Lumen.",
        (
            (
                "Record one wing",
                "Fly left. Hold Fire and Focus under the relay at 16 s.",
                "Keep firing until 18 s. Hold Rewind and save the echo.",
            ),
            (
                "Change sides",
                "On the next flight, take the right wing at 16 s.",
                "Fire together for half a second. The armor will open.",
            ),
            (
                "Finish the carrier",
                "Move to the middle. Hold Fire and Focus to destroy",
                "the beam turret and core. Dodge with the white diamond.",
            ),
        ),
        "The porch light",
        (
            "Dad worked the night shift on the landing field.",
            "By nine I could pick out his light from a mile up.",
            "Two short, one long. Supper was getting cold.",
            "Mara still does it when she wants me home.",
        ),
        "Marigold through",
    ),
    Mission(
        "Blackout",
        "blackout",
        "Jammer",
        "Break the jamming station before the ferry loses navigation.",
        (
            (
                "Record the left switch",
                "Only a recording can power the left switch.",
                "Hold fire there from 16 to 18 s. Rewind and save.",
            ),
            (
                "Fly right in silence",
                "The radio cuts out at 4 s. Watch the relay lights.",
                "Only your live fighter can power the right switch.",
            ),
            (
                "Restore contact",
                "Hold both switches together for half a second.",
                "Move to the center and destroy the jammer core.",
            ),
        ),
        "No answer",
        (
            "We used to race home with our radios off.",
            "First one to break the silence owed the other a soda.",
            "Mara always let me win. I thought I was good at it.",
            "Four seconds in the dark and I miss her voice.",
        ),
        "Radio restored",
    ),
    Mission(
        "The Graveyard",
        "graveyard",
        "Vault",
        "Open the salvage vault and recover your missing flight recorder.",
        (
            (
                "Save two recordings",
                "Record the left wing, then the right on another flight.",
                "On each, fire from 16 to 18 s. Rewind and save.",
            ),
            (
                "Stay in the middle",
                "Both wings need echoes. The center needs you.",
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
            "My first landing put seven scratches under the nose.",
            "Mara covered them with a stripe of orange paint.",
            "I found that stripe in the wreckage. Then another.",
            "Someone has been collecting the flights I left behind.",
        ),
        "Recorder recovered",
    ),
    Mission(
        "Fracture",
        "fracture",
        "Hunter",
        "Draw the hunter away from the ferry. Break its tracking core.",
        (
            (
                "Leave a trail",
                "On both flights, fire center for 2 s before moving.",
                "Go left first. Fire from 16 to 18 s and save it.",
            ),
            (
                "Avoid your old route",
                "The hunter marks a recorded position every 5 s.",
                "Leave the ring before the strike. Your echo is safe.",
            ),
            (
                "Break the lock",
                "Go right on the next flight. Draw fire to the side.",
                "Cut back around 19 s. Hold Focus and fire at the core.",
            ),
        ),
        "The question",
        (
            "She was going to ask how old I was when Dad",
            "taught us the signal. I answered before she spoke.",
            "Then I heard her move the mic away from her face.",
            "She does that when she doesn’t want me to hear her cry.",
        ),
        "Hunter offline",
        6,
    ),
    Mission(
        "Last Light",
        "lastlight",
        "Beacon",
        "Destroy the beacon copying your flights. Decide what to do with the drive.",
        (
            (
                "Record one wing",
                "Save a pass firing into one relay from 16 to 18 s.",
                "The beacon mirrors recorded fire across the field.",
            ),
            (
                "Watch the red copies",
                "Stay in the middle while the first two volleys pass.",
                "Around 14 s, move to the wing opposite your echo.",
            ),
            (
                "Silence the beacon",
                "Link both relays, then break the core in the middle.",
                "After the fight, the fate of the drive is yours.",
            ),
        ),
        "The other seat",
        (
            "Before my first solo, Mara climbed into the back seat.",
            "She never touched the controls. Just sat there.",
            "I flew the whole circuit without looking over my shoulder.",
            "I wish I’d told her what that meant.",
        ),
        "Beacon destroyed",
        5,
    ),
)


def budget(mission: int, difficulty: int) -> int | None:
    base = MISSIONS[mission].rewinds
    return base + (3, 0, -1)[difficulty] if base else None


def best_file(folder: Path, mission: int, difficulty: int) -> Path:
    if mission == 0 and difficulty == 1:
        return folder / "split-gate.gz"
    return folder / f"{MISSIONS[mission].clip}-{DIFFICULTIES[difficulty].lower()}.gz"


@dataclass
class Progress:
    cleared: int = 0
    deaths: int = 0
    endings: list[str] = field(default_factory=list)

    @property
    def current(self) -> int:
        return min(self.cleared, len(MISSIONS) - 1)

    @property
    def chapters(self) -> tuple[str, ...]:
        return (
            "intro",
            "echo",
            "home",
            *(m.clip for m in MISSIONS[1 : self.current + 1]),
            *(ending for ending in ENDINGS if ending in self.endings),
        )

    @classmethod
    def load(cls, path: Path) -> "Progress":
        try:
            data = cls(**json.loads(path.read_text()))
            if (
                type(data.cleared) is int
                and 0 <= data.cleared <= len(MISSIONS)
                and type(data.deaths) is int
                and data.deaths >= 0
                and isinstance(data.endings, list)
                and all(key in ENDINGS for key in data.endings)
                and len(set(data.endings)) == len(data.endings)
                and bool(data.endings) == (data.cleared == len(MISSIONS))
            ):
                return data
        except (OSError, TypeError, ValueError):
            pass
        return cls()

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(self)))
        tmp.replace(path)


def left_switch(tracks: tuple[Track, ...]) -> int | None:
    return min(
        (start for tr in tracks for start, _, wing in tr.relay_windows if wing == "left"),
        default=None,
    )


def plan_hint(g: Game) -> str:
    """Explain the next part of a mission when the usual two-wing advice would mislead."""
    if g.mission == 3 and g.hunter:
        return "Get clear of the hunter’s marked circle!"
    if g.mission == 4 and any(r.charge or r.active for r in g.reflections):
        return "Dodge the red copies’ firing lanes!"
    if g.opened:
        return ""
    if g.mission == 1:
        if left := left_switch(g.echoes):
            return f"Fire at the right switch at {left / HZ:.1f} s. Your echo takes left."
        if left_switch((g.track,)):
            return "Left switch recorded. Rewind and save this echo."
        return "Record LEFT from 16 to 18 s. Save it as an echo."
    if g.mission == 2:
        if paired_relays(g.echoes):
            return "Both wings recorded. Hold Focus and Fire in the center."
        if paired_relays((*g.echoes, g.track)):
            return "Wings aligned. Rewind and save. Fly center next."
        if first := min((r for tr in g.echoes if (r := sustained_relay(tr))), default=None):
            side = "RIGHT" if first[1] == "left" else "LEFT"
            return f"Record {side} at {first[0] / HZ:.1f} s to match your echo."
        if sustained_relay(g.track):
            return "First wing recorded. Rewind and save this echo."
        return "Record LEFT from 16 to 18 s. Save each wing."
    if g.mission == 3 and g.tick < 2 * HZ:
        return "Fire down the middle for 2 s before moving."
    if g.mission == 4 and g.tick < 14 * HZ and any(sustained_relay(tr) for tr in g.echoes):
        return "Stay central until 14 s. Let the red shots pass."
    return ""
