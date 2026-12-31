"""Draw replay and takeover screens in 1280×720 field coordinates."""

from typing import TYPE_CHECKING

import pygame as pg

from . import compare, escort_art
from .analysis import _cause
from .campaign import DIFFICULTIES, ROUTES
from .convoy import Convoy
from .elite import Elite
from .graphics import DARK, DIM, ECHO, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas, px
from .sim import HZ, Game
from .survival import Survival, draw_survival
from .tactics import BAR, CHART, ROWS, SPEED_LABELS, Tactics
from .telemetry import trial_finish
from .trial_art import draw_trial
from .trials import Trial

if TYPE_CHECKING:
    from .ui import Interface

_COLORS = (ORANGE, GOLD, TEAL)
_PANEL = (11, 26, 42)


def _mission(g: Game) -> str:
    if isinstance(g, Survival):
        return f"SURVIVAL  /  SECTOR {g.sector:02}"
    if isinstance(g, Trial):
        return f"TRIAL {g.index + 1:02}  /  {g.spec.name.upper()}"
    if isinstance(g, Elite):
        return f"ELITE  /  {ROUTES[g.mission].name.upper()}"
    return ROUTES[g.mission].name.upper()


def _loss(g: Game) -> str:
    return trial_finish(g) if isinstance(g, Trial) else _cause(g)[0]


def _clock(t: Tactics) -> str:
    return f"{t.tick / HZ:06.3f}  /  {t.duration / HZ:06.3f} s"


def key_row(
    ui: "Interface", keys: list[tuple[str, str]], y: int = 692, *, accent: str = ""
) -> None:
    # Constrain each label to its column even for wide user-defined bindings.
    c = ui.c
    x = 44.0
    width = (1110 if accent else 1200) / len(keys)
    for actions, hint in keys:
        name = " / ".join(ui.key(k) for k in actions.split())
        w = width + (90 if actions == accent else 0)
        size = min(max(len(name) * 8 + 15, 26), w * 0.55)
        color = TEAL if actions == accent else WHITE
        c.box(x, y - 12, size, 24, (24, 43, 59))
        c.box(x, y - 12, size, 24, (94, 121, 141), 0.7)
        c.text(name, x + size / 2, y, 13, WHITE, "mono", "center", max_w=size - 6)
        c.text(hint, x + size + 9, y, 17, color, max_w=w - size - 21)
        x += w


def _transport(ui: "Interface", t: Tactics) -> None:
    a, c = ui.a, ui.c
    c.shade(238, DARK, 0, 649, 1280, 71)
    x, end = BAR
    width = end - x
    at = x + width * t.tick / t.duration
    c.box(x, 658, width, 3, LINE)
    c.box(x, 658, at - x, 3, TEAL)
    if t.right:
        for pb, col in ((t.left, TEAL), (t.right, GOLD)):
            c.box(x + width * pb.replay.duration / t.duration - 1, 651, 2, 15, col)
    c.diamond(at, 659, 6, WHITE)
    keys = [("fire", "Pause" if a.playing else "Play"), ("left right", "Scrub")]
    if t.right:
        if len(t.candidates) > 1:
            keys.append(("up down", f"Clear {t.index + 1}/{len(t.candidates)}"))
    else:
        keys.append(("up down", "Isolate"))
    if a.page == "review":
        keys += [("focus", "Timeline"), ("rewind", "Take control")]
    else:
        keys.append(("focus", "Speed  " + SPEED_LABELS[t.speed]))
    keys.append(("pause", "Back"))
    key_row(ui, keys)


def _mark_loss(c: Canvas, g: Game) -> None:
    x, y = g.ship if isinstance(g, Convoy) and not g.hull else (g.pilot.x, g.pilot.y)
    for i in range(4):
        c.arc(x, y, 44, i / 4 + 0.04, 0.17, GOLD, 4)
    c.diamond(x, y, 13, WHITE, 2)


