"""Fly the dawn signal by hand and against a real port-lamp recording."""

from unittest.mock import patch

import pytest

from echo.graphics import Canvas, px
from echo.passage import CUES, LONG, SHORT, SYNC_WINDOW, WINDOW, Passage, draw_passage
from echo.sim import HZ


def wait(g: Passage, tick: int, *, fire: bool = False) -> None:
    assert tick >= g.tick
    for _ in range(tick - g.tick):
        g.step(False, False, fire)
    assert g.tick == tick


def test_approach_waits_for_live_signals() -> None:
    g = Passage(True)
    for attempt in range(2):
        g.start()
        assert g.approach == 0
        for i in range(2):
            wait(g, g.due)
            g.step(False, False, True)
            assert g.approach == (i / 2 if attempt else 0)
            wait(g, g.tick + HZ // 2)
            assert g.approach == ((i + 0.5) / 2 if attempt else 0)
            wait(g, g.tick + HZ // 2)
            assert g.approach == ((i + 1) / 2 if attempt else 0)
        wait(g, g.due)
        wait(g, g.due + LONG + 1, fire=True)
        assert g.approach == attempt


@pytest.mark.parametrize("fps", (30, 60, 120))
@pytest.mark.parametrize("shared", (False, True))
def test_keyboard_passes(fps: int, shared: bool) -> None:
    g = Passage(shared)
    g.step(True, False, True)
    assert g.status == "ready" and g.tick == 0
    for attempt in range(2 if shared else 1):
        g.start()
        assert g.replaying == bool(attempt)
        for frame in range(10 * fps):
            s = frame / fps
            left = not shared and 0.3 <= s < 0.45
            right = not shared and (3 <= s < 3.15 or 5.5 <= s < 5.65)
            fire = 2 <= s < 2.12 or 4.5 <= s < 4.62 or s >= 7
            for _ in range(HZ // fps):
                g.step(left, right, fire)
        assert g.status == ("next" if shared and not attempt else "won")
        assert g.pulses == 3 and g.tick == CUES[2] + LONG + 1
        assert not g.holding and not g.lamp and not g.echo_lamp
    g.start()
    assert g.status == "won"
    assert g.recording == ([t + 1 for t in CUES] if shared else [])


def test_held_confirm_and_early_presses_cannot_send_a_flash() -> None:
    g = Passage(True)
    g.start()
    wait(g, CUES[0], fire=True)
    g.start()
    assert g.tick == CUES[0] and not g.lamp
    wait(g, CUES[0] + WINDOW + 1, fire=True)
    assert g.status == "retry" and not g.recording
    g.start()
    wait(g, CUES[0] - WINDOW - 2)
    wait(g, CUES[0] - WINDOW, fire=True)
    assert not g.lamp
    wait(g, CUES[0] + WINDOW - 1)
    g.step(False, False, True)
    assert g.lamp and g.pulses == 1
    wait(g, CUES[1], fire=True)
    assert not g.lamp and g.pulses == 1


def test_early_feedback_expires_and_a_valid_tap_clears_it_immediately() -> None:
    g = Passage(True)
    g.start()
    wait(g, 1)
    g.step(False, False, True)
    wait(g, HZ)
    assert "EARLY" in g.feedback and not g.recording
    wait(g, HZ + 2)
    assert not g.feedback
    wait(g, CUES[0] - WINDOW - 2)
    g.step(False, False, True)
    assert "EARLY" in g.feedback
    g.step(False, False, False)
    g.step(False, False, True)
    assert not g.feedback and g.recording == [CUES[0] - WINDOW + 1]


@pytest.mark.usefixtures("desktop")
def test_hint_tracks_aim_mistakes_and_holds_beyond_the_gold_band() -> None:
    g = Passage(False)
    g.start()
    c = Canvas()
    wait(g, HZ)
    g.step(False, False, True)
    with patch.object(c, "mono", wraps=c.mono) as mono:
        draw_passage(c, g, "J", "A", "D", True)
    labels = {call.args[0] for call in mono.call_args_list}
    assert "LAST PRESS OFF TARGET" in labels and "PRESS IN GOLD" not in labels
    g.step(True, False, False)
    for i, tick in enumerate(CUES):
        wait(g, tick - 1)
        g.step(False, i > 0, True)
    wait(g, CUES[2] + WINDOW + 1, fire=True)
    assert g.holding
    with patch.object(c, "key", wraps=c.key) as key, patch.object(c, "mono", wraps=c.mono) as mono:
        draw_passage(c, g, "J", "A", "D", True)
    key.assert_called_once_with("J", 55, 644, "Hold until full")
    labels = {call.args[0] for call in mono.call_args_list}
    assert "KEEP HOLDING" in labels and "PRESS IN GOLD" not in labels


def test_manual_beam_keeps_the_last_good_flash_on_retry() -> None:
    g = Passage(False)
    g.start()
    wait(g, CUES[0] - 1)
    g.step(False, False, True)
    assert not g.lamp and g.aim == 1 and "OFF TARGET" in g.feedback
    g.step(True, False, False)
    g.step(True, False, True)
    assert g.pulses == 1 and g.aim == 0 and not g.feedback
    wait(g, CUES[1] + WINDOW + 1)
    assert g.status == "retry" and "off target" in g.failure
    g.start()
    assert g.tick == CUES[1] - CUES[0] and g.pulses == 1
    for _ in range(HZ):
        g.step(False, True, False)
    assert g.aim == g.target == 1
    wait(g, CUES[1] - 1)
    g.step(False, False, True)
    g.step(False, True, False)
    wait(g, CUES[2] - 1)
    wait(g, CUES[2] + LONG - 2, fire=True)
    assert g.holding and g.lamp
    g.step(False, False, False)
    assert g.status == "retry" and not g.holding and not g.lamp
    g.start()
    assert g.aim == g.target == g.pulses == 2
    wait(g, CUES[2] - 1)
    wait(g, CUES[2] + LONG - 1, fire=True)
    g.step(False, False, False)
    assert g.status == "won"


def test_broken_hold_is_not_a_recording() -> None:
    g = Passage(True)
    g.start()
    for tick in CUES:
        wait(g, tick - 1)
        g.step(False, False, True)
    g.step(False, False, False)
    assert g.status == "retry" and g.recording == list(CUES[:2])
    g.start()
    assert not g.replaying and not g.recording and g.pulses == g.tick == 0


@pytest.mark.parametrize("offset", (-SYNC_WINDOW, SYNC_WINDOW))
def test_starboard_follows_the_recorded_taps_and_retains_them_on_retry(offset: int) -> None:
    g = Passage(True)
    g.start()
    recorded = [CUES[0] - WINDOW, CUES[1] + WINDOW, CUES[2] - WINDOW]
    for tick in recorded:
        wait(g, tick - 1)
        g.step(False, False, True)
    wait(g, recorded[2] + LONG, fire=True)
    assert g.status == "next" and g.recording == recorded
    g.start()
    wait(g, recorded[0] + SYNC_WINDOW)
    assert g.echo_lamp and not g.lamp
    g.step(False, False, True)
    assert g.status == "retry" and g.tick < CUES[0]
    g.start()
    assert g.replaying and g.recording == recorded
    for i, tick in enumerate(recorded):
        assert g.due == tick
        start = tick + offset
        wait(g, min(start, tick) - 1)
        assert not g.echo_lamp
        for t in range(g.tick + 1, max(tick, start) + 1):
            g.step(False, False, t == start or (i == 2 and t >= start))
            assert g.echo_lamp == (t >= tick)
            assert g.lamp == (t >= start)
        if i < 2:
            wait(g, tick + SHORT)
            assert not g.echo_lamp
    wait(g, max(recorded[2], start) + LONG, fire=True)
    assert g.status == "won" and g.recording == recorded


@pytest.mark.usefixtures("desktop")
@pytest.mark.parametrize("shared", (False, True))
def test_instruments_leave_the_forward_window_and_menus_clear(shared: bool) -> None:
    c = Canvas()
    g = Passage(shared)
    for reduced in (False, True):
        c.screen.fill((1, 2, 3))
        draw_passage(c, g, "R CTRL", "LEFT", "RIGHT", reduced)
        for x, y in ((640, 240), (60, 67), (320, 669)):
            assert c.screen.get_at(px(x, y))[:3] == (1, 2, 3)
        assert c.screen.get_at(px(60, 429))[:3] != (1, 2, 3)
        g.start()
