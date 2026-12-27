"""Draw the challenge hub, Hangar, pilot records and run results."""

from math import sin
from typing import TYPE_CHECKING

import pygame as pg

from . import elite_art, hangar
from .campaign import DIFFICULTIES, MISSIONS, TIMEOUTS
from .challenges import DAILY, ELITE, MENU, RUSH, SURVIVAL
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, S, sprite
from .pilot import draw_record
from .school import TACTICS
from .sim import HZ
from .survival import Survival, clock

if TYPE_CHECKING:
    from .ui import Interface


def draw(ui: "Interface") -> None:
    page = ui.a.page
    if page == "hangar":
        hangar.draw(ui)
    elif page == "records":
        draw_record(ui)
    elif page == "results":
        results(ui)
    else:
        hub(ui)


def _preview(ui: "Interface", mode: str, t: float) -> None:
    a, c = ui.a, ui.c
    # A small orbital plot over the active approach.
    x, y = 860, 281
    for radius in (74, 122):
        for i in range(4):
            c.arc(x, y, radius, 0.018 + i / 4, 0.214, LINE)
            c.arc(x, y, radius, 0.03 * t + i / 4, 0.012, TEAL, 2)
    if mode == RUSH:
        for i in range(5):
            left = 582 + i * 140
            top = 304 - 62 * sin(i * 0.785)
            if i:
                c.line((left - 140, 304 - 62 * sin((i - 1) * 0.785)), (left, top), LINE, 3)
            c.disc(left, top, 40, DARK)
            c.glow(left, top, 66, (100, 29, 12))
            c.arc(left, top, 40, 0, 1, ORANGE, 2)
            c.text(f"0{i + 1}", left, top, 26, WHITE, "display", "center")
            c.mono(MISSIONS[i].target.upper(), left, top + 62, GOLD, 13, "center")
        return
    if mode == SURVIVAL:
        for i in range(5):
            xx = x + 118 * (i - 2)
            yy = 216 + sin(t + i) * 7 + 15 * abs(i - 2)
            c.glow(xx, yy, 44, (102, 29, 6))
            c.img(sprite("fighter"), xx, yy)
        for i in (-1, 1):
            c.img(sprite("fighter"), x + 218 * i, 310 + 11 * sin(t))
        c.img(hangar.hull(a.pilot.livery), x + 103 * sin(t), 355)
        return
    for u, v in ((108, 253), (101, 343)):
        ui.cinema.plume(x + (u - 256) * 0.58, y + (v - 256) * 0.58, 113, t, (41, 189, 253))
    c.img(pg.transform.smoothscale_by(hangar.hull(a.pilot.livery, preview=True), 0.58 * S), x, y)