def _field(ui: "Interface", t: Tactics, *, detail: bool = False) -> None:
    a, c = ui.a, ui.c
    g = t.pb.game
    reference = a.reference if t.origin in ("won", "results") else None
    a.scene.flight(g, solo=-1 if detail else a.solo, reference=None if detail else reference)
    ended = g.outcome not in ("won", "flying")
    if ended and (detail or a.solo in (-1, 0)):
        _mark_loss(c, g)
    if detail:
        return
    c.shade(235, DARK, 0, 0, 1280, 62)
    c.stripes(36, 31, ORANGE, h=14)
    mode = "INSTANT REPLAY" if t.instant else "REPLAY"
    state = "PLAYING" if a.playing else "PAUSED"
    c.mono(f"{mode}   /   {state}   {SPEED_LABELS[t.speed]}", 71, 31, TEAL, 15)
    ship = "ALL SHIPS" if a.solo < 0 else "PILOT" if not a.solo else f"ECHO {a.solo}"
    label = _loss(g) if ended else ship
    color = GOLD if ended else WHITE if a.solo < 0 else ECHO[a.solo]
    c.text(label.upper(), 640, 30, 23, color, "display", "center", max_w=336)
    if isinstance(g, Trial):
        c.mono(f"TRIAL {g.index + 1:02}", 904, 31, GOLD, 14, "center")
    elif isinstance(g, Elite):
        c.mono(f"ELITE / {g.phase.upper()}", 904, 31, GOLD, 14, "center")
    elif isinstance(g, Convoy):
        c.mono(f"HULL {g.hull}/{g.max_hull}", 904, 31, GOLD, 14, "center")
    elif reference and a.solo in (-1, 0):
        c.mono(f"PB {reference.duration / HZ:.2f} s", 904, 31, GOLD, 14, "center")
    c.mono(_clock(t), 1244, 31, WHITE, 16, "right")


def _events(c: Canvas, t: Tactics) -> None:
    x0, end = CHART
    scale = (end - x0) / t.duration
    c.box(40, 484, 1200, 148, _PANEL)
    objective = "DEFENSE" if isinstance(t.pb.game, Convoy) else "RELAYS"
    action = "VOLLEYS" if isinstance(t.pb.game, Trial) else "DAMAGE"
    for lane, name in enumerate(("THREATS", action, objective)):
        y = ROWS[lane]
        c.mono(name, 58, y, _COLORS[lane], 14, tracking=2)
        c.box(x0, y - 9, end - x0, 18, DARK)
    step = max(1, round(t.duration / (9 * HZ)))
    for tick in range(0, t.duration, step * HZ):
        x = x0 + scale * tick
        c.line((x, 501), (x, 600), LINE)
        if x < end - 78:
            c.mono(f"{tick // HZ}s", x, 616, DIM, 12, "center")
    c.mono(f"{t.duration / HZ:.2f}s", end, 616, DIM, 12, "right")
    for mark in t.timeline.marks:
        start = x0 + scale * mark.tick
        y = ROWS[mark.lane]
        col = _COLORS[mark.lane]
        if mark.end_tick > mark.tick:
            c.box(start, y - 3, (mark.end_tick - mark.tick) * scale, 6, col)
        if mark.lane == 0:
            c.poly([(start - 5, y - 6), (start + 5, y - 6), (start, y + 6)], col)
        elif mark.lane == 1:
            c.diamond(start, y, 6, col)
        else:
            c.disc(start, y, 5, col)
        if mark.tick == t.tick:
            c.disc(start, y, 9, WHITE, 2)
    at = x0 + scale * t.tick
    c.line((at, 496), (at, 601), WHITE, 1.5)
    c.poly([(at - 5, 489), (at + 5, 489), (at, 496)], WHITE)


