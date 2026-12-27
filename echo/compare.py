"""Compare two completed approaches under the same encounter rules."""

from pathlib import Path
from typing import TYPE_CHECKING

import pygame as pg

from .campaign import DIFFICULTIES, ROUTES
from .convoy import Convoy
from .elite import Elite
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas, Color, px
from .replay import Replay
from .scene import Scene
from .sim import CORE_HP, HZ, SYNC, TURRET_HP, Game, Input

if TYPE_CHECKING:
    from .ui import Interface


def compatible(first: Replay, other: Replay) -> bool:
    if (
        first.outcome != "won"
        or other.outcome != "won"
        or first.sector is not None
        or other.sector is not None
        or first.version != other.version
        or first.elite != other.elite
        or first.mission != other.mission
        or first.difficulty != other.difficulty
        or first.seed != other.seed
    ):
        return False
    # Only the recorded flight path and shots affect the next battle. Changed
    # advisory hit logs or recorded causes alone are not a different strategy.
    return (
        first.inputs != other.inputs
        or len(first.echoes) != len(other.echoes)
        or any(
            a.poses != b.poses or a.volleys != b.volleys
            for a, b in zip(first.echoes, other.echoes, strict=True)
        )
    )


def remember(path: Path, best: Replay, alternate: Replay) -> None:
    """Store one distinct alternate clear beside the personal best."""
    if not best.legacy and compatible(best, alternate):
        alternate.save(path.with_suffix(".alternate.gz"))


def alternatives(path: Path, source: Replay) -> list[Replay]:
    """Return verified, compatible clears distinct from the source."""
    if source.outcome != "won":
        return []
    result: list[Replay] = []
    for file in (path, path.with_suffix(".alternate.gz")):
        replay = Replay.load(file)
        if replay and compatible(source, replay) and all(compatible(r, replay) for r in result):
            result.append(replay)
    return result


def _controls(c: Canvas, x: int, game: Game, accent: Color) -> None:
    controls = game.inputs[-1] if game.inputs else Input()
    y = 464
    for dx, dy in ((-1, 0), (0, -1), (0, 1), (1, 0)):
        active = dx * controls.dx + dy * controls.dy > 0
        c.box(x, y - 13, 26, 26, accent if active else LINE, 0 if active else 1)
        c.poly(
            [
                (x + 13 + 6 * dx, y + 6 * dy),
                (x + 13 - 4 * dx + 6 * dy, y - 4 * dy - 6 * dx),
                (x + 13 - 4 * dx - 6 * dy, y - 4 * dy + 6 * dx),
            ],
            DARK if active else DIM,
        )
        x += 32
    for name, held in (("FIRE", controls.fire), ("FOCUS", controls.focus)):
        c.box(x, y - 13, 68, 26, accent if held else LINE, 0 if held else 1)
        c.mono(name, x + 34, y, DARK if held else DIM, 14, "center")
        x += 74
    active_echoes = sum(game.tick < track.duration for track in game.echoes)
    c.mono(f"ECHOES  {active_echoes}/{len(game.echoes)}", x + 31, y, WHITE, 15)
    kills = sum(s.kills for s in game.stats)
    c.mono(f"KILLS  {kills}", x + 316, y, WHITE, 15, "right")


def _panel(
    c: Canvas,
    x: int,
    image: pg.Surface,
    game: Game,
    duration: int,
    label: str,
    side: str,
    accent: Color,
) -> None:
    c.poly([(x, 90), (x + 8, 60), (x + 44, 60), (x + 36, 90)], accent)
    c.text(side, x + 22, 75, 20, DARK, "display", "center")
    c.text(label.upper(), x + 57, 75, 22, WHITE, "display", max_w=280)
    elapsed = "CLEARED" if game.outcome == "won" else f"{game.tick / HZ:05.2f} s"
    c.mono(f"{elapsed}  /  {duration / HZ:05.2f} s", x + 592, 75, accent, 17, "right")
    c.screen.blit(image, px(x, 104))
    c.box(x, 104, 592, 333, LINE, 1)
    c.box(x, 434, 592 * game.tick / duration, 3, accent)
    _controls(c, x, game, accent)
    c.line((x, 491), (x + 592, 491), LINE)
    if isinstance(game, Convoy):
        pilot = game.stats[0].kills
        wing = sum(s.kills for s in game.stats[1:])
        total = max(1, pilot + wing)
        metrics = (
            ("KESTREL HULL", f"{game.hull} / {game.max_hull}", game.hull / game.max_hull),
            ("PILOT KILLS", str(pilot), pilot / total),
            ("ECHO KILLS", str(wing), wing / total),
        )
    else:
        sync = game.sync / SYNC
        link = f"{game.opened / HZ:.2f} s" if game.opened else f"{sync:.0%}"
        turret, core = TURRET_HP - game.turret_hp, CORE_HP - game.core_hp
        metrics = (
            ("LINKED AT" if game.opened else "RELAY SYNC", link, sync),
            ("TURRET DAMAGE", f"{turret} / {TURRET_HP}", turret / TURRET_HP),
            ("CORE DAMAGE", f"{core} / {CORE_HP}", core / CORE_HP),
        )
    for index, (title, value, fraction) in enumerate(metrics):
        xx = x + 206 * index
        c.mono(title, xx, 521, DIM, 15)
        c.text(value, xx, 560, 32, WHITE, "display")
        c.box(xx, 593, 180, 5, LINE)
        c.box(xx, 593, fraction * 180, 5, accent)


def draw(
    ui: "Interface",
    left: Game,
    right: Game,
    duration_a: int,
    duration_b: int,
    label_a: str,
    label_b: str,
) -> None:
    c = ui.c
    # Render from simulation state, independent of live particles and camera shake.
    scene = Scene(c, ui.a.settings)
    scene.livery = ui.a.scene.livery
    scene.flight(left)
    first = pg.transform.smoothscale(c.screen, px(592, 333))
    scene.flight(right)
    second = pg.transform.smoothscale(c.screen, px(592, 333))
    c.screen.fill(DARK)
    c.stripes(36, 26, ORANGE, h=13)
    if isinstance(left, Convoy) and isinstance(right, Convoy):
        hull = left.hull - right.hull
        slots = len(right.echoes) - len(left.echoes)
        winner, color = ("A", TEAL) if (hull or slots) > 0 else ("B", GOLD)
        if hull:
            gap = f"HULL ADVANTAGE   /   {winner} +{abs(hull)}"
        elif slots:
            gap = f"SAME HULL   /   {winner} USES FEWER ECHOES"
        else:
            gap, color = "SAME HULL AND ECHO COUNT", WHITE
    else:
        delta = abs(duration_b - duration_a) / HZ
        winner, color = ("A", TEAL) if duration_a < duration_b else ("B", GOLD)
        gap = f"{winner} FASTER BY {delta:.3f} s" if delta else "SAME CLEAR TIME"
        if not delta:
            color = WHITE
    mode = "COMPARE ELITE" if isinstance(left, Elite) else "COMPARE CLEARS"
    title = f"{mode}   /   {ROUTES[left.mission].name}   /   {DIFFICULTIES[left.difficulty]}"
    c.mono(title.upper(), 69, 26, WHITE, 15, tracking=2)
    c.mono(gap, 1244, 26, color, 16, "right")
    c.line((36, 47), (1244, 47), LINE)
    _panel(c, 36, first, left, duration_a, label_a, "A", TEAL)
    _panel(c, 652, second, right, duration_b, label_b, "B", GOLD)
