"""Exercise the same event and display paths as the desktop app, without a window."""

from pathlib import Path
from unittest.mock import patch

import pygame as pg
import pytest

from echo.app import App
from echo.chair import LINE_TIME
from echo.controls import Settings
from echo.dialogue import BRIDGE_LINES, DAWN_LINES, SCRIPT
from echo.graphics import ASSETS, SIZE, px
from echo.radio import call_ticks
from echo.replay import Replay
from echo.sim import HZ, OPEN, REWIND, Game, Input
from echo.sound import _VOICE
from echo.story import ANSWER, LINES, PROLOGUE, TIMES, UNLOCK
from tests.test_sim import winning_game


@pytest.fixture
def app(tmp_path: Path, desktop: None) -> App:
    return App(tmp_path)


def key(app: App, code: int, down: bool = True) -> None:
    app.event(pg.event.Event(pg.KEYDOWN if down else pg.KEYUP, key=code))


def tap(app: App, code: int) -> None:
    key(app, code)
    key(app, code, False)


def test_keyboard_only_sortie_and_playback(app: App) -> None:
    assert app.draw().get_size() == SIZE
    tap(app, pg.K_z)
    assert app.page == "story" and app.story.clip == "intro"
    app.draw()
    tap(app, pg.K_ESCAPE)
    assert app.page == "brief"
    app.draw()
    key(app, pg.K_z)
    key(app, pg.K_LEFT)
    app.advance(125 / HZ)
    key(app, pg.K_LEFT, False)
    key(app, pg.K_x)
    app.advance(16)
    app.draw()
    assert app.game.lit == [True, False]
    key(app, pg.K_r)
    app.advance(0.6)
    assert app.page == "lost"
    for code in (pg.K_x, pg.K_z, pg.K_r):
        key(app, code, False)
    app.draw()
    # Skip the rewind and the first echo scene, then launch into the right lane.
    key(app, pg.K_z)
    assert app.page == "story" and app.story.clip == "echo"
    app.draw()
    tap(app, pg.K_ESCAPE)
    key(app, pg.K_RIGHT)
    app.advance(125 / HZ)
    key(app, pg.K_RIGHT, False)
    key(app, pg.K_x)
    app.advance(1895 / HZ)
    app.draw()
    assert app.game.opened and app.flight_no == 2
    key(app, pg.K_x, False)
    key(app, pg.K_LEFT)
    app.advance(125 / HZ)
    key(app, pg.K_LEFT, False)
    key(app, pg.K_x)
    app.advance(12)
    key(app, pg.K_x, False)
    key(app, pg.K_z, False)
    assert app.game.outcome == "won"
    assert app.best and app.best == Replay.load(app.best_path)
    assert app.transitioning
    app.advance(0.75)
    assert app.page == "story" and app.story.clip == "home"
    assert app.story.tracks == (app.game.track, *app.game.echoes)
    app.draw()
    app.advance(app.story.duration)
    assert app.page == "won" and not app.transitioning
    app.draw()
    assert app.options()[0] == "Next mission"
    tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    app.advance(3)
    pb = app.playback
    assert pb and pb.game.tick == 3 * HZ
    tap(app, pg.K_DOWN)
    tap(app, pg.K_DOWN)
    assert app.solo == 1
    tap(app, pg.K_LEFT)
    assert pb.game.tick < 3 * HZ and not app.playing
    app.draw()
    tap(app, pg.K_ESCAPE)
    app.advance(1)
    assert app.page == "won"
    tap(app, pg.K_ESCAPE)
    assert app.page == "title"
    app.advance(16)
    assert app.playback and app.playback.game.tick > 0
    app.draw()
    assert app.options()[0] == "Continue · Blackout"
    tap(app, pg.K_DOWN)
    tap(app, pg.K_DOWN)
    assert app.options()[app.selection] == "Replay Split Gate"
    tap(app, pg.K_z)
    tap(app, pg.K_ESCAPE)
    tap(app, pg.K_z)
    assert app.game.echoes == () and app.flight_no == 1


def test_pause_freezes_time_including_submenus(app: App) -> None:
    app.launch()
    key(app, pg.K_z)
    app.advance(1)
    app.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    assert app.page == "pause" and not app.controls.held
    app.draw()
    tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    app.advance(20)
    app.draw()
    assert app.game.tick == HZ
    tap(app, pg.K_ESCAPE)
    tap(app, pg.K_ESCAPE)
    app.advance(1 / 30)
    assert app.game.tick == HZ + 4


