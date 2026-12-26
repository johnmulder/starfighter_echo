"""Radio exchanges between Marigold and Echo, on their own presentation clock."""

from .scene import relay_route
from .sim import OPEN, SYNC, Game, Track
from .sound import Audio

CHAPTERS = {"intro": "Last ferry", "echo": "Afterimage", "home": "Porch light"}
LINES = {
    "intro": (
        ("MARA", "Kit? Watch my bow light. Two short, one long."),
        ("KIT", "Dad used to flash the porch light like that\nwhen it was time to come home."),
        (
            "MARA",
            "We’re the last ferry out of Lumen. Eighty-six aboard.\nThat carrier’s main gun is locked on us.",
        ),
        (
            "MARA",
            "By the time you’re in range, we’ll have a minute.\nKit, where’s your squadron?",
        ),
        ("KIT", "Give me that minute. I’ll have a squadron."),
    ),
    "echo": (
        ("KIT", "Mara, the Echo drive rewinds time.\nOnly I remember the other flights."),
        ("MARA", "Kit, I’m reading two fighters.\nBoth transmitting your call sign."),
        ("KIT", "One’s a recording. Every turn, every shot.\nIt ends exactly where I did."),
        ("MARA", "Then leave an echo firing at one relay."),
        ("KIT", "I’ll take the other. Half a second together\nand the armor opens."),
        ("MARA", "There’s your squadron, little brother."),
    ),
    "home": (
        ("MARA", "Kit? The carrier’s gone. We’re clear."),
        ("MARA", "Kit, do you copy?"),
        ("MARA", "Come on, little brother. Give me a light."),
        ("MARA", "There you are."),
        ("MARA", "Come on home, kid."),
    ),
}
BEAT = {"intro": 5.0, "echo": 4.0, "home": 5.0}
# The same family signal is sent by the ferry, then answered by the pilot.
SIGNAL = ((1.2, 0.24), (1.82, 0.24), (2.48, 1.16))
CUES = {
    "intro": ((5.2, "start", 300, 0.56), (13.2, "warning", 720, 0.58), (23.2, "start", 820, 0.8)),
    "echo": (
        (1.25, "start", 650, 0.6),
        (2.7, "rewind", 630, 0.9),
        (5.35, "fade", 510, 0.65),
        (21.0, "unlock", 640, 0.72),
    ),
    "home": ((0.12, "destroy", 640, 0.7),),
}


class Story:
    def __init__(self) -> None:
        self.clip = "intro"
        self.elapsed = 0.0
        self.paused = False
        self.tracks: tuple[Track, ...] = ()
        self.side: str | None = None

    @property
    def line(self) -> tuple[str, str]:
        if self.clip == "echo" and self.beat == 3 and self.tracks:
            track = self.tracks[0]
            if self.side:
                return "MARA", f"Then leave an echo firing at the {self.side} relay."
            if not track.volleys:
                return (
                    "MARA",
                    "This one never fired. Next pass, record yourself\nholding one relay.",
                )
            if track.duration < OPEN + SYNC:
                return (
                    "MARA",
                    "We need a longer recording. Keep firing\nat one wing past sixteen seconds.",
                )
            return "MARA", "That pass missed the relays. Next time,\nleave an echo firing at one."
        return LINES[self.clip][self.beat]

    @property
    def beat(self) -> int:
        return min(int(self.elapsed / BEAT[self.clip]), len(LINES[self.clip]) - 1)

    @property
    def duration(self) -> float:
        return len(LINES[self.clip]) * BEAT[self.clip]

    def start(self, clip: str, audio: Audio, flight: Game | None = None) -> None:
        self.clip = clip
        self.tracks = (flight.track, *flight.echoes) if flight else ()
        route = relay_route(flight.track) if clip == "echo" and flight else None
        self.side = route[1] if route else None
        self.elapsed = 0
        self.paused = False
        audio.stop()
        audio.score(clip, 0)

    def update(self, dt: float, audio: Audio) -> bool:
        if self.paused:
            return False
        previous = self.elapsed
        self.elapsed += dt
        for at, name, x, gain in CUES[self.clip]:
            if previous < at <= self.elapsed:
                audio.cue(name, x, gain)
        if self.clip in ("intro", "home"):
            offset = 15 if self.clip == "home" else 0
            for at, length in SIGNAL:
                if previous < offset + at <= self.elapsed:
                    audio.cue("ui" if length < 1 else "relay", 720, 0.65)
        return self.elapsed >= self.duration

    def step(self, direction: int, audio: Audio) -> bool:
        self.elapsed = max(0, self.beat + direction) * BEAT[self.clip]
        if self.elapsed >= self.duration:
            return True
        audio.stop()
        audio.score(self.clip, self.elapsed)
        return False
