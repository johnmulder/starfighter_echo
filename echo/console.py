"""The captain's forward view, power instruments and command menus."""

from math import ceil, cos
from typing import TYPE_CHECKING

from . import chair_view
from .chair import TITLE
from .cinema import art
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas
from .sim import BLACKOUT_PULSES, HZ, LIMIT
from .watch import CONTACT, DECISION, LAMP_START, SYSTEMS, TOLERANCE, WATCHES, Watch

if TYPE_CHECKING:
    from .ui import Interface

PANEL = (15, 33, 49)
MINT = (126, 241, 180)


def draw(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    g = a.chair.game
    board = a.page == "chair"
    index = a.selection if board else g.index
    t = 9 - 3 * cos(a.page_time / 3) if board else g.tick / HZ
    chair_view.draw(
        ui.cinema,
        index,
        t,
        lamp=g.lamp and not board,
        choice=-1 if board else g.choice,
        docked=g.docked and not board,
        safe=a.page == "watch_result" and bool(g.stars),
    )
    c.box(0, 0, 1280, 80, DARK)
    c.box(0, 354, 1280, 366, DARK)
    c.line((0, 354), (1280, 354), LINE)
    if board:
        _list(ui)
        return

    c.stripes(57, 40, ORANGE)
    c.mono(f"MARIGOLD   /   WATCH  0{index + 1}", 90, 24, TEAL, 14, tracking=2)
    c.text(g.spec.title.upper(), 88, 53, 27, WHITE, "display")
    aboard = "74 ABOARD   +   12 OUT" if index == 2 and not g.docked else "86 ABOARD"
    c.mono(aboard, 582, 40, WHITE, 17, "center")
    c.mono("SAFETY", 843, 40, DIM, 15)
    for i in range(3):
        c.box(922 + i * 34, 33, 28, 14, GOLD if i < 3 - g.missed else LINE)
    c.mono(f"{(LIMIT - g.tick) / HZ:05.2f} s", 1226, 40, WHITE, 27, "right")
    c.box(0, 78, 1280 * g.tick / LIMIT, 2, TEAL)
    if a.page == "watch":
        _live(ui, g)
    elif a.page == "assignment":
        _decision(ui, g)
    else:
        _summary(ui, g)


def _ratings(c: Canvas, x: int, y: int, rating: int) -> None:
    for n in range(3):
        c.diamond(x + n * 22, y, 7, GOLD if n < rating else LINE, 0 if n < rating else 2)


def _list(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    bests = a.chair.bests
    s = WATCHES[a.selection]
    c.img(art("mara"), 137, 247)
    c.box(60, 175, 4, 144, GOLD)
    c.stripes(57, 40, ORANGE)
    c.text(TITLE.upper(), 90, 40, 33, WHITE, "display")
    c.mono("MARA   /   CAPTAIN OF MARIGOLD", 890, 40, GOLD, 14, "right", 2)
    c.mono(f"{len(bests)} / 3   COMPLETE", 1212, 40, TEAL, 16, "right")
    c.mono("CHOOSE A WATCH", 82, 394, DIM, 14, tracking=2)
    ui.menu(78, 451, 328, 57)
    for i in range(len(WATCHES)):
        if i <= len(bests):
            _ratings(c, 432, 451 + 57 * i, bests[i] if i < len(bests) else 0)
        else:
            c.mono("LOCKED", 421, 451 + 57 * i, DIM, 14)
    if a.selection > len(bests):
        c.text(f"Finish {WATCHES[a.selection - 1].title} to take this watch.", 532, 489, 24)
    else:
        c.mono("60 SECONDS    /    BRIDGE ORDERS", 535, 394, TEAL, 14, tracking=2)
        c.text(s.objective, 534, 433, 24, WHITE, max_w=666)
        c.text(s.advice, 535, 469, 19, GOLD, max_w=670)
        x = c.key(ui.key("left") + " / " + ui.key("right"), 535, 518, "Route power")
        x = c.key(ui.key("fire"), x, 518, "Issue order")
        if a.selection == 1:
            c.key(ui.key("focus"), x, 518, "Bow lamp")
        c.text(
            "Keep every circuit above zero. Losing all three safety bars ends the watch.",
            535,
            560,
            17,
            DIM,
            max_w=673,
        )
        c.text(
            "Critical orders must succeed. You can retry as often as you like.", 535, 588, 17, DIM
        )
    ui.footer(True)


def _decision(ui: "Interface", g: Watch) -> None:
    c = ui.c
    c.mono("CAPTAIN’S DECISION    /    CLOCK HELD", 81, 389, GOLD, 15, tracking=2)
    c.text(g.spec.question, 79, 431, 25)
    ui.menu(77, 496, 414, 71)
    for i, path in enumerate(g.spec.paths):
        order = path.order
        y = 483 + i * 71
        color = WHITE if ui.a.selection == i else DIM
        c.text(f"{order.name}   /   {order.cost}% {SYSTEMS[order.circuit]}", 526, y, 21, color)
        extra = ""
        if g.index == 2:
            extra = "   •   Wider catch" if i == 0 else "   •   Narrower catch"
        c.text(
            f"Spare cell keeps {SYSTEMS[order.circuit]} from draining for 20 s.{extra}",
            526,
            y + 28,
            17,
            DIM,
        )
    _menu_footer(ui, "Watch list")


def _menu_footer(ui: "Interface", back: str) -> None:
    c = ui.c
    c.line((76, 631), (1205, 631), LINE)
    x = c.key(ui.key("up") + " / " + ui.key("down"), 79, 664, "Navigate")
    x = c.key(ui.key("fire"), x, 664, "Select")
    c.key(ui.key("pause"), x, 664, back)


def _summary(ui: "Interface", g: Watch) -> None:
    a, c = ui.a, ui.c
    paused = a.page == "watch_pause"
    if paused:
        title, detail = "WATCH PAUSED", g.spec.advice
    elif g.stars:
        title = ("GATE CLEAR", "RADIO RESTORED", "KESTREL DOCKED")[g.index]
        assert g.assignment
        detail = g.assignment.result
        _ratings(c, 431, 404, g.stars)
    else:
        title, detail = "WATCH LOST", g.hint
    c.text(title, 78, 404, 32, GOLD if g.stars else WHITE, "display")
    ui.menu(76, 474, 350, 53)
    if g.failure:
        c.text(g.failure, 508, 406, 23, ORANGE)
    else:
        c.mono(
            f"{g.completed} ORDERS   /   {g.missed} MISSED   /   {min(g.power) // HZ}% LOWEST RESERVE",
            508,
            406,
            TEAL,
            15,
        )
    c.text(detail, 508, 450, 21, max_w=685)
    if paused:
        c.text(
            "Leave power on a circuit to charge it. Switch before another runs dry.",
            508,
            495,
            18,
            DIM,
        )
        c.text(
            "Match the order’s circuit, then confirm with more than its cost.", 508, 525, 18, DIM
        )
    elif g.stars:
        c.text("Earn two stars with no misses. For three, also finish with", 508, 495, 18, DIM)
        c.text("at least 35% on every circuit.", 508, 524, 18, DIM)
        if line := a.chair.transmission():
            c.mono(line[0], 508, 582, TEAL if line[0] == "SOL" else GOLD, 15)
            c.text(line[1], 577, 582, 20, WHITE, max_w=620)
    _menu_footer(ui, "Resume" if paused else "Watch list")


def _live(ui: "Interface", g: Watch) -> None:
    c = ui.c
    jammed = g.index == 1 and 4 * HZ <= g.tick < CONTACT
    c.mono(
        "RADIO JAMMED" if jammed else "RADIO OPEN", 1224, 383, GOLD if jammed else DIM, 14, "right"
    )
    line = ui.a.chair.transmission()
    if line:
        sol = line[0] == "SOL"
        c.mono("SOL  /  ENGINEER" if sol else "MARA  /  CAPT", 56, 383, TEAL if sol else GOLD, 14)
        c.text(line[1].replace("\n", " "), 237, 383, 20, WHITE, max_w=824)
    else:
        c.mono("OBJECTIVE", 56, 383, DIM, 14, tracking=2)
        c.text(g.spec.objective, 237, 383, 20, WHITE)
    c.line((54, 410), (1226, 410), LINE)
    if g.signal:
        _lamp(ui, g)
    else:
        _orders(ui, g)
    for i, name in enumerate(SYSTEMS):
        x: float = 55 + 396 * i
        selected = g.selected == i
        pct = g.level(i)
        low = pct < 20
        color = ORANGE if low else TEAL if selected else DIM
        c.box(x, 519, 378, 107, PANEL)
        c.box(x, 519, 378, 107, color if selected or low else LINE, 2 if selected else 1)
        if selected:
            c.box(x, 519, 6, 107, TEAL)
        c.text(name.upper(), x + 19, 545, 19, WHITE if selected else DIM, "display")
        c.mono(f"{pct}%" if pct else "<1%", x + 359, 545, color, 20, "right")
        for j in range(34):
            c.box(x + 20 + 10 * j, 568, 8, 16, color if pct * 34 >= (j + 1) * 100 else LINE)
        standby = g.assignment and g.assignment.order.circuit == i and g.tick < 48 * HZ
        mode = (
            "CHARGING"
            if selected
            else "SPARE CELL"
            if standby
            else "LOW POWER"
            if low
            else "DRAINING"
        )
        c.mono(mode, x + 20, 604, color, 13, tracking=2)
        if g.active and g.active.circuit == i:
            c.mono("ORDER", x + 358, 604, GOLD, 14, "right", 2)
    x = c.key(ui.key("left") + " / " + ui.key("right"), 55, 671, "Route power")
    x = c.key(ui.key("fire"), x, 671, "Issue order")
    if g.index == 1:
        x = c.key(ui.key("focus"), x, 671, "Bow lamp")
    c.key(ui.key("pause"), x, 671, "Pause")
    if g.until > g.tick:
        c.text(g.feedback, 1225, 671, 19, GOLD, align="right")


def _orders(ui: "Interface", g: Watch) -> None:
    c = ui.c
    order = g.next_order
    if not g.active:
        if g.index == 1 and g.tick < LAMP_START and order and order.start >= 17:
            label, start = "Bow lamp   /   Tap, tap, hold", LAMP_START
        elif order and g.tick < DECISION < order.start * HZ:
            label, start = "Talk to Sol", DECISION
        elif order:
            label, start = order.name + "   /   " + SYSTEMS[order.circuit], order.start * HZ
        else:
            label, start = "Clear the crossing", LIMIT
        c.mono("NEXT IN  %.1f s" % ((start - g.tick) / HZ), 55, 440, DIM, 15)
        c.text(label, 55, 477, 25, WHITE)
        c.text("Top up low circuits while you wait.", 1224, 467, 19, DIM, align="right")
        return
    assert order
    selected = g.selected == order.circuit
    ready = selected and g.level(g.selected) > order.cost
    cue = "CRITICAL" if order.critical else "ORDER"
    c.mono(
        f"{cue}    /    {SYSTEMS[order.circuit].upper()}    /    COST  {order.cost}%",
        55,
        440,
        GOLD,
        15,
    )
    c.text(order.name, 55, 477, 25, WHITE)
    if order.align:
        _scope(c, g)
    if not selected:
        command = "Select " + SYSTEMS[order.circuit]
    elif not ready:
        command = "Charging…"
    elif order.align and abs(g.marker) > g.width:
        command = "Wait for center"
    else:
        command = ui.key("fire") + "   Confirm"
    c.text(command, 1052, 468, 20, TEAL if ready else GOLD, "display", "right", max_w=234)
    remaining = (order.end * HZ - g.tick) / HZ
    c.mono(f"{remaining:.1f} s", 1224, 466, ORANGE if remaining < 2 else WHITE, 26, "right")
    c.box(55, 504, 1170 * remaining / (order.end - order.start), 3, GOLD)


def _scope(c: Canvas, g: Watch) -> None:
    c.line((491, 463), (785, 463), DIM, 2)
    for side in (-1, 1):
        x = 638 + side * 140 * g.width
        c.line((x, 448), (x, 478), TEAL, 3)
        c.line((x, 448), (x - side * 8, 448), TEAL, 3)
        c.line((x, 478), (x - side * 8, 478), TEAL, 3)
    c.diamond(638 + 140 * g.marker, 463, 10, MINT if abs(g.marker) <= g.width else GOLD)


def _lamp(ui: "Interface", g: Watch) -> None:
    c = ui.c
    if ui.a.chair.rearm:
        label = "Hold to resume"
    elif g.pulses == 3:
        label = "Signal sent"
    elif g.holding:
        label = "Keep holding"
    else:
        at = BLACKOUT_PULSES[g.pulses][0]
        action = "Hold" if g.pulses == 2 else "Tap"
        wait = (max(at - TOLERANCE, g.lit_until) - g.tick) * 3 / HZ
        label = action + (" now" if wait <= 0 else f" in {ceil(wait * 10) / 10:.1f} s")
    c.mono("BOW LAMP   /   SLOW TIME", 55, 440, GOLD, 15)
    c.text(ui.key("focus") + "   " + label, 55, 477, 25, WHITE, "display", max_w=424)

    def pos(t: int) -> float:
        return 522 + 690 * (t - LAMP_START) / (CONTACT - LAMP_START)

    c.line((522, 475), (1212, 475), LINE, 2)
    for i, (tick, duration) in enumerate(BLACKOUT_PULSES):
        done = g.pulses > i
        x = pos(tick - TOLERANCE)
        end = pos(tick + TOLERANCE)
        c.box(x, 462, end - x, 26, MINT if done else TEAL if i == g.pulses else LINE)
        if i == 2:
            c.box(end, 469, pos(tick + duration) - end, 12, MINT if done else DIM)
        c.mono("HOLD" if i == 2 else "TAP", pos(tick), 439, WHITE, 14, "center")
    c.line((pos(g.tick), 454), (pos(g.tick), 496), GOLD, 4)