def test_holding_rewind_through_relaunch_does_not_end_new_recording(app: App) -> None:
    app.settings.story = False
    app.launch()
    key(app, pg.K_r)
    app.advance(0.6)
    assert app.page == "lost"
    tap(app, pg.K_z)
    app.advance(1)
    assert app.page == "play" and app.game.rewind == 0
    key(app, pg.K_r, False)
    key(app, pg.K_r)
    app.advance(0.6)
    assert app.page == "lost"


def test_full_slots_and_discard(app: App) -> None:
    app.launch()
    for slot in range(3):
        key(app, pg.K_r)
        app.advance(0.6)
        key(app, pg.K_r, False)
        tap(app, pg.K_z)
        if slot == 0:
            assert app.page == "story" and app.story.clip == "echo"
            app.advance(app.story.duration)
        assert app.page == "play"
    original = app.game.echoes
    assert len(original) == 3
    for choice in (0, 2):
        key(app, pg.K_r)
        app.advance(0.6)
        key(app, pg.K_r, False)
        app.advance(1)
        app.draw()
        new = app.game.track
        for _ in range(choice):
            tap(app, pg.K_DOWN)
        tap(app, pg.K_z)
        assert app.game.echoes[0] is original[0]
        assert app.game.echoes[1] is (new if choice else original[1])
        assert app.game.echoes[2] is original[2]


def test_remap_swaps_conflicts_and_saves_mix(app: App) -> None:
    for _ in range(app.options().index("Settings")):
        tap(app, pg.K_DOWN)
    tap(app, pg.K_RETURN)
    tap(app, pg.K_LEFT)
    assert app.settings.music == 5
    for _ in range(app.options().index("Remap controls")):
        tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    assert app.page == "bindings"
    app.draw()
    tap(app, pg.K_z)
    tap(app, pg.K_x)
    assert app.settings.label("up") == "X"
    assert app.settings.label("focus") == "UP"
    assert Settings.load(app.settings_path) == app.settings
    app.settings_path.write_text('{"keys":[1],"effects":-1}')
    assert Settings.load(app.settings_path) == Settings()


def test_controller_to_title_and_disconnect(app: App) -> None:
    def button(index: int) -> None:
        for kind in (pg.JOYBUTTONDOWN, pg.JOYBUTTONUP):
            app.event(pg.event.Event(kind, instance_id=1, button=index))

    button(0)
    assert app.page == "story" and app.story.beat == 0
    button(0)
    assert app.story.beat == 1
    button(7)
    assert app.page == "brief"
    button(0)
    app.event(pg.event.Event(pg.JOYHATMOTION, value=(-1, 1)))
    app.advance(1 / 30)
    assert app.game.pilot.x < 640 and app.game.pilot.y < 570
    app.event(pg.event.Event(pg.JOYDEVICEREMOVED, instance_id=1))
    assert app.page == "pause" and not app.controls.held
    button(7)
    assert app.page == "play"


def test_preserve_faster_replay(app: App) -> None:
    app.settings.story = False
    app.game = winning_game()
    app.finish()
    best = app.best
    app.game = winning_game(False)
    app.finish()
    assert app.best is best and not app.record
    assert Replay.load(app.best_path) == best
    app.advance(1)
    assert app.page == "won"


def test_story_controls_and_focus_loss(app: App) -> None:
    app.settings.bind(4, pg.K_SPACE)
    app.settings.bind(7, pg.K_p)
    tap(app, pg.K_SPACE)
    app.advance(0.5)
    app.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    app.advance(30)
    assert app.story.paused and app.story.elapsed == 0.5 and app.game.tick == 0
    app.event(pg.event.Event(pg.WINDOWFOCUSGAINED))
    tap(app, pg.K_SPACE)
    assert app.story.beat == 1
    tap(app, pg.K_LEFT)
    assert app.story.beat == 0
    tap(app, pg.K_RIGHT)
    assert app.story.beat == 1
    tap(app, pg.K_p)
    assert app.page == "brief"
    tap(app, pg.K_p)
    tap(app, pg.K_SPACE)
    assert app.page == "brief"
    tap(app, pg.K_SPACE)
    assert app.page == "play" and app.game.tick == 0


