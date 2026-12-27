"""Time cutscene dialogue, music and animation independently of combat."""

from bisect import bisect_right

from .dialogue import SCRIPT
from .sim import OPEN, SYNC, Game, Track, sustained_relay
from .sound import Audio

CHAPTERS = {
    "intro": "Last ferry",
    "echo": "Afterimage",
    "home": "Porch light",
    "blackout": "Blackout",
    "graveyard": "The Graveyard",
    "recorder": "Stolen coordinates",
    "fracture": "Fracture",
    "nine": "Nine",
    "lastlight": "Last Light",
    "ask": "What Mara wants",
    "burn": "What comes next",
    "keep": "The other seat",
    "convoy": "The crossing",
    "docking": "Twelve aboard",
}
# The bridge sequences start on the first unscored line of each scene.
BRIDGE_START = {"home": 5, "blackout": 4, "recorder": 3, "nine": 3, "ask": 0, "burn": 4, "keep": 4}
# Cue boundaries in seconds, including the cut to black.
TIMES = {
    "convoy": (0.0, 4.7, 9.15, 13.55, 18.0),
    "docking": (0.0, 5.2, 8.2, 10.35, 16.0),
    "intro": (0.0, 4.5, 9.15, 15.3, 20.95, 25.0),
    "echo": (0.0, 4.66, 8.74, 13.15, 17.12, 21.04, 24.0),
    "home": (0.0, 5.18, 9.9, 15.0, 20.68, 25.0, 28.55, 33.0),
    "blackout": (0.0, 3.98, 7.9, 11.83, 16.0, 20.4, 24.0),
    "graveyard": (0.0, 3.78, 7.94, 11.92, 16.0),
    "recorder": (0.0, 4.0, 8.0, 12.0, 16.35, 21.0),
    "fracture": (0.0, 4.03, 7.84, 11.86, 16.0),
    "nine": (0.0, 4.0, 8.0, 12.0, 17.05, 21.0),
    "lastlight": (0.0, 4.08, 7.92, 11.93, 16.0),
    "ask": (0.0, 1.9, 7.0, 12.2, 14.7, 19.2, 24.6),
    "burn": (0.0, 4.04, 7.78, 11.94, 16.0, 21.2, 26.6, 29.0),
    "keep": (0.0, 4.06, 7.74, 12.05, 16.0, 21.2, 26.6, 29.0),
}
LINES = {
    "convoy": ("mara_cv_ask", "kit_cv_alone", "mara_cv_launch", "kit_cv_side"),
    "docking": ("mara_cv_count", "kit_cv_which", "mara_cv_answer", "kit_cv_tell"),
    "intro": ("mara_light", "kit_porch", "mara_ferry", "mara_squadron", "kit_promise"),
    "echo": (
        "kit_memory",
        "mara_double",
        "kit_recording",
        "mara_plan",
        "kit_together",
        "mara_brother",
    ),
    "home": (
        "mara_clear",
        "mara_copy",
        "mara_plead",
        "mara_relief",
        "mara_home",
        "mara_watch_dawn",
        "mara_watch_early",
    ),
    "blackout": (
        "mara_cold",
        "kit_jammer",
        "mara_count",
        "kit_switch",
        "mara_watch_cabin",
        "mara_watch_manual",
    ),
    "graveyard": ("kit_wrecks", "mara_tail", "kit_box", "mara_both"),
    "recorder": (
        "kit_playback",
        "mara_download",
        "kit_hunter",
        "mara_watch_paint",
        "mara_watch_serial",
    ),
    "fracture": ("mara_drain", "kit_charge", "mara_move", "kit_bait"),
    "nine": ("kit_nine", "mara_ask", "kit_track", "mara_watch_mic", "mara_watch_helm"),
    "lastlight": ("mara_beacon", "kit_reflect", "mara_cost", "kit_end"),
    "ask": (
        "kit_watch_ask",
        "mara_watch_turn",
        "mara_watch_reverse",
        "kit_watch_reply",
        "mara_watch_want",
        "mara_watch_sister",
    ),
    "burn": (
        "kit_burn",
        "mara_forget",
        "kit_stay",
        "mara_porch",
        "mara_watch_listen",
        "mara_watch_seat",
        "kit_watch_view",
    ),
    "keep": (
        "kit_share",
        "mara_yes",
        "mara_feel",
        "kit_us",
        "mara_watch_stop",
        "mara_watch_seat",
        "kit_watch_view",
    ),
}
# Mara counts out the flashes on her bow. Kit sends the same pattern back by hand.
SIGNALS = {
    "docking": ((13.32, 0.22), (13.82, 0.22), (14.32, 1.08)),
    "intro": ((2.08, 0.24), (2.51, 0.24), (3.02, 1.16)),
    "home": ((16.2, 0.24), (16.82, 0.24), (17.48, 1.16)),
    "blackout": ((10.5, 0.25), (11.25, 0.25), (12.0, 1.5)),
    "burn": ((12.15, 0.24), (12.77, 0.24), (13.43, 1.16)),
}
ANSWER = sum(SIGNALS["home"][-1])
# The last half second of Kit's explanation demonstrates the actual sync mechanic.
UNLOCK = TIMES["echo"][4] + 3.2
CUES = {
    "ask": (),
    "convoy": (
        (8.9, "rewind", 640, 0.45),
        (9.42, "destroy", 998, 0.42),
        (14.1, "start", 250, 0.55),
    ),
    "docking": ((2.2, "relay", 910, 0.5), (8.4, "fade", 400, 0.50)),
    "intro": ((4.72, "start", 300, 0.56), (13.2, "warning", 720, 0.58), (23.2, "start", 820, 0.8)),
    "echo": (
        (1.25, "start", 650, 0.6),
        (2.42, "rewind", 630, 0.9),
        (5.95, "fade", 510, 0.65),
        (UNLOCK, "unlock", 640, 0.72),
    ),
    "home": ((0.12, "destroy", 640, 0.7),),
    "blackout": ((5.7, "fade", 460, 0.75), (14.6, "relay", 820, 0.7)),
    "graveyard": ((5.3, "ui", 720, 0.55), (14.6, "unlock", 640, 0.46)),
    "recorder": ((3.48, "fade", 570, 0.6), (6.5, "lock", 804, 0.58)),
    "fracture": ((10.0, "lock", 425, 0.8), (11.5, "sweep", 410, 0.45)),
    "nine": ((3.62, "ui", 750, 0.35),),
    "lastlight": ((9.0, "fire", 223, 0.8), (9.5, "bullet", 1057, 0.8)),
    "burn": ((1.5, "start", 540, 0.5), (6.6, "destroy", 720, 0.42)),
    "keep": ((2.6, "rewind", 400, 0.55), (6.2, "relay", 860, 0.65), (12.0, "fade", 640, 0.7)),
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
        self.deaths = self.rewinds = 0
        self.side: str | None = None

    @property
    def scene_time(self) -> float:
        """Return scene time, negative during Kit's optional first-death reaction."""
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
        self,
        clip: str,
        audio: Audio,
        flight: Game | None = None,
        *,
        prologue: bool = False,
        losses: int | None = None,
        rewinds: int = 0,
        remembered: bool = False,
        shared: bool = False,
    ) -> None:
        self.clip = clip
        self.lines = LINES[clip]
        self.times = TIMES[clip]
        self.lead = 0.0
        self.tracks = (flight.track, *flight.echoes) if flight else ()
        self.deaths = losses or 0
        self.rewinds = rewinds
        self.side = None
        if clip == "convoy" and shared:
            self.lines = ("mara_cv_recall", "kit_cv_both", *self.lines[2:])
        if clip == "docking":
            if shared:
                self.lines = (*self.lines[:3], "kit_cv_hold")
            if flight and not flight.echoes:
                # A solo pilot never flew in formation with a recording.
                self.lines = ("mara_cv_safe", "kit_cv_alone", "mara_home", self.lines[-1])
                self.times = (0.0, 2.8, 7.6, 10.35, 16.0)
        if clip == "recorder":
            cause = self.tracks[1].cause if len(self.tracks) > 1 else ""
            if cause in ("hit", "beam", "strike"):
                self.lines = ("kit_wrecked", *self.lines[1:])
            elif cause != "rewind":
                # Older recordings have no cause. A timeout is also involuntary.
                self.lines = ("kit_voice", *self.lines[1:])
        if clip == "keep" and losses is not None:
            if losses >= 4:
                memory = "mara_loss"
            elif remembered:
                memory = "mara_remember"
            elif losses:
                memory = "mara_feel"
            else:
                memory = "mara_clean"
            self.lines = (*self.lines[:2], memory, *self.lines[3:])
        if clip == "lastlight" and losses is not None:
            if losses >= 4:
                self.lines = (*self.lines[:3], "kit_many")
            elif not losses:
                self.lines = (*self.lines[:3], "kit_homeward")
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
        if self.scene_time >= 0 and self.beat < BRIDGE_START.get(self.clip, len(self.lines)):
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
