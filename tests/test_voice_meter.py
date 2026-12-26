from array import array

import pytest
from pygame import mixer

from echo.dialogue import SCRIPT
from echo.sound import Audio, speech_level


def test_meter_follows_speech_and_pauses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    now = 10.0
    monkeypatch.setattr("echo.sound.perf_counter", lambda: now)
    mixer.init(44100, -16, 2, 512)
    try:
        audio = Audio()
        # Known 100 ms spans of silence, quiet speech, silence, and a loud syllable.
        pcm = array("h")
        for level in (0, 500, 0, 9000):
            pcm.extend(array("h", [level]) * 4410 * 2)
        sample = mixer.Sound(buffer=pcm)
        line = SCRIPT["kit_alive"]
        audio.voices[line] = sample
        assert speech_level(sample, 0.5) == 0
        audio.say(line)
        assert audio.voice_level == 0
        now += 0.15
        assert audio.voice_level == 1
        audio.pause(True)
        now += 5
        assert audio.voice_level == 0
        audio.pause(False)
        assert audio.voice_level == 1
        now += 0.1
        assert audio.voice_level == 0
        now += 0.1
        assert audio.voice_level == 5
        audio.mix(0.6, 0.7, 0)
        assert audio.voice_level == 0
        audio.mix(0.6, 0.7, 0.9)
        audio.stop()
        assert audio.voice_level == 0
    finally:
        mixer.quit()


def test_meter_without_audio() -> None:
    mixer.quit()
    audio = Audio()
    audio.say(SCRIPT["kit_alive"])
    assert audio.voice_level == 0
