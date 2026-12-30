"""Mission selection, paired crew logs and the final decision."""

from typing import TYPE_CHECKING

import pygame as pg

from . import dawn, daybreak, mara
from .campaign import ASSISTS, DIFFICULTIES, ROUTES, best_file, budget
from .cinema import art
from .convoy import CONVOY
from .graphics import DIM, GOLD, LINE, ORANGE, TEAL, WHITE, px

if TYPE_CHECKING:
    from .ui import Interface


def difficulty(ui: "Interface", x: int, y: int) -> None:
    c = ui.c
    index = ui.a.settings.difficulty
    end = c.key(ui.key("left") + " / " + ui.key("right"), x, y, "Difficulty")
    end = c.text(DIFFICULTIES[index].upper(), end, y, 17, TEAL, "display", tracking=1)
    a = ui.a
    mission = a.selection if a.page == "campaign" else a.mission
    hint = "Dodge tracker locks" if mission == CONVOY and index == 2 else ASSISTS[index]
    c.text(hint, end + 15, y, 16, DIM)


def campaign(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    p = a.progress
    epilogue = a.options()[a.selection] == dawn.TITLE
    i = a.selection if a.selection < len(ROUTES) else p.available
    m = ROUTES[i]
    # Keep undiscovered ships and wreckage out of locked mission previews.
    if epilogue:
        daybreak.draw(c, "window", a.page_time, reduced=a.settings.reduced)
        frame = pg.transform.smoothscale(
            c.screen.subsurface(pg.Rect(px(0, 55), px(1280, 458))), px(680, 243)
        )
    elif i <= p.available:
        frame = ui.cinema.approach(i, a.page_time, 680, 243)
    else:
        a.scene.background(a.page_time, mission=i)
        frame = pg.transform.smoothscale(
            c.screen.subsurface(pg.Rect(px(0, 64), px(1280, 458))), px(680, 243)
        )
    a.scene.background(a.page_time, mission=i)
    c.shade(186)
    c.heading("MARIGOLD   /   ROUTE OUT OF LUMEN", "CAMPAIGN")
    total = f"{p.cleared} / 5   CLEARED"
    if p.rescue:
        total += "    +    KESTREL SAFE"
    c.mono(total, 1195, 95, TEAL, 15, "right", 2)
    c.line((78, 160), (1203, 160), LINE)
    step = 53 if p.endings else 61
    ui.menu(80, 218, 367, step)
    for j in range(len(ROUTES)):
        cleared = j < p.cleared or (j == CONVOY and p.rescue)
        color = TEAL if cleared else GOLD if j <= p.available else DIM
        c.diamond(56, 218 + j * step, 6, color, 2 if j > p.available else 0)
        if j < 4:
            c.line(
                (56, 229 + j * step),
                (56, 207 + (j + 1) * step),
                color if j < p.cleared else LINE,
                2,
            )
    c.img(frame, 859, 315)
    c.box(519, 193, 680, 243, LINE, 1)
    c.stripes(536, 214, ORANGE, h=9)
    if epilogue:
        c.mono("EPILOGUE   /   NOW BOARDING", 562, 214, WHITE, 13, tracking=2)
        c.text("Three months later. Your sister saved you a window seat.", 519, 469, 20)
        mode = "SHARED DRIVE" if p.endings[-1] == "keep" else "MANUAL BEAM"
        c.mono("MARIGOLD   /   " + mode, 519, 508, TEAL, 14)
        c.key(ui.key("fire"), 519, 556, "Board the ferry")
        ui.footer(True)
        return
    cleared = i < p.cleared or (i == CONVOY and p.rescue)
    status = "CLEARED" if cleared else "AVAILABLE" if i <= p.available else "LOCKED"
    number = "FLASHBACK" if i == CONVOY else f"0{i + 1}"
    c.mono(f"{number}   /   {status}", 562, 214, WHITE, 13, tracking=2)
    remaining = budget(i, a.settings.difficulty)
    if i <= p.available:
        c.text(m.purpose, 519, 469, 20, WHITE, max_w=674)
        text = f"{remaining} REWINDS PER SORTIE" if remaining else "UNLIMITED REWINDS"
        c.mono("60 s    /    " + text, 519, 508, TEAL, 14)
        end = c.key(ui.key("focus"), 519, 556, "Kit & Mara’s logs")
        if best_file(a.campaign_folder, i, a.settings.difficulty).is_file():
            c.key(ui.key("rewind"), end, 556, "Watch best flight")
    else:
        c.text("Clear " + ROUTES[i - 1].name + " to open this route.", 519, 470, 21, DIM)
    difficulty(ui, 519, 600)
    ui.footer(True)


def log(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    m = ROUTES[a.mission]
    a.scene.background(a.page_time, mission=a.mission)
    c.shade(182)
    lines = m.log
    if a.mission == 3 and not a.progress.answered:
        lines = (
            "Dad let us practice with the porch light.",
            "We blew the bulb before we got the timing right.",
        )
    elif (a.mission in (1, 2) and a.progress.cleared <= a.mission) or (
        a.mission == CONVOY and not a.progress.rescue
    ):
        lines = m.log[:2]
    complete = len(lines) == len(m.log)
    title, name, ship, color = m.log_title, "Kit", "ECHO  07", TEAL
    if a.captain_log:
        title, lines, complete = mara.entry(a.mission, a.progress)
        name, ship, color = "Mara", "MARIGOLD", GOLD
    c.heading(f"{name.upper()}   /   {m.name.upper()}   /   0{a.mission + 1}", title.upper())
    c.img(art(name.lower()), 164, 290)
    c.box(85, 218, 4, 144, color)
    c.mono(ship, 166, 394, color, 15, "center", 3)
    for n, line in enumerate(lines):
        c.text(line, 302, 232 + 48 * n, 26, WHITE, max_w=864)
    if not complete:
        c.mono("TRANSMISSION INCOMPLETE", 302, 394, GOLD, 14, tracking=2)
    c.line((301, 443), (1160, 443), LINE)
    if a.captain_log:
        aboard = 74 if a.mission == CONVOY and not complete else 86
        c.mono(
            f"CAPTAIN’S LOG   /   MARIGOLD   /   {aboard} ABOARD", 302, 479, GOLD, 14, tracking=2
        )
    else:
        c.mono(
            f"REWINDS   /   {a.progress.rewinds:02}      LIVES LOST   /   {a.progress.deaths:02}",
            302,
            479,
            DIM,
            14,
            tracking=2,
        )
    ui.menu(80, 565, 260)
    c.line((76, 631), (1205, 631), LINE)
    label = "Read Kit’s log" if a.captain_log else "Read Mara’s log"
    end = c.key(ui.key("left") + " / " + ui.key("right"), 79, 664, label)
    c.key(ui.key("pause"), end, 664, "Back")


def choice(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    a.scene.background(a.page_time, mission=4)
    c.shade(172)
    c.heading("BEACON DOWN   /   MARIGOLD SAFE", "ONE LAST DECISION")
    c.img(art("mara"), 1010, 295)
    c.text("The drive holds every flight you left behind.", 88, 232, 29)
    c.text("Who carries those memories home?", 88, 277, 29)
    c.key(ui.key("focus"), 88, 335, "Ask Mara what she wants")
    ui.menu(82, 410, 379, 84)
    for i, (first, second) in enumerate(
        (
            ("No one can copy another flight.", "Only Kit will remember the other flights."),
            (
                "Link the drive to the Marigold.",
                "Mara will feel every loss and remember with Kit."
                if a.progress.deaths
                else "Mara will remember every flight with Kit.",
            ),
        )
    ):
        c.text(first, 490, 396 + i * 84, 21, WHITE if a.selection == i else DIM)
        c.text(second, 490, 424 + i * 84, 18, DIM)
    c.mono("BOTH ENDINGS UNLOCK THE CONVOY. REPLAY LAST LIGHT TO CHOOSE AGAIN.", 87, 585, GOLD, 14)
    ui.footer()
