"""Radio exchanges between Marigold and Echo, on their own presentation clock."""

from bisect import bisect_right

from .dialogue import SCRIPT
from .sim import OPEN, SYNC, Game, Track, sustained_relay
from .sound import Audio

CHAPTERS = {"intro": "Last ferry", "echo": "Afterimage", "home": "Porch light"}
# Cue boundaries in seconds, including the cut to black. Each scene stays on its score.
TIMES = {
    "intro": (0.0, 4.5, 9.15, 15.3, 20.95, 25.0),
    "echo": (0.0, 4.66, 8.74, 13.15, 17.12, 21.04, 24.0),
    "home": (0.0, 5.18, 9.9, 15.0, 20.68, 25.0),
}
LINES = {
    "intro": ("mara_light", "kit_porch", "mara_ferry", "mara_squadron", "kit_promise"),
    "echo": (
        "kit_memory",
        "mara_double",
        "kit_recording",
        "mara_plan",
        "kit_together",
        "mara_brother",
    ),
    "home": ("mara_clear", "mara_copy", "mara_plead", "mara_relief", "mara_home"),
}
# Mara counts out the flashes on her bow. Kit sends the same pattern back by hand.
SIGNALS = {
    "intro": ((2.08, 0.24), (2.51, 0.24), (3.02, 1.16)),
    "home": ((16.2, 0.24), (16.82, 0.24), (17.48, 1.16)),
}
ANSWER = sum(SIGNALS["home"][-1])
# The last half second of Kit's explanation demonstrates the actual sync mechanic.
UNLOCK = TIMES["echo"][4] + 3.2
CUES = {
    "intro": ((4.72, "start", 300, 0.56), (13.2, "warning", 720, 0.58), (23.2, "start", 820, 0.8)),
    "echo": (
        (1.25, "start", 650, 0.6),
        (2.42, "rewind", 630, 0.9),
        (5.95, "fade", 510, 0.65),
        (UNLOCK, "unlock", 640, 0.72),
    ),
    "home": ((0.12, "destroy", 640, 0.7),),
}
PROLOGUE = 3.2


class Story:
    def __init__(self) -> None:
        self.clip = "intro"
        self.lines: tuple[str, ...] = LINES[self.clip]
        self.times: tuple[float, ...] = TIMES[self.clip]
        self.lead = 0.0
        self.elapsed = 0.0
        self.paused = False
        self.tracks: tuple[Track, ...] = ()
        self.side: str | None = None

    @property
    def scene_time(self) -> float:
        """The optional first-death reaction precedes the score and all animation cues."""
        return self.elapsed - self.lead

    @property
    def line(self) -> tuple[str, str]:
        return SCRIPT[self.lines[self.beat]]

    @property
    def spoken(self) -> tuple[str, str] | None:
        # Leave room for the blast and the full answering signal.
        if self.clip == "home" and (self.elapsed < 0.5 or self.times[3] <= self.elapsed < ANSWER):
            return None
        return self.line

    @property
    def beat(self) -> int:
        return min(bisect_right(self.times, self.elapsed) - 1, len(self.lines) - 1)

    @property
    def duration(self) -> float:
        return self.times[-1]

    def start(
        self, clip: str, audio: Audio, flight: Game | None = None, *, prologue: bool = False
    ) -> None:
        self.clip = clip
        self.lines = LINES[clip]
        self.times = TIMES[clip]
        self.lead = 0.0
        self.tracks = (flight.track, *flight.echoes) if flight else ()
        self.side = None
        if clip == "echo" and flight:
            track = flight.track
            if route := sustained_relay(track):
                self.side = route[1]
                plan = "mara_" + self.side
            elif not track.volleys:
                plan = "mara_unarmed"
            elif track.duration < OPEN + SYNC or flight.stats[0].left or flight.stats[0].right:
                plan = "mara_longer"
            else:
                plan = "mara_missed"
            self.lines = (*self.lines[:3], plan, *self.lines[4:])
            if prologue:
                self.lead = PROLOGUE
                self.lines = ("kit_alive", *self.lines)
                self.times = (0.0, *(t + PROLOGUE for t in self.times))
        self.elapsed = 0
        self.paused = False
        self._play(audio)

    def _play(self, audio: Audio) -> None:
        audio.stop()
        if self.scene_time >= 0:
            audio.score(self.clip, self.scene_time)
        audio.say(self.spoken)

    def update(self, dt: float, audio: Audio) -> bool:
        if self.paused:
            return False
        previous = self.scene_time
        self.elapsed += dt
        if self.elapsed >= self.duration:
            return True
        now = self.scene_time
        if previous < 0 <= now:
            audio.score(self.clip, now)
        audio.say(self.spoken)
        for at, name, x, gain in CUES[self.clip]:
            if previous < at <= now:
                audio.cue(name, x, gain)
        for at, length in SIGNALS.get(self.clip, ()):
            if previous < at <= now:
                audio.cue("ui" if length < 1 else "relay", 720, 0.65)
        return False

    def step(self, direction: int, audio: Audio) -> bool:
        self.elapsed = self.times[max(0, self.beat + direction)]
        if self.elapsed >= self.duration:
            return True
        self._play(audio)
        return False