def test_story_audio_resumes_at_the_frozen_scene_time(app: App) -> None:
    app.start_story("intro", "chapters")
    app.advance(0.75)
    assert pg.mixer.music.get_busy()
    with patch.object(pg.mixer.music, "play", wraps=pg.mixer.music.play) as play:
        for _ in range(2):
            app.event(pg.event.Event(pg.WINDOWFOCUSLOST))
        assert not pg.mixer.music.get_busy()
        app.advance(30)
        for _ in range(2):
            app.event(pg.event.Event(pg.WINDOWFOCUSGAINED))
        play.assert_called_once_with(start=0.75)
        assert pg.mixer.music.get_busy() and app.story.scene_time == 0.75
        app.event(pg.event.Event(pg.WINDOWFOCUSLOST))
        app.goto("title")
        app.audio.pause(True)
        app.audio.pause(False)
        assert play.call_count == 1 and not pg.mixer.music.get_busy()


def test_story_setting_does_not_hide_chapters(app: App) -> None:
    app.activate("How to play")
    assert app.page == "brief"
    tap(app, pg.K_ESCAPE)
    app.activate("Settings")
    for _ in range(app.options().index("Story scenes")):
        tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    assert not app.settings.story and not Settings.load(app.settings_path).story
    tap(app, pg.K_ESCAPE)
    tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    assert app.page == "chapters"
    assert app.options() == ("Last ferry", "Back")
    app.progress.first_echo = True
    assert app.options() == ("Last ferry", "Afterimage", "Back")
    app.progress.cleared = 1
    assert app.options() == ("Last ferry", "Afterimage", "Porch light", "Blackout", "Back")
    app.draw()
    for i, clip in enumerate(("intro", "echo", "home", "blackout")):
        tap(app, pg.K_z)
        assert app.page == "story" and app.story.clip == clip
        app.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=px(640, 360)))
        assert app.story.beat == 1
        app.draw()
        app.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=px(991, 685)))
        assert app.story.beat == 0
        app.event(pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=px(1080, 95)))
        assert app.page == "chapters" and app.selection == i
        tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    assert app.page == "title"
    app.activate("Launch sortie")
    assert app.page == "brief"


@pytest.mark.parametrize("clip", LINES)
def test_story_animation_and_reduced_motion(app: App, clip: str) -> None:
    def shot() -> bytes:
        # Compare just the moving scene, without dialogue or the progress indicator.
        frame = app.draw().subsurface(pg.Rect(px(0, 64), px(1280, 458)))
        return pg.image.tobytes(pg.transform.smoothscale(frame, (160, 57)), "RGB")

    app.progress.cleared = 5
    app.progress.answered = True
    app.progress.endings = ["burn", "keep"]
    app.start_story(clip, "chapters")
    for beat in range(len(LINES[clip])):
        assert app.page == "story" and app.story.beat == beat
        app.settings.reduced = False
        before = shot()
        remaining = app.story.times[beat + 1] - app.story.elapsed
        app.advance(remaining / 2)
        assert shot() != before
        app.settings.reduced = True
        still = shot()
        app.advance(remaining / 4)
        assert shot() == still
        app.advance(app.story.times[beat + 1] - app.story.elapsed)
    assert app.page == "chapters" and app.game.tick == 0


def test_afterimage_waits_for_first_save_and_only_plays_once(app: App) -> None:
    app.launch()
    for action, show in (
        ("Discard & fly", False),
        ("Save echo & fly", True),
        ("Save echo & fly", False),
    ):
        key(app, pg.K_r)
        app.advance(0.6)
        key(app, pg.K_r, False)
        assert app.page == "lost"
        recording = app.game.track
        app.activate(action)
        if show:
            assert app.page == "story" and app.story.clip == "echo"
            app.advance(1)
            assert app.game.tick == recording.duration
            tap(app, pg.K_ESCAPE)
            assert app.game.echoes == (recording,)
            app.goto("title")
            app.activate("Launch sortie")
        assert app.page == "play" and app.game.tick == 0


def test_skipping_win_animation_does_not_skip_home(app: App) -> None:
    app.game = winning_game()
    app.finish()
    tap(app, pg.K_z)
    assert app.page == "story" and app.story.clip == "home"
    tap(app, pg.K_ESCAPE)
    app.advance(1)
    assert app.page == "won" and app.best