def hub(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    ch = a.challenges
    mode = MENU[a.selection]
    d = ch.difficulty
    day = ch.daily
    t = 0.0 if a.settings.reduced else a.page_time
    preview = ui.cinema.approach(day.mission, t, 680, 235) if mode == DAILY else None
    if mode == ELITE:
        preview = elite_art.preview(4, 2.0 if a.settings.reduced else t, 680, 235)
    a.scene.background(t, mission=day.mission if mode == DAILY else 4 if mode == SURVIVAL else 0)
    c.shade(155)
    c.shade(136, DARK, 0, 0, 478, 720)
    c.heading("PILOT   /   OFFLINE", "CHALLENGES")
    c.mono(
        f"{a.pilot.title.upper()}    /    {a.pilot.total} OF 15 MEDALS",
        1198,
        104,
        TEAL,
        15,
        "right",
    )
    c.line((79, 155), (1201, 155), LINE)
    ui.menu(80, 201, 378, 62)
    if preview:
        c.img(preview, 860, 283)
        c.box(520, 165, 680, 235, LINE, 1)
    else:
        _preview(ui, mode, t)
    c.line((518, 409), (1200, 409), LINE)
    best = 0
    classic = 0
    if mode == DAILY:
        best = a.pilot.daily.get(day.key(d), 0)
        classic = a.pilot.classic_daily.get(day.key(d), 0)
        tag = f"{day.day.isoformat()}    /    SEED {day.seed}"
        title = MISSIONS[day.mission].name
        rule = f"Destroy the {MISSIONS[day.mission].target.lower()}. {day.objective}."
        plan = (
            "A silent echo holds left. Fly right at launch." if day.silent else TACTICS[day.mission]
        )
        note = "One flight with prepared echoes. Retry as often as you like."
    elif mode == RUSH:
        best = a.pilot.rush.get(d, 0)
        classic = a.pilot.classic_rush.get(d, 0)
        tag = "FIVE BOSSES    /    PREPARED ECHOES"
        title = "Race the clock"
        rule = "Clear all five encounters in order. Every attempt adds time."
        plan = TACTICS[0]
        note = ("Two spare ships.", "One spare ship.", "No spare ships.")[
            d
        ] + " The clock stops between fights."
    elif mode == SURVIVAL:
        best, kills = a.pilot.survival.get(d, (0, 0))
        tag = f"ENDLESS WAVES    /    {kills} KILLS AT BEST"
        title = "Hold the line"
        rule = "Dodge the incoming waves. Every minute adds your last flight."
        plan = "The last three echoes fight with you. No extra ships."
        note = "Longest survival wins. Squadron kills break ties."
    elif mode == ELITE:
        tag = "FIVE REMATCHES    /    UNLIMITED REWINDS"
        title = "Elite encounters"
        rule = "Break shields, defuse mines and outfly interceptor pairs."
        plan = "Fly with prepared echoes or record your own formation."
        note = "Enemy squads change tactics as you break the boss’s armor."
    elif mode == "Pilot record":
        tag = "CAMPAIGN    /    D THROUGH S"
        title = "Pilot record"
        rule = "See your best clear, highest grade and medals for each mission."
        plan = "Enable your best flight as an amber ghost in combat."
        note = "A ghost cannot shoot, take a hit or fill an echo slot."
    elif mode == "Hangar":
        tag = f"{sum(a.pilot.unlocked)} OF {len(hangar.NAMES)} FINISHES    /    EQUIPPED"
        title = hangar.NAMES[a.pilot.livery]
        rule = "Preview fighter designs and equip an unlocked finish."
        plan = "Earn a campaign medal or set a challenge record."
        note = "Paint changes the fighter’s appearance only."
    else:
        tag = "FLIGHT DECK"
        title = "Return to title"
        rule = "Your pilot record stays on this computer."
        plan = note = ""
    c.mono(tag, 521, 439, TEAL, 14)
    c.text(title.upper(), 520, 477, 31, WHITE, "display", max_w=460)
    if mode in (DAILY, RUSH, SURVIVAL):
        c.mono(
            "ORIGINAL RULES" if classic and not best else "PERSONAL BEST",
            1196,
            439,
            DIM,
            14,
            "right",
        )
        best = best or classic
        c.text(clock(best) if best else "—", 1196, 477, 25, GOLD, "display", "right")
    for row, line in enumerate((rule, plan, note)):
        c.text(line, 521, 526 + row * 33, 20, WHITE if row == 0 else DIM, max_w=676)
    c.line((79, 631), (1201, 631), LINE)
    x = c.key(ui.key("up") + " / " + ui.key("down"), 79, 664, "Navigate")
    x = c.key(ui.key("fire"), x, 664, "Launch" if a.selection < 3 else "Select")
    x = c.key(ui.key("pause"), x, 664, "Back")
    if mode in (DAILY, RUSH, SURVIVAL, ELITE, "Pilot record"):
        x = c.key(ui.key("left") + " / " + ui.key("right"), max(x, 763), 664, "Difficulty")
        c.text(DIFFICULTIES[d].upper(), x, 664, 18, TEAL, "display")


def _reason(ui: "Interface") -> str:
    g = ui.a.game
    if g.outcome == "timeout":
        return TIMEOUTS[g.mission]
    if g.outcome == "beam":
        return "TURRET SWEEP"
    if g.outcome == "strike":
        return "HUNTER STRIKE"
    return {
        "copy": "REFLECTED FIRE",
        "collision": "COLLISION",
        "flanker": "FLANKING FIRE",
        "barrage": "WING BARRAGE",
    }.get(g.fatal_source, "ESCORT FIRE")


def results(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    ch = a.challenges
    g = a.game
    won = g.outcome == "won"
    a.scene.aftermath(g, a.page_time)
    c.shade(203)
    if ch.mode == DAILY:
        title = "Daily clear" if ch.cleared else "Goal missed" if won else "Flight lost"
    elif ch.mode == RUSH:
        title = (
            "Rush complete"
            if ch.cleared
            else "Boss down"
            if won
            else "Ship lost"
            if ch.spares
            else "Run over"
        )
    else:
        title = "Survival ended"
    c.heading(f"{ch.mode.upper()}   /   {DIFFICULTIES[ch.difficulty].upper()}", title.upper())
    if a.unlocked:
        c.mono(f"NEW FINISH   /   {a.unlocked.upper()}", 1198, 108, GOLD, 15, "right")
    c.line((79, 158), (1201, 158), LINE)
    c.mono("NEW PERSONAL BEST" if ch.record else "RUN TIME", 87, 216, TEAL, 16)
    c.text(clock(ch.ticks), 83, 279, 54, WHITE, "display")
    if ch.previous:
        c.mono("PRIOR BEST   /   " + clock(ch.previous), 87, 341, DIM, 14)
    ui.menu(80, 430, 378, 59)
    if ch.mode == RUSH:
        c.mono("BOSS RUSH   /   SPLITS", 531, 209, TEAL, 15)
        spares = "1 SPARE SHIP" if ch.spares == 1 else f"{ch.spares} SPARE SHIPS"
        c.mono(spares, 1195, 209, GOLD, 14, "right")
        for i, m in enumerate(MISSIONS):
            y = 259 + i * 49
            c.line((530, y - 25), (1196, y - 25), LINE)
            text = "—"
            if i < len(ch.splits):
                ticks = ch.splits[i] - (ch.splits[i - 1] if i else 0)
                text = clock(ticks)
            elif i == len(ch.splits) and not won:
                text = _reason(ui)
            c.mono(f"0{i + 1}", 536, y, DIM, 15)
            c.text(m.name, 593, y, 21, WHITE if i <= len(ch.splits) else DIM)
            c.mono(text, 1194, y, TEAL if i < len(ch.splits) else GOLD, 16, "right")
        if ch.continuing:
            hint = TACTICS[len(ch.splits)]
            if not won:
                hint = "A spare retries this boss. The failed flight stays on the clock."
        else:
            hint = (
                "All five bosses cleared."
                if won
                else "No spare ships left. Try again from Split Gate."
            )
        c.text(hint, 531, 540, 20, WHITE, max_w=665)
    else:
        if isinstance(g, Survival):
            lines = (
                ("Sector", str(g.sector)),
                ("Wave", str(g.wave)),
                ("Squadron kills", str(g.kills)),
                ("Armed echoes", str(len(g.echoes))),
            )
            note = "Each completed minute supplies a wingman for the next sector."
        else:
            lines = (
                ("Encounter", MISSIONS[g.mission].name),
                ("Objective", ch.daily.objective),
                ("Linked", f"{g.opened / HZ:.2f} s" if g.opened else "—"),
                ("Squadron kills", str(sum(s.kills for s in g.stats))),
            )
            note = "Clear the boss and meet the objective on the same flight."
            if ch.cleared:
                note = f"{ch.daily.day.isoformat()}    /    {ch.daily.status(g)}"
        c.mono(
            "OBJECTIVE MET"
            if ch.cleared
            else "BOSS DOWN   /   OBJECTIVE MISSED"
            if won
            else _reason(ui),
            531,
            213,
            TEAL if ch.cleared else GOLD,
            16,
        )
        for i, (name, value) in enumerate(lines):
            y = 281 + i * 60
            c.line((531, y - 29), (1196, y - 29), LINE)
            c.text(name, 531, y, 20, DIM)
            c.text(value, 1196, y, 21, WHITE, "display", "right", max_w=467)
        c.text(note, 531, 540, 20, WHITE, max_w=663)
    ui.footer(True)
    c.key(ui.key("rewind"), 928, 664, "Review flight" if won else "Slow replay")
