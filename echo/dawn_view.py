"""Camera blocking, passenger interactions and captions aboard the dawn ferry."""

from math import cos
from typing import TYPE_CHECKING

from . import daybreak, postcard
from .acting import BLINK, REST, SMILE, WORRIED, actor
from .dawn import BOARDING, DEPARTURE, LETTER, ROOMS
from .dialogue import DAWN_LINES
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas
from .passage import draw_passage

if TYPE_CHECKING:
    from .ui import Interface

ROOM_NAMES = ("Galley", "Window seat", "Bridge")
COLORS = {"MARA": GOLD, "SOL": daybreak.MINT, "KIT": TEAL}
SMILES = {
    "ticket",
    "gave",
    "hair",
    "coffee",
    "cup",
    "fresh",
    "twice",
    "sleep",
    "race",
    "passenger",
    "first",
}
CONCERN = {"glare", "banks", "miss", "once", "second", "beam"}


def _bar(c: Canvas, y: int = 504) -> None:
    c.box(0, y, 1280, 720 - y, DARK)
    c.line((0, y), (1280, y), LINE)
    c.line((55, 658), (1225, 658), LINE)


def _stage(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    d = a.dawn
    still = a.settings.reduced
    cue = d.cue
    line = DAWN_LINES[cue]
    speaker, text = line
    word = cue.split("_")[-1]
    mood = SMILE if word in SMILES else WORRIED if word in CONCERN else REST
    sample = a.audio.voices.get(line)
    t = d.elapsed
    # Stay on the listener for the admission, the count and the promise.
    reaction = {
        "kit_dawn_habit": "MARA",
        "mara_dawn_signed": "KIT",
        "kit_dawn_second": "MARA",
        "mara_dawn_twice": "KIT",
        "mara_dawn_sleep": "KIT",
        "sol_dawn_fresh": "KIT",
        "sol_dawn_coat": "KIT",
        "sol_dawn_coffee": "KIT",
    }.get(cue)
    close = reaction or (speaker if word in ("once", "first", "wake", "lesson", "cup") else "")
    if word in ("passenger", "race"):
        postcard.draw(c, d.drawing, t, still, x=900)
        actor(c, "KIT", 304, 65, 517, t, rest=SMILE, sample=sample, reduced=still)
    elif close:
        c.shade(82)
        if word == "sleep":
            mood = BLINK
        if cue in ("sol_dawn_coat", "sol_dawn_coffee"):
            mood = SMILE if still or t > 0.68 else REST
        if word in ("signed", "fresh"):
            mood = SMILE if still or t > 2.25 else REST
        if close == "KIT":
            x = 400
        else:
            x = 880
        actor(c, close, x, 3, 670, t, rest=mood, sample=None if reaction else sample, reduced=still)
        if cue == "mara_dawn_signed":
            postcard.draw(c, "letter", t, still, x=925)
    else:
        companion = (
            "SOL"
            if speaker == "SOL"
            or d.lines[0] == "sol_dawn_hair"
            or cue in ("kit_dawn_mail", "kit_dawn_glare")
            else "MARA"
        )
        for who, x in (("KIT", 247), (companion, 1033)):
            talking = speaker == who
            # Two-shot with a slow camera drift. Both actors keep their eyeline.
            drift = 0 if still else 5 * cos(0.55 * a.page_time)
            actor(
                c,
                who,
                x + drift,
                62 if who == "KIT" else 74,
                501,
                t,
                sample=sample if talking else None,
                rest=mood,
                reduced=still,
            )
    _bar(c)
    color = COLORS[speaker]
    c.box(55, 532, 4, 94, color)
    c.text(speaker, 81, 548, 22, color, "display", tracking=2)
    c.text(text, 81, 600, 27, WHITE, max_w=1115)
    end = c.key(ui.key("fire"), 55, 687, "Next")
    if d.beat:
        end = c.key(ui.key("left"), end, 687, "Previous")
    c.key(ui.key("focus"), end, 687, "Skip conversation")
    c.mono(f"{d.beat + 1:02}   /   {len(d.lines):02}", 1220, 687, DIM, 15, "right", 2)


def _deck(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    d = a.dawn
    _bar(c)
    for i, room in enumerate(ROOMS):
        x = 57 + i * 397
        current = d.room == room
        color = GOLD if current else DIM
        c.box(x, 532, 370, 3, color if current else LINE)
        c.mono(f"0{i + 1}", x, 569, color, 16)
        c.text(ROOM_NAMES[i].upper(), x + 44, 569, 23, WHITE if current else DIM, "display")
        if (room == "galley" and d.met_sol) or (room == "window" and d.drawing):
            c.diamond(x + 345, 569, 6, TEAL)
    prompt = {
        "galley": "Sol has something for you. The coffee’s still hot.",
        "window": "Nell and her grandfather saved a place for you.",
        "bridge": "Mara’s waiting. Help her bring in the morning mail.",
    }[d.room]
    c.text(prompt, 57, 620, 22)
    if d.room == "bridge":
        c.mono("LEAVES THE CABIN", 1219, 620, GOLD, 14, "right", 2)
    end = c.key(ui.key("left") + " / " + ui.key("right"), 57, 687, "Move through ferry")
    action = {"galley": "Talk to Sol", "window": "Sit with Nell", "bridge": "Join Mara"}[d.room]
    c.key(ui.key("fire"), end, 687, action)


def _ticket(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    d = a.dawn
    postcard.draw(c, d.drawing or "blank", d.elapsed, a.settings.reduced)
    _bar(c)
    c.mono("NELL   /   KESTREL PASSENGER", 56, 535, TEAL, 15, tracking=2)
    c.text("Sol’s niece slides you a crayon. Her granddad folds his paper to watch.", 56, 575, 23)
    for i, option in enumerate(("Race her fighter", "Be her passenger")):
        x = 56 + i * 438
        active = d.choice == i
        c.diamond(x + 9, 624, 7, GOLD if active else DIM, 0 if active else 2)
        c.text(option, x + 32, 624, 21, WHITE if active else DIM, "display")
    end = c.key(ui.key("left") + " / " + ui.key("right"), 56, 687, "Choose")
    end = c.key(ui.key("fire"), end, 687, "Draw together")
    c.key(ui.key("focus"), end, 687, "Back")


def _letter(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    d = a.dawn
    if d.drawing:
        postcard.draw(c, d.drawing, 2, True, x=355)
    postcard.draw(c, "letter", d.elapsed, a.settings.reduced, x=923 if d.drawing else 640)
    _bar(c)
    c.mono("AIRMAIL   /   LUMEN", 55, 540, GOLD, 15, tracking=2)
    c.text("Eighty-six names", 55, 581, 30, WHITE, "display")
    c.text(d.inscription, 55, 624, 21)
    c.key(ui.key("fire"), 55, 687, "Take your window seat")


def draw(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    d = a.dawn
    still = a.settings.reduced
    g = d.passage
    phase = d.phase
    docked = g.status == "won"
    daybreak.draw(
        c,
        d.room,
        a.page_time,
        reduced=still,
        alarm=d.room == "bridge" and phase != "deck",
        docked=docked,
        approach=g.approach,
    )
    label = ROOM_NAMES[ROOMS.index(d.room)].upper()
    if phase == "talk":
        _stage(ui)
        if d.lines == BOARDING:
            label = "THREE MONTHS AFTER LUMEN"
        elif d.lines == LETTER:
            label = "MAILBOAT DOCKED"
        elif d.cue in DEPARTURE:
            label = "ALL ABOARD"
    elif phase == "deck":
        _deck(ui)
    elif phase == "card":
        _ticket(ui)
    elif phase == "passage":
        label = "LANDING LIGHTS"
        if not still and a.settings.flashes:
            if g.echo_lamp:
                daybreak.lamp(c, -1, echo=True)
            if g.lamp:
                # A short relay stays on its bearing even if Kit moves the switch.
                side = 1 if g.holding else g.pulses - 2
                if g.shared:
                    side = 1 if g.replaying else -1
                daybreak.lamp(c, side)
        draw_passage(
            c, g, ui.key("fire"), ui.key("left"), ui.key("right"), still or not a.settings.flashes
        )
        c.box(0, 668, 1280, 52, DARK)
        c.mono(
            "MAILBOAT DOCKED" if docked else "GUIDE THE MAILBOAT INTO THE BAY", 55, 687, TEAL, 14
        )
    elif phase == "letter":
        _letter(ui)
    else:
        label = "UNDER WAY"
        actor(c, "KIT", 390, 87, 458, d.elapsed, rest=BLINK, reduced=still)
        _bar(c)
        c.mono("MARIGOLD   /   FIRST LIGHT", 55, 544, GOLD, 15, tracking=2)
        c.text("He slept the whole way.", 55, 587, 31, WHITE, "display")
        c.text("Never once looked out the window.", 55, 627, 22)
        c.key(
            ui.key("fire"),
            55,
            687,
            "Return to " + ("Campaign" if d.source == "campaign" else "title"),
        )
    c.box(0, 0, 1280, 62, DARK)
    c.stripes(54, 32, ORANGE)
    c.mono("THE DAWN RUN    /    " + label, 91, 32, WHITE, 15, tracking=2)
    c.key(ui.key("pause"), 1060, 32, "Pause")
    if d.paused or d.rearm:
        c.shade(200)
        title = "PAUSED" if d.paused else "LONG FLASH"
        c.text(title, 640, 312, 44, WHITE, "display", "center", 2)
        x = c.key(ui.key("fire"), 455, 395, "Resume" if d.paused else "Hold to resume the signal")
        if d.paused:
            c.key(ui.key("focus"), x, 395, "Leave the ferry")
