from pathlib import Path

from echo.controls import Settings


def test_existing_settings_gain_a_separate_voice_control(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text('{"music":3,"effects":5,"reduced":true}')
    settings = Settings.load(path)
    assert settings.voice == 9
    settings.voice = 0
    settings.save(path)
    assert Settings.load(path) == Settings(music=3, effects=5, reduced=True, voice=0)


def test_invalid_voice_level_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    for value in ("-1", "11", "true"):
        path.write_text('{"voice":' + value + "}")
        assert Settings.load(path) == Settings()
