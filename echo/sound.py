"""Split Gate's 120 BPM score and cockpit mix."""

from pathlib import Path

from pygame import mixer

from .sim import HZ, Game

_BANK = Path(__file__).parent / "assets" / "audio"
_PARTS = ("pulse", "echo1", "echo2", "echo3")
_GAIN = {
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


class Audio:
    def __init__(self) -> None:
        self.enabled = mixer.get_init() is not None
        self.bank: dict[str, mixer.Sound] = {}
        self.next_cue: dict[str, int] = {}
        if self.enabled:
            mixer.set_num_channels(24)
            mixer.set_reserved(_ENGINE + 1)
            for name in (*_PARTS, *_GAIN):
                suffix = ".mp3" if name in _PARTS else ".flac"
                self.bank[name] = mixer.Sound(_BANK / (name + suffix))
            self.mix(0.6, 0.7)

    def mix(self, music: float, effects: float) -> None:
        self.score_volume = music * 0.86
        for name, sound in self.bank.items():
            sound.set_volume(music * 0.74 if name in _PARTS else effects * _GAIN[name] * 0.95)

    def score(self, clip: str, seconds: float) -> None:
        """Stream a chapter score separately from the phase-locked gameplay tracks."""
        if self.enabled:
            mixer.music.load(_BANK.parent / "story" / (clip + ".mp3"))
            mixer.music.set_volume(self.score_volume)
            mixer.music.play(start=seconds)

    def start(self, game: Game) -> None:
        if not self.enabled:
            return
        self.stop()
        self.next_cue.clear()
        # One continuous stem per pilot. Starting them together lets SDL keep
        # the instruments aligned even when the display drops frames.
        for slot in range(1 + len(game.echoes)):
            part = mixer.Channel(slot)
            part.set_volume(1)
            part.play(self.bank[_PARTS[slot]])
        engine = mixer.Channel(_ENGINE)
        engine.set_volume(1)
        engine.play(self.bank["engine"], loops=-1)
        self._play("start")

    def pause(self, paused: bool) -> None:
        if self.enabled:
            if paused:
                mixer.pause()
                mixer.music.pause()
            else:
                mixer.unpause()
                mixer.music.unpause()

    def stop(self) -> None:
        if self.enabled:
            mixer.stop()
            mixer.music.stop()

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
            self._play({"won": "won", "rewind": "rewind"}.get(game.outcome, "death"))
            return

        if game.opened is not None and game.tick == game.opened + HZ // 2:
            mixer.Channel(_ENGINE).set_volume(1)

        for event in game.events:
            kind = event.kind
            if kind == "fade":
                mixer.Channel(event.owner).fadeout(30)
            elif kind == "destroy":
                self.bank["warning"].fadeout(40)
                self.bank["sweep"].fadeout(40)
            elif kind == "unlock":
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
