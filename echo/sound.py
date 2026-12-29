"""Mix the 120 BPM flight score, chapter music, voices and effects."""

from bisect import bisect_right
from math import sqrt
from pathlib import Path
from time import perf_counter

from pygame import mixer

from .dialogue import VOICES
from .sim import BLACKOUT_PULSES, HZ, Game

_BANK = Path(__file__).parent / "assets" / "audio"
_SPEECH = _BANK.parent / "voices"
_PARTS = ("pulse", "echo1", "echo2", "echo3")
_GAIN = {
    "cabin": 0.39,
    "engine": 0.15,
    "ui": 0.22,
    "start": 0.40,
    "fire": 0.13,
    "bullet": 0.21,
    "hit": 0.18,
    "kill": 0.45,
    "destroy": 0.65,
    "relays": 0.50,
    "relay": 0.27,
    "unlock": 0.87,
    "lock": 0.23,
    "warning": 0.27,
    "sweep": 0.48,
    "fade": 0.23,
    "death": 0.77,
    "rewind": 0.52,
    "won": 0.79,
}
_ENGINE = len(_PARTS)
_VOICE = _ENGINE + 1
_CUES = {
    "raid": "lock",
    "hull": "destroy",
    "hunter": "lock",
    "mirror": "bullet",
    "shield": "relay",
    "strike": "destroy",
    "node": "unlock",
    "cross": "relay",
    "carrier": "start",
    "layer": "start",
    "interceptors": "start",
    "cover": "relay",
    "generator": "unlock",
    "mine": "warning",
    "defuse": "relay",
    "blast": "destroy",
    "lead": "lock",
    "crossfire": "bullet",
}


def speech_level(sound: mixer.Sound, elapsed: float) -> int:
    """Map a 50 ms window around the voice playhead to zero through five bars."""
    spec = mixer.get_init()
    if not spec or spec[1] != -16 or not 0 <= elapsed < sound.get_length():
        return 0
    rate, _, channels = spec
    center = int(elapsed * rate)
    radius = rate // 40
    # Voices are mono, duplicated across the mixer channels. Sample the first
    # channel at quarter rate without copying the rest of the recording.
    pcm = memoryview(sound).cast("B").cast("h")
    start = max(0, center - radius) * channels
    window = pcm[start : (center + radius) * channels : 4 * channels]
    rms = sqrt(sum(x * x for x in window) / len(window))
    return bisect_right((160, 625, 2000, 4100, 7500), rms)


