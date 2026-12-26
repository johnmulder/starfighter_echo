"""Radio exchanges between Marigold and Echo, on their own presentation clock."""

from .dialogue import SCRIPT
from .scene import relay_route
from .sim import OPEN, SYNC, Game, Track
from .sound import Audio

CHAPTERS = {"intro": "Last ferry", "echo": "Afterimage", "home": "Porch light"}
LINES = {
    "intro": (
        SCRIPT["mara_light"],
        SCRIPT["kit_porch"],
        SCRIPT["mara_ferry"],
        SCRIPT["mara_squadron"],
        SCRIPT["kit_promise"],
    ),
    "echo": (
        SCRIPT["kit_memory"],
        SCRIPT["mara_double"],
        SCRIPT["kit_recording"],
        SCRIPT["mara_plan"],
        SCRIPT["kit_together"],
        SCRIPT["mara_brother"],
    ),
    "home": (
        SCRIPT["mara_clear"],
        SCRIPT["mara_copy"],
        SCRIPT["mara_plead"],
        SCRIPT["mara_relief"],
        SCRIPT["mara_home"],
    ),
}
BEAT = {"intro": 5.0, "echo": 4.0, "home": 5.0}
# The same family signal is sent by the ferry, then answered by the pilot.
SIGNAL = ((1.2, 0.24), (1.82, 0.24), (2.48, 1.16))
ANSWER = 3 * BEAT["home"]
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
                return SCRIPT[f"mara_{self.side}"]
            if not track.volleys:
                return SCRIPT["mara_unarmed"]
            if track.duration < OPEN + SYNC:
                return SCRIPT["mara_longer"]
            return SCRIPT["mara_missed"]
        return LINES[self.clip][self.beat]

    @property
    def spoken(self) -> tuple[str, str] | None:
        # Leave room for the blast and the full answering signal.
        if self.clip == "home" and (
            self.elapsed < 0.5 or ANSWER <= self.elapsed < ANSWER + sum(SIGNAL[-1])
        ):
            return None
        return self.line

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
        self._play(audio)

    def _play(self, audio: Audio) -> None:
        audio.stop()
        audio.score(self.clip, self.elapsed)
        audio.say(self.spoken)

    def update(self, dt: float, audio: Audio) -> bool:
        if self.paused:
            return False
        previous = self.elapsed
        self.elapsed += dt
        if self.elapsed >= self.duration:
            return True
        audio.say(self.spoken)
        for at, name, x, gain in CUES[self.clip]:
            if previous < at <= self.elapsed:
                audio.cue(name, x, gain)
        if self.clip in ("intro", "home"):
            offset = ANSWER if self.clip == "home" else 0
            for at, length in SIGNAL:
                if previous < offset + at <= self.elapsed:
                    audio.cue("ui" if length < 1 else "relay", 720, 0.65)
        return False

    def step(self, direction: int, audio: Audio) -> bool:
        self.elapsed = max(0, self.beat + direction) * BEAT[self.clip]
        if self.elapsed >= self.duration:
            return True
        self._play(audio)
        return False