@pytest.mark.parametrize("direction,side", [(-1, "left"), (1, "right")])
def test_mara_plans_around_the_saved_wing(app: App, direction: int, side: str) -> None:
    app.launch()
    g = app.game
    while g.outcome == "flying":
        g.step(Input(dx=direction if g.tick < 125 else 0, fire=True, focus=g.tick >= 125))
    app.finish()
    app.activate("Save echo & fly")
    app.advance(TIMES["echo"][3])
    assert app.story.side == side
    assert app.story.line[0] == "MARA" and side in app.story.line[1]
    app.draw()
    tap(app, pg.K_ESCAPE)
    assert app.game.echoes == (g.track,) and app.game.tick == 0


@pytest.mark.parametrize("fire,phrase", [(False, "never fired"), (True, "more time")])
def test_first_save_too_short_for_relays(app: App, fire: bool, phrase: str) -> None:
    app.launch()
    if fire:
        key(app, pg.K_z)
    key(app, pg.K_r)
    app.advance(0.6)
    app.activate("Save echo & fly")
    app.advance(TIMES["echo"][3])
    assert app.story.side is None and phrase in app.story.line[1]
    app.draw()


@pytest.mark.parametrize("extra,plan", [(0, "mara_longer"), (11, "mara_left")])
def test_advice_accounts_for_shots_in_flight(app: App, extra: int, plan: str) -> None:
    app.launch()
    key(app, pg.K_z)
    key(app, pg.K_LEFT)
    app.advance(125 / HZ)
    key(app, pg.K_LEFT, False)
    key(app, pg.K_x)
    app.advance((OPEN + extra - REWIND - 125) / HZ)
    key(app, pg.K_r)
    app.advance(REWIND / HZ)
    assert app.page == "lost" and app.game.stats[0].left
    assert app.radio.loss == SCRIPT["kit_keep" if extra else "kit_short"]
    app.activate("Save echo & fly")
    app.advance(TIMES["echo"][3])
    assert app.story.line == SCRIPT[plan]
    assert pg.mixer.Channel(_VOICE).get_sound() is app.audio.voices[SCRIPT[plan]]
    tap(app, pg.K_ESCAPE)
    assert ("Fire at the right relay" in app.ui.hint(app.game)) == bool(extra)


def test_gallery_replays_the_best_clear_or_a_bundled_flight(app: App) -> None:
    app.start_story("home", "chapters")
    assert len(app.story.tracks) == 4
    app.advance(9.8)
    app.draw()
    assert app.best is None and app.game.tick == 0
    tap(app, pg.K_ESCAPE)
    game = winning_game()
    app.best = Replay.from_game(game)
    app.start_story("home", "chapters")
    assert app.story.tracks == (game.track, *game.echoes)
    assert app.story.tracks[1].duration < app.story.tracks[0].duration
    app.advance(9.8)
    app.draw()