class Audio:
    def __init__(self) -> None:
        self.enabled = mixer.get_init() is not None
        self.bank: dict[str, mixer.Sound] = {}
        self.voices: dict[tuple[str, str], mixer.Sound] = {}
        self._line: tuple[str, str] | None = None
        self._voice_start = 0.0
        self._paused_at: float | None = None
        self._resume_score: float | None = None
        self._duck = 0.0
        self.next_cue: dict[str, int] = {}
        if self.enabled:
            mixer.set_num_channels(24)
            mixer.set_reserved(_VOICE + 1)
            for name in (*_PARTS, *_GAIN):
                suffix = ".mp3" if name in _PARTS else ".flac"
                self.bank[name] = mixer.Sound(_BANK / (name + suffix))
            for line, stem in VOICES.items():
                path = _SPEECH / (stem + ".flac")
                if path.is_file():
                    self.voices[line] = mixer.Sound(path)
        self.mix(0.6, 0.7, 0.9)

    def mix(self, music: float, effects: float, voice: float) -> None:
        self.music = music
        self.score_volume = music * 0.86
        self.effects = effects
        self.voice = voice
        if not voice:
            self._duck = 0
        if self.enabled:
            mixer.Channel(_VOICE).set_volume(voice)
            self._levels()

    def _levels(self) -> None:
        music = self.music * (1 - 0.50 * self._duck)
        effects = self.effects * (1 - 0.38 * self._duck)
        mixer.music.set_volume(music * 0.86)
        for name, sound in self.bank.items():
            sound.set_volume(music * 0.74 if name in _PARTS else effects * _GAIN[name] * 0.95)

    def say(self, line: tuple[str, str] | None) -> None:
        """Play each new caption's voice line once."""
        if not self.enabled or line == self._line:
            return
        self._line = line
        channel = mixer.Channel(_VOICE)
        if line and self.voice and line in self.voices:
            channel.play(self.voices[line])
            self._voice_start = perf_counter()
            channel.set_volume(self.voice)
        else:
            channel.stop()

    @property
    def voice_level(self) -> int:
        if not self.enabled or not self.voice or self._paused_at is not None:
            return 0
        sample = mixer.Channel(_VOICE).get_sound()
        return speech_level(sample, perf_counter() - self._voice_start) if sample else 0

    def update(self, dt: float) -> None:
        """Duck music and effects for speech with a 60 ms attack and 350 ms release."""
        if not self.enabled:
            return
        if self.voice and mixer.Channel(_VOICE).get_busy():
            duck = min(1.0, self._duck + dt / 0.06)
        else:
            duck = max(0.0, self._duck - dt / 0.35)
        if duck != self._duck:
            self._duck = duck
            self._levels()

    def score(self, clip: str, seconds: float) -> None:
        """Stream a chapter score separately from the phase-locked gameplay tracks."""
        if self.enabled:
            mixer.music.load(_BANK.parent / "story" / (clip + ".mp3"))
            mixer.music.set_volume(self.score_volume)
            mixer.music.play(start=seconds)

    def start(self, game: Game) -> None:
        self._launch(len(game.echoes))

    def start_bridge(self) -> None:
        self._launch(0)

    def start_cabin(self) -> None:
        self.stop()
        if self.enabled:
            channel = mixer.Channel(_ENGINE)
            channel.set_volume(1)
            channel.play(self.bank["cabin"], loops=-1)

    def _launch(self, echoes: int) -> None:
        if not self.enabled:
            return
        self.stop()
        self.next_cue.clear()
        # One continuous stem per pilot. Starting them together lets SDL keep
        # the instruments aligned even when the display drops frames.
        for slot in range(1 + echoes):
            part = mixer.Channel(slot)
            part.set_volume(1)
            part.play(self.bank[_PARTS[slot]])
        self._engine()
        self._play("start")

    def _engine(self, muted: bool = False) -> None:
        engine = mixer.Channel(_ENGINE)
        engine.set_volume(0 if muted else 1)
        engine.play(self.bank["engine"], loops=-1)

    def practice(self, game: Game) -> None:
        """Play engine and combat cues without restarting the score."""
        if self.enabled:
            self.stop()
            self.next_cue.clear()
            self._engine(game.opened is not None and game.tick - game.opened < HZ // 2)

    def pause(self, paused: bool, *, scene_time: float | None = None) -> None:
        if self.enabled:
            if paused and self._paused_at is None:
                self._paused_at = perf_counter()
                mixer.pause()
                # The stream pause call can hang on macOS even with no stream.
                # Only cutscenes stream audio. Seek from their frozen scene clock.
                if scene_time is not None and scene_time >= 0 and mixer.music.get_busy():
                    self._resume_score = scene_time
                    mixer.music.stop()
            elif not paused and self._paused_at is not None:
                self._voice_start += perf_counter() - self._paused_at
                self._paused_at = None
                mixer.unpause()
                if self._resume_score is not None:
                    mixer.music.play(start=self._resume_score)
                    self._resume_score = None

    def stop(self) -> None:
        if self.enabled:
            mixer.stop()
            mixer.music.stop()
            self._resume_score = None
            self._line = None
            self._paused_at = None
            self._duck = 0
            self._levels()

    def ui(self) -> None:
        if self.enabled:
            self._play("ui")

    def cue(self, name: str, x: float, gain: float) -> None:
        if self.enabled:
            self._play(name, x, gain)

    def _play(self, name: str, x: float = 640, gain: float = 1) -> None:
        channel = self.bank[name].play()
        if channel is not None:
            p = max(-0.8, min(0.8, (x - 640) / 720))
            channel.set_volume(gain * min(1, 1 - p), gain * min(1, 1 + p))

    def step(self, game: Game) -> None:
        if not self.enabled:
            return

        if game.outcome != "flying":
            mixer.fadeout(100)
            self._play(
                {"won": "won", "sector": "won", "rewind": "rewind"}.get(game.outcome, "death")
            )
            return

        if game.opened is not None and game.tick == game.opened + HZ // 2:
            mixer.Channel(_ENGINE).set_volume(1)

        if game.jammed and not game.legacy:
            for at, length in BLACKOUT_PULSES:
                if game.tick == at:
                    self._play("relay" if length >= HZ else "ui", 800)
        for event in game.events:
            kind = event.kind
            if kind == "miss":
                self._play("warning", event.x, 0.65)
                continue
            if kind == "breach":
                # Each lock tears off on its own side of the cockpit mix.
                self._play("destroy", 190, 0.5)
                self._play("hit", 1090, 0.75)
                continue
            if cue := _CUES.get(kind):
                if game.tick >= self.next_cue.get(kind, 0):
                    self._play(cue, event.x, 0.85)
                    self.next_cue[kind] = game.tick + HZ // 5
                continue
            if kind == "fade":
                mixer.Channel(event.owner).fadeout(30)
            elif kind == "destroy":
                self.bank["warning"].fadeout(40)
                self.bank["sweep"].fadeout(40)
            elif kind == "unlock" and game.opened is not None:
                mixer.Channel(_ENGINE).set_volume(0)
            elif kind in ("left", "right", "turret", "hit", "core"):
                # Each tracer is resolved separately. Sound one impact per
                # volley, and let each relay ring on its own side in stereo.
                if game.tick < self.next_cue.get(kind, 0):
                    continue
                relay = kind in ("left", "right")
                self.next_cue[kind] = game.tick + (HZ // 4 if relay else HZ // 10)
                self._play("relay" if relay else "hit", event.x)
                continue
            self._play(kind, event.x, 0.22 if kind == "fire" and event.owner else 1)
