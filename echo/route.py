"""Mission board, private transmissions and Kit's final decision."""

from math import sin
from typing import TYPE_CHECKING

import pygame as pg

from .campaign import ASSISTS, DIFFICULTIES, MISSIONS, best_file, budget
from .cinema import art
from .graphics import DIM, GOLD, LINE, ORANGE, TEAL, WHITE, px

if TYPE_CHECKING:
    from .ui import Interface


def difficulty(ui: "Interface", x: int, y: int) -> None:
    c = ui.c
    index = ui.a.settings.difficulty
    end = c.key(ui.key("left") + " / " + ui.key("right"), x, y, "Difficulty")
    end = c.text(DIFFICULTIES[index].upper(), end, y, 17, TEAL, "display", tracking=1)
    c.text(ASSISTS[index], end + 15, y, 16, DIM)


def campaign(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    p = a.progress
    i = a.selection if a.selection < len(MISSIONS) else p.current
    m = MISSIONS[i]
    # Keep undiscovered ships and wreckage out of locked mission previews.
    if i <= p.current:
        preview = 2.3 if i == 0 else 1.8
        ui.cinema.draw(m.clip, preview + sin(a.page_time * 0.83))
    else:
        a.scene.background(a.page_time, mission=i)
    frame = pg.transform.smoothscale(
        c.screen.subsurface(pg.Rect(px(0, 64), px(1280, 458))), px(680, 243)
    )
    a.scene.background(a.page_time, mission=i)
    c.shade(186)
    c.heading("MARIGOLD   /   ROUTE OUT OF LUMEN", "CAMPAIGN")
    c.mono(f"{p.cleared} / 5   CLEARED", 1195, 95, TEAL, 15, "right", 2)
    c.line((78, 160), (1203, 160), LINE)
    ui.menu(80, 218, 367, 61)
    for j in range(len(MISSIONS)):
        color = TEAL if j < p.cleared else GOLD if j <= p.current else DIM
        c.diamond(56, 218 + j * 61, 6, color, 2 if j > p.current else 0)
        if j < 4:
            c.line((56, 229 + j * 61), (56, 268 + j * 61), color if j < p.cleared else LINE, 2)
    c.img(frame, 859, 315)
    c.box(519, 193, 680, 243, LINE, 1)
    c.stripes(536, 214, ORANGE, h=9)
    status = "CLEARED" if i < p.cleared else "AVAILABLE" if i <= p.current else "LOCKED"
    c.mono(f"0{i + 1}   /   {status}", 562, 214, WHITE, 13, tracking=2)
    remaining = budget(i, a.settings.difficulty)
    if i <= p.current:
        c.text(m.purpose, 519, 469, 20, WHITE, max_w=674)
        text = f"{remaining} REWINDS PER SORTIE" if remaining else "UNLIMITED REWINDS"
        c.mono("60 s    /    " + text, 519, 508, TEAL, 14)
        end = c.key(ui.key("focus"), 519, 556, "Kit’s log")
        if best_file(a.folder, i, a.settings.difficulty).is_file():
            c.key(ui.key("rewind"), end, 556, "Watch best flight")
    else:
        c.text("Clear " + MISSIONS[i - 1].name + " to open this route.", 519, 470, 21, DIM)
    ui.footer(True)
    difficulty(ui, 691, 664)


def log(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    m = MISSIONS[a.mission]
    a.scene.background(a.page_time, mission=a.mission)
    c.shade(182)
    c.heading(f"KIT   /   PRIVATE LOG   /   0{a.mission + 1}", m.log_title.upper())
    c.img(art("kit"), 164, 290)
    c.box(85, 218, 4, 144, TEAL)
    c.mono("ECHO  07", 166, 394, TEAL, 15, "center", 3)
    # Release the rest of the entry once Kit has lived through the event.
    lines = m.log
    if a.mission == 3 and not a.progress.answered:
        lines = (
            "Dad used to test our signal on the landing field.",
            "Mara always worked the light. I watched from the fence.",
        )
    elif a.mission in (1, 2) and a.progress.cleared <= a.mission:
        lines = m.log[:2]
    for n, line in enumerate(lines):
        c.text(line, 302, 232 + 48 * n, 26, WHITE, max_w=864)
    if len(lines) < len(m.log):
        c.mono("TRANSMISSION INCOMPLETE", 302, 394, GOLD, 14, tracking=2)
    c.line((301, 443), (1160, 443), LINE)
    c.mono(
        f"REWINDS   /   {a.progress.rewinds:02}      LIVES LOST   /   {a.progress.deaths:02}",
        302,
        479,
        DIM,
        14,
        tracking=2,
    )
    ui.menu(80, 565, 260)
    ui.footer(True)


def choice(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    a.scene.background(a.page_time, mission=4)
    c.shade(172)
    c.heading("BEACON DOWN   /   MARIGOLD SAFE", "ONE LAST DECISION")
    c.img(art("mara" if a.selection else "kit"), 1010, 295)
    c.text("The drive holds every flight you left behind.", 88, 232, 29)
    c.text("Who carries those memories home?", 88, 277, 29)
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
    c.mono("THIS CHOICE ENDS THE STORY. REPLAY LAST LIGHT TO CHOOSE AGAIN.", 87, 585, GOLD, 14)
    ui.footer()