def test_ending_stops_at_the_blast_even_with_a_longer_echo(app: App) -> None:
    # The voice meter follows real playback time even when the replay clock is still.
    app.settings.voice = 0
    app.mix()
    center = Game()
    while center.outcome == "flying":
        center.step(Input(fire=True))
    game = Game((center.track, *winning_game().echoes))
    while game.outcome == "flying":
        game.step(Input(dx=int(game.tick < 125), fire=True, focus=game.tick >= 125))
    assert game.outcome == "won" and game.tick < center.tick
    app.game = game
    app.finish()
    app.advance(1)
    app.advance(9.8)
    assert app.story.clip == "home"
    # No samples from the unused tail of a longer track should appear in the tactical replay.
    before = pg.image.tobytes(app.draw(), "RGB")
    del center.track.poses[game.tick + 1 :]
    after = pg.image.tobytes(app.draw(), "RGB")
    assert len(after) == len(before)
    if after != before:
        # A full pytest byte diff for a single pixel can fill the CI log.
        first = next(i for i, (a, b) in enumerate(zip(before, after)) if a != b)
        y, x = divmod(first // 3, SIZE[0])
        pytest.fail(f"Trimming the unused echo tail changed the frame at ({x}, {y})")


def test_every_caption_has_a_recording_that_fits(app: App) -> None:
    voices = app.audio.voices
    assert {p.stem for p in (ASSETS / "voices").glob("*.flac")} == SCRIPT.keys()
    assert len(voices) == len(SCRIPT) and voices.keys() == set(SCRIPT.values())
    limits = dict.fromkeys(BRIDGE_LINES.values(), LINE_TIME)
    limits.update(dict.fromkeys(DAWN_LINES.values(), 5.0))
    for clip, lines in LINES.items():
        times = TIMES[clip]
        assert len(times) == len(lines) + 1 and times[0] == 0
        for i, name in enumerate(lines):
            limits[SCRIPT[name]] = times[i + 1] - times[i]
    limits[SCRIPT["mara_clear"]] -= 0.5
    limits[SCRIPT["mara_relief"]] = TIMES["home"][4] - ANSWER
    for name in ("kit_homeward", "kit_many"):
        limits[SCRIPT[name]] = limits[SCRIPT["kit_end"]]
    limits[SCRIPT["kit_wrecked"]] = limits[SCRIPT["kit_playback"]]
    for name in ("mara_remember", "mara_loss", "mara_clean"):
        limits[SCRIPT[name]] = limits[SCRIPT["mara_feel"]]
    for alternate, original in (
        ("mara_cv_recall", "mara_cv_ask"),
        ("kit_cv_both", "kit_cv_alone"),
        ("kit_cv_hold", "kit_cv_tell"),
    ):
        limits[SCRIPT[alternate]] = limits[SCRIPT[original]]
    for branch in ("left", "right", "unarmed", "longer", "missed"):
        limits[SCRIPT["mara_" + branch]] = limits[SCRIPT["mara_plan"]]
    for line, sample in voices.items():
        assert 0.5 < sample.get_length() < limits.get(line, call_ticks(line) / HZ), line
    assert voices[SCRIPT["kit_alive"]].get_length() < PROLOGUE
    assert (
        TIMES["echo"][4] < UNLOCK < TIMES["echo"][4] + voices[SCRIPT["kit_together"]].get_length()
    )


def test_speech_follows_skips_and_leaves_the_beacon_unanswered(app: App) -> None:
    channel = pg.mixer.Channel(_VOICE)
    app.start_story("intro", "chapters")
    assert channel.get_sound() is app.audio.voices[SCRIPT["mara_light"]]
    tap(app, pg.K_RIGHT)
    assert channel.get_sound() is app.audio.voices[SCRIPT["kit_porch"]]
    channel.stop()  # The take ended before its caption. It must not restart.
    app.advance(0.1)
    assert not channel.get_busy()
    tap(app, pg.K_LEFT)
    assert channel.get_sound() is app.audio.voices[SCRIPT["mara_light"]]
    tap(app, pg.K_ESCAPE)
    assert not channel.get_busy()
    app.start_story("home", "chapters")
    assert not channel.get_busy()
    app.advance(0.5)
    assert channel.get_sound() is app.audio.voices[SCRIPT["mara_clear"]]
    app.advance(ANSWER - 0.5 - 0.01)
    assert not channel.get_busy()
    app.advance(0.02)
    assert channel.get_sound() is app.audio.voices[SCRIPT["mara_relief"]]
    app.advance(10)
    assert channel.get_sound() is app.audio.voices[SCRIPT["sol_watch_early"]]
    app.advance(app.story.duration - app.story.elapsed)
    assert not channel.get_busy()


def test_private_channel_with_automatic_scenes_and_voice_off(app: App) -> None:
    app.settings.story = False
    app.settings.voice = 0
    app.settings.bind(5, pg.K_w)
    app.mix()
    app.goto("choice", 1)
    assert "ask" not in app.progress.chapters
    tap(app, pg.K_w)
    assert app.page == "story" and app.story.clip == "ask"
    tap(app, pg.K_RIGHT)
    assert app.story.line == SCRIPT["mara_watch_turn"]
    assert not pg.mixer.Channel(_VOICE).get_busy() and not pg.mixer.music.get_busy()
    app.event(pg.event.Event(pg.WINDOWFOCUSLOST))
    app.advance(30)
    assert app.story.paused and app.story.beat == 1
    app.event(pg.event.Event(pg.WINDOWFOCUSGAINED))
    tap(app, pg.K_ESCAPE)
    assert app.page == "choice" and app.selection == 1
    assert not app.progress_path.exists() and not app.progress.endings


def test_seeking_across_the_bridge_cut_restores_the_score(app: App) -> None:
    app.start_story("blackout", "chapters")
    for _ in range(4):
        tap(app, pg.K_RIGHT)
    assert not pg.mixer.music.get_busy()
    assert app.story.line == SCRIPT["mara_watch_cabin"]
    tap(app, pg.K_LEFT)
    assert pg.mixer.music.get_busy()
    assert app.story.line == SCRIPT["kit_switch"]
    tap(app, pg.K_ESCAPE)
    assert not pg.mixer.music.get_busy()


def test_retry_and_flight_calls_share_one_reserved_channel(app: App) -> None:
    channel = pg.mixer.Channel(_VOICE)
    app.launch()
    key(app, pg.K_r)
    app.advance(0.6)
    assert app.transitioning and not channel.get_busy()
    app.advance(0.5)
    assert channel.get_sound() is app.audio.voices[SCRIPT["kit_unarmed"]]
    tap(app, pg.K_z)
    app.advance(TIMES["echo"][3])
    assert channel.get_sound() is app.audio.voices[SCRIPT["mara_unarmed"]]
    tap(app, pg.K_ESCAPE)
    assert not channel.get_busy()
    app.advance(0.6)
    for _ in range(32):
        app.audio.cue("fire", 640, 0.1)
    assert channel.get_sound() is app.audio.voices[SCRIPT["kit_rewound"]]
    tap(app, pg.K_ESCAPE)
    assert app.page == "pause"
    app.activate("Settings")
    app.selection = app.options().index("Story scenes")
    app.adjust(1)
    assert not channel.get_busy()


def test_voice_level_and_music_recovery(app: App) -> None:
    app.settings.voice = 0
    app.mix()
    app.start_story("intro", "chapters")
    app.advance(0.1)
    assert app.story.line == SCRIPT["mara_light"] and not pg.mixer.Channel(_VOICE).get_busy()
    normal = pg.mixer.music.get_volume()
    app.settings.voice = 9
    app.mix()
    tap(app, pg.K_RIGHT)
    app.advance(0.1)
    assert 0 < pg.mixer.music.get_volume() < normal
    pg.mixer.Channel(_VOICE).stop()
    app.advance(0.5)
    assert pg.mixer.music.get_volume() == normal


@pytest.mark.parametrize("quick", [True, False])
def test_first_shock_carries_into_afterimage_only_on_a_quick_save(app: App, quick: bool) -> None:
    channel = pg.mixer.Channel(_VOICE)
    app.launch()
    app.advance(5)
    assert app.transitioning and app.game.outcome == "hit"
    app.advance(0.25)
    if not quick:
        app.advance(0.25)
        assert channel.get_sound() is app.audio.voices[SCRIPT["kit_alive"]]
        app.advance(1.1)
    tap(app, pg.K_z)
    assert app.page == "story" and app.story.clip == "echo"
    if quick:
        assert app.story.line == SCRIPT["kit_alive"]
        assert channel.get_sound() is app.audio.voices[app.story.line]
        tap(app, pg.K_RIGHT)
    assert app.story.line == SCRIPT["kit_memory"]
    assert channel.get_sound() is app.audio.voices[app.story.line]


def test_afterimage_prologue_shifts_the_score_and_can_be_revisited(app: App) -> None:
    app.launch()
    app.advance(5)
    tap(app, pg.K_z)
    assert app.story.scene_time == -PROLOGUE and not pg.mixer.music.get_busy()
    app.draw()
    app.advance(PROLOGUE)
    assert app.story.scene_time == 0 and pg.mixer.music.get_busy()
    assert app.story.line == SCRIPT["kit_memory"]
    tap(app, pg.K_LEFT)
    assert app.story.line == SCRIPT["kit_alive"] and not pg.mixer.music.get_busy()
    app.advance(PROLOGUE + TIMES["echo"][3])
    assert app.story.line == SCRIPT["mara_unarmed"]
    tap(app, pg.K_ESCAPE)
    assert app.page == "play" and app.game.tick == 0


def test_discarding_immediately_keeps_the_first_shock_without_delaying_flight(app: App) -> None:
    app.launch()
    app.advance(5)
    tap(app, pg.K_DOWN)
    tap(app, pg.K_z)
    app.advance(0.25)
    assert app.page == "play" and app.game.tick == HZ // 4 and not app.game.echoes
    assert app.radio.message(app.game) == SCRIPT["kit_alive"]
    assert pg.mixer.Channel(_VOICE).get_sound() is app.audio.voices[SCRIPT["kit_alive"]]


def test_timeout_cry_starts_on_the_strike_and_does_not_restart_on_retry(app: App) -> None:
    channel = pg.mixer.Channel(_VOICE)
    app.launch()
    key(app, pg.K_z)
    app.advance(60)
    assert app.transitioning and app.game.outcome == "timeout"
    assert channel.get_sound() is app.audio.voices[SCRIPT["mara_timeout"]]
    channel.stop()
    app.advance(0.5)
    assert not channel.get_busy() and app.radio.loss == SCRIPT["mara_timeout"]