def _timeline(ui: "Interface", t: Tactics) -> None:
    a, c, g = ui.a, ui.c, t.pb.game
    _field(ui, t, detail=True)
    field = pg.transform.smoothscale(c.screen, px(704, 396))
    c.screen.fill(DARK)
    c.stripes(42, 34, ORANGE, h=14)
    heading = _mission(g)
    if not isinstance(g, Trial):
        heading += f"   /   {DIFFICULTIES[g.difficulty].upper()}"
    c.mono(
        f"TIMELINE   /   {heading}",
        78,
        34,
        TEAL,
        15,
        tracking=2,
    )
    state = "PLAYING" if a.playing else "PAUSED"
    c.mono(f"{state}   {SPEED_LABELS[t.speed]}     {_clock(t)}", 1237, 34, WHITE, 16, "right")
    c.img(field, 394, 265)
    c.box(42, 67, 704, 396, LINE, 1)
    c.box(43, 433, 702, 29, _PANEL)
    if isinstance(g, Survival):
        metrics = (f"WAVE {g.wave}", f"KILLS {g.kills}", f"SHIELDS {g.shields}")
    elif isinstance(g, Trial):
        metrics = (
            f"WAVE {g.phase + 1}/{len(g.spec.waves)}",
            f"SYNC {g.sync / HZ:.3f} s",
            f"AMMO {g.ammo}/{g.spec.ammo}" if g.spec.ammo else f"VOLLEYS {g.volleys}",
        )
    elif isinstance(g, Convoy):
        active = sum(g.tick < tr.duration for tr in g.echoes)
        metrics = (
            f"HULL {g.hull}/{g.max_hull}",
            f"ECHOES {active}/{len(g.echoes)}",
            f"RAIDERS {len(g.raiders)}",
        )
    else:
        link = f"LINKED {g.opened / HZ:.3f} s" if g.opened else f"SYNC {g.sync / HZ:.3f} s"
        metrics = (link, f"TURRET {g.turret_hp} HP", f"CORE {g.core_hp} HP")
    for i, text in enumerate(metrics):
        c.mono(text, 161 + i * 233, 447, WHITE, 14, "center")
    # Distinct events can share a tick. Show simultaneous labels together.
    at = t.timeline.jump(t.tick + 1, -1)
    marks = [m for m in t.timeline.marks if m.tick == at]
    label = marks[-1].label if marks else "Launch"
    color = _COLORS[marks[-1].lane] if marks else TEAL
    c.mono(f"EVENT   /   {at / HZ:06.3f} s", 784, 80, color, 14, tracking=2)
    c.text(label.upper(), 782, 111, 26, WHITE, "display", max_w=447)
    if len(marks) > 1:
        also = "   /   ".join(m.label for m in marks[:-1])
        c.text(also, 784, 138, 17, color, max_w=447)
    upcoming = next((m for m in t.timeline.marks if m.tick > t.tick), None)
    note = (
        f"Next   {upcoming.tick / HZ:06.3f} s   /   {upcoming.label}"
        if upcoming
        else "End of recording"
    )
    c.text(note, 784, 163, 17, DIM, max_w=450)
    c.line((784, 185), (1232, 185), LINE)
    ui.menu(773, 216, 466, 45)
    choice = t.options()[a.selection]
    if choice == "Take control":
        hint = (
            "Practice from here. Scores and recordings stay intact."
            if g.outcome == "flying"
            else "Practice begins one tick before the flight ended."
        )
    elif choice == "Squadron paths":
        hint = "Trace the pilot and each recording together."
    elif choice == "Compare clears":
        hint = "Watch two successful approaches side by side."
    elif choice == "Last 3 seconds":
        hint = "Watch the end of this flight at half speed."
    elif choice.startswith("Speed"):
        hint = "Cycle through normal, half and quarter speed."
    else:
        hint = "Jump between events or click a marker below."
    c.text(t.message or hint, 784, 439, 18, GOLD if t.message else DIM, max_w=449)
    _events(c, t)
    key_row(
        ui,
        [
            ("left right", "Jump event"),
            ("up down", "Navigate"),
            ("fire", "Select"),
            ("rewind", "Take control"),
            ("pause", "Replay"),
        ],
    )


