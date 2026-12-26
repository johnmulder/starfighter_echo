"""Only distinct, compatible strategies can share a comparison."""

from dataclasses import replace
from pathlib import Path

import pygame as pg
import pytest

from echo.app import App
from echo.campaign import best_file
from echo.compare import alternatives, compatible, draw, remember
from echo.graphics import px
from echo.replay import Playback, Replay
from echo.sim import HZ
from tests.test_missions import campaign_clear


@pytest.fixture(scope="module")
def routes() -> tuple[Replay, Replay]:
    armed = Replay.from_game(campaign_clear(4))
    silent = Replay.from_game(campaign_clear(4, silent=True))
    assert armed.duration < silent.duration
    return armed, silent


def test_only_meaningful_changes_produce_a_comparison(routes: tuple[Replay, Replay]) -> None:
    first, other = routes
    assert compatible(first, other)
    assert not compatible(first, first)
    echo = replace(first.echoes[0], cause="", hits=[])
    assert not compatible(first, replace(first, echoes=(echo,)))
    assert compatible(first, replace(first, echoes=other.echoes))
    for changed in (
        replace(other, mission=0),
        replace(other, seed=other.seed + 1),
        replace(other, version=other.version - 1),
        replace(other, difficulty=2),
        replace(other, outcome="hit"),
    ):
        assert not compatible(first, changed)
        assert not compatible(changed, first)


def test_alternate_survives_identical_retries_and_is_not_a_best(
    tmp_path: Path, routes: tuple[Replay, Replay]
) -> None:
    best, old = routes
    path = best_file(tmp_path, best.mission, best.difficulty)
    best.save(path)
    original = path.read_bytes()
    assert not alternatives(path, best)
    remember(path, best, old)
    remember(path, best, best)
    remember(path, best, replace(old, outcome="timeout"))
    assert path.read_bytes() == original
    assert alternatives(path, best) == [old]
    assert alternatives(path, old) == [best]
    alternate = path.with_suffix(".alternate.gz")
    alternate.write_bytes(b"incomplete")
    assert not alternatives(path, best)
    assert alternatives(path, old) == [best]


def test_comparison_holds_the_first_clear_while_the_other_keeps_moving(
    tmp_path: Path, routes: tuple[Replay, Replay], desktop: None
) -> None:
    a = App(tmp_path)
    left, right = map(Playback, routes)
    first, second = routes

    def frames(tick: int) -> tuple[bytes, bytes]:
        draw(
            a.ui,
            left.seek(tick),
            right.seek(tick),
            first.duration,
            second.duration,
            "This flight",
            "Alternate",
        )

        def frame(x: int) -> bytes:
            window = a.canvas.screen.subsurface((*px(x, 104), *px(592, 333)))
            return pg.image.tobytes(window, "RGB")

        return frame(36), frame(652)

    start = frames(12 * HZ)
    assert start[0] != start[1]
    early = frames(first.duration)
    late = frames(second.duration)
    assert early[0] == late[0] and early[1] != late[1]
    assert frames(12 * HZ) == start
