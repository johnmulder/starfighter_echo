"""Exercise Marigold's shutters against simulation events on the 120 Hz clock."""

import pytest

from echo.sim import COPY_LENGTH, HZ, LIMIT, Game, Launch, Pose, Track
from echo.watch import LAST_LIGHT, WARNING, Scan, Watch, beacon_scans, standard_light
from tests.test_missions import campaign_clear
from tests.test_watch import play


@pytest.mark.parametrize("silent", [False, True])
def test_forecast_agrees_with_the_winning_replay(silent: bool) -> None:
    flight = campaign_clear(4, silent=silent)
    g = Watch(LAST_LIGHT, flight)
    live = Game(flight.echoes, mission=4)
    volleys = []
    for controls in flight.inputs:
        live.step(controls)
        for event in live.events:
            if event.kind == "mirror":
                volleys.append(live.tick)
    assert live.outcome == "won"
    assert [s.start for s in g.scans] == [4 * HZ, 12 * HZ, 20 * HZ]
    assert len(volleys) == (0 if silent else 4)
    for scan in g.scans:
        hits = [t for t in volleys if scan.start <= t < scan.start + COPY_LENGTH]
        assert scan.first_shot == next(iter(hits), None)
        if not hits:
            g.tick = scan.warning
            assert not g.flash() and not g.guarded
            g.step()
            assert g.status == "running"


def test_first_shot_is_exclusive_and_one_tap_protects_the_entire_scan() -> None:
    flight = standard_light()
    assert flight.outcome == "won" and flight.copies_armed
    first = beacon_scans(flight)[0]
    assert first.first_shot and first.warning == first.first_shot - WARNING
    for tick in (first.warning, first.first_shot - 1):
        g = play(LAST_LIGHT, until=tick, skip=(3,))
        assert not g.guarded and g.scan == first and g.flash()
        assert g.guarded and not g.flash()
        while g.tick < first.end:
            assert g.guarded
            g.step()
        assert not g.guarded and g.scan is None and g.status == "running"
        assert not g.lamp and g.blocked == 1
    early = play(LAST_LIGHT, until=first.warning - 1)
    assert not early.flash()
    late = play(LAST_LIGHT, skip=(3,))
    assert late.status == "lost" and late.tick == first.first_shot and not late.flash()
    assert late.hint and not late.stars and not late.blocked
    assert play(LAST_LIGHT, skip=(11,)).blocked == 1
    assert Watch(LAST_LIGHT).flight is flight


def test_mixed_late_echoes_are_grouped_and_cut_off_at_the_clear() -> None:
    at = 28 * HZ
    shot = (Launch(1010, 520, 0, -800),)
    trail = Track([Pose()] * LIMIT, {at + 51: shot, at + 8 * HZ: shot})
    near = Track([Pose()] * LIMIT, {at + 1: shot, at + 63: shot})
    flight = Game([trail, near], mission=4)
    flight.tick = at + 8 * HZ - 1
    g = Watch(LAST_LIGHT, flight)
    assert g.scans[-1] == Scan(at, at + 1) and len(g.scans) == 4
    g.tick = at - 1
    g.completed = 3
    g.step()
    assert g.status == "decision" and not g.flash()
    g.decide(1)
    assert g.flash()
    while g.tick < at + 2 * HZ:
        g.step()
    assert g.blocked == 1 and not g.guarded and g.status == "running"
    flight.tick += 1
    assert beacon_scans(flight)[-1].first_shot == flight.tick
    g.tick = at + 1
    assert not g.flash()


def test_a_silent_recording_needs_no_shutters_or_lamp() -> None:
    g = Watch(LAST_LIGHT, campaign_clear(4, silent=True))
    while g.tick < 8 * HZ - 1:
        g.step()
    assert not g.blocked and g.status == "running" and not g.lamp
    assert play(LAST_LIGHT, skip=(9,)).stars == 1
    assert play(LAST_LIGHT, skip=(32,)).failure == "Transfer helm control missed"
    g = play(LAST_LIGHT, until=LIMIT - 1)
    g.power[1] = 30 * HZ
    g.step()
    assert g.stars == 2 and g.blocked == 2