def _moment(ui: "Interface", t: Tactics, g: Game) -> None:
    """Show the live checkpoint, the original event and this exercise's time limit."""
    a, c, m = ui.a, ui.c, t.moment
    assert m
    label = "CHECKPOINT" if a.page == "moment_ready" else "PRACTICE"
    if not t.passed and g.outcome not in ("won", "flying"):
        _mark_loss(c, g)
        label = _loss(g).upper()
    field = pg.transform.smoothscale(c.screen, px(576, 324))
    c.shade(226)
    if a.page == "moment_ready":
        title = "PRACTICE THIS MOMENT"
    elif a.page == "take_pause":
        title = "PRACTICE PAUSED"
    else:
        title = "GOAL MET" if t.passed else "TRY AGAIN"
    c.heading(f"{_mission(g)}   /   UNSCORED", title, 86, 65)
    marker = "RELAYS OPEN" if m.at > a.game.tick else "ORIGINAL FLIGHT"
    c.mono(f"{marker}   /   {m.at / HZ:.2f} s", 1193, 65, GOLD, 15, "right")
    c.text(m.title.upper(), 1193, 112, 27, WHITE, "display", "right", max_w=455)
    c.line((86, 160), (1194, 160), LINE)
    c.mono("GOAL", 87, 197, TEAL, 16, tracking=2)
    c.text(m.goal, 180, 197, 24, WHITE, max_w=1012)
    if t.guidance:
        c.mono("TIP", 87, 231, GOLD, 16, tracking=2)
        c.text(m.cue, 180, 231, 21, WHITE, max_w=1012)

    ui.menu(80, 300, 464, 58)
    c.text("Your original flight and echoes are unchanged.", 88, 601, 19, DIM, max_w=456)
    c.img(field, 905, 429)
    c.box(617, 267, 576, 324, LINE, 1)
    c.box(618, 268, 574, 28, _PANEL)
    c.mono(label, 632, 282, TEAL, 14)
    c.mono(f"{g.tick / HZ:05.2f} s", 1178, 282, WHITE, 15, "right")
    # The gold diamond stays at the original event as the new attempt advances.
    scale = 576 / (m.end - m.start)
    now = (g.tick - m.start) * scale
    c.box(617, 589, 576, 3, LINE)
    c.box(617, 589, now, 3, TEAL)
    c.diamond(617 + scale * (m.at - m.start), 591, 6, GOLD)
    c.line((617 + now, 582), (617 + now, 598), WHITE, 2)
    c.mono(f"START  {m.start / HZ:.2f} s", 617, 611, DIM, 13)
    c.mono(f"END  {m.end / HZ:.2f} s", 1193, 611, DIM, 13, "right")
    c.line((44, 636), (1236, 636), LINE)
    key_row(
        ui,
        [
            ("up down", "Navigate"),
            ("left right", "Adjust"),
            ("fire", "Select"),
            ("pause", "Resume" if a.page == "take_pause" else "Return to retry"),
        ],
        672,
    )


def _practice(ui: "Interface", t: Tactics, g: Game) -> None:
    a, c = ui.a, ui.c
    a.scene.flight(g)
    if a.page == "takeover":
        if isinstance(g, Trial):
            draw_trial(ui, g)
        elif isinstance(g, Convoy):
            escort_art.draw_convoy(ui, g)
        elif isinstance(g, Survival):
            draw_survival(ui, g)
            c.box(0, 671, 1280, 49, DARK)
            c.mono("TAKEOVER   /   UNSCORED", 28, 695, TEAL, 15)
            x = c.key(ui.key("rewind"), 419, 695, "Retry from takeover")
            c.key(ui.key("pause"), x, 695, "Pause / leave")
        else:
            ui.hud(g)
        return
    if t.moment:
        _moment(ui, t, g)
        return
    c.shade(230 if isinstance(g, Trial) else 210)
    won = g.outcome in ("won", "sector")
    title = "PAUSED" if g.outcome == "flying" else "PRACTICE CLEAR" if won else _loss(g).upper()
    c.heading(f"TAKEOVER   /   {_mission(g)}", title, 91, 101)
    c.text(
        "Practice only. Your original flight, records and campaign are unchanged.", 91, 212, 21, DIM
    )
    c.line((89, 250), (1194, 250), LINE)
    ui.menu(80, 328, 459, 67)
    start = min(t.tick, t.pb.replay.duration - 1)
    for i, (name, tick) in enumerate((("TAKEOVER", start), ("CURRENT", g.tick))):
        x = 649 + i * 288
        c.mono(name, x, 315, TEAL, 15, tracking=2)
        c.text(f"{tick / HZ:06.3f} s", x, 374, 42, WHITE, "display")
    if isinstance(g, Trial) and not won and g.outcome != "flying":
        c.text(g.reason, 650, 450, 20, GOLD, max_w=543)
    elif t.message:
        c.text(t.message, 650, 450, 20, GOLD, max_w=543)
    ui.footer(True)


def draw(ui: "Interface", t: Tactics) -> None:
    if t.branch:
        _practice(ui, t, t.branch)
    elif t.paths:
        t.paths.draw(ui, t.tick, ui.a.solo)
        _transport(ui, t)
    elif t.right:
        compare.draw(
            ui,
            t.left.game,
            t.right.game,
            t.left.replay.duration,
            t.right.replay.duration,
            "This flight" if t.left is t.pb else "Takeover",
            t.candidates[t.index][1],
        )
        _transport(ui, t)
    elif ui.a.page == "timeline":
        _timeline(ui, t)
    else:
        _field(ui, t)
        _transport(ui, t)
