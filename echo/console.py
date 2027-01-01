"""The captain's forward view, power instruments and command menus."""

from math import ceil, cos
from typing import TYPE_CHECKING

from . import chair_view, watch_finale
from .campaign import DIFFICULTIES
from .chair import TITLE
from .cinema import art
from .convoy import Convoy
from .dialogue import SCRIPT
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas
from .sim import BLACKOUT_PULSES, HUNTER_WINDUP, HZ, LIMIT, Game
from .watch import (
    CONTACT,
    DECISION,
    FRACTURE,
    LAMP_START,
    LAST_LIGHT,
    LOCKS,
    SYSTEMS,
    TOLERANCE,
    WARNING,
    WATCHES,
    Watch,
    standard_fracture,
    standard_light,
)

if TYPE_CHECKING:
    from .ui import Interface

PANEL = (15, 33, 49)
MINT = (126, 241, 180)
BRANCH = {"keep": "SHARE", "burn": "DESTROY", "": "STANDARD"}


def draw(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    g = a.chair.game
    board = a.page == "chair"
    index = a.selection if board else g.index
    t = 9 - 3 * cos(a.page_time / 3) if board else g.tick / HZ
    recording = a.chair.recording(index) if board and index <= len(a.chair.bests) else None
    saved = recording[0] if recording else None
    safe = a.page == "watch_result" and bool(g.stars)
    if saved and index not in a.chair.standard:
        watch_finale.draw(ui.cinema, saved, -1, t, None, 0, None)
    elif board and index in (FRACTURE, LAST_LIGHT):
        if index <= len(a.chair.bests):
            sample = standard_light() if index == LAST_LIGHT else standard_fracture()
            watch_finale.draw(ui.cinema, sample, -1, t, None, 0, None)
        else:
            ui.cinema.background(0)
    elif safe and g.flight:
        stem, elapsed = a.chair.result_line()
        line = SCRIPT[stem] if stem else None
        ending, scene_time = a.chair.result_scene()
        watch_finale.draw(
            ui.cinema,
            g.flight,
            g.choice,
            scene_time,
            line[0] if line else None,
            elapsed,
            a.audio.voices.get(line) if line else None,
            nine=g.nine,
            ending=ending,
        )
    else:
        chair_view.draw(
            ui.cinema,
            index,
            t,
            lamp=g.lamp and not board,
            choice=-1 if board else g.choice,
            docked=g.docked and not board,
            safe=safe,
            flight=a.chair.cursor.game if a.chair.cursor and not board else None,
            plotted=g.answered_at,
            guarded=g.guarded and not board,
        )
    c.box(0, 0, 1280, 80, DARK)
    c.box(0, 354, 1280, 366, DARK)
    c.line((0, 354), (1280, 354), LINE)
    if board:
        _list(ui, saved, bool(recording and recording[1]))
        return

    c.stripes(57, 40, ORANGE)
    source = "YOUR FLIGHT" if g.recorded else "MARIGOLD"
    if g.ending:
        source = ("YOUR FLIGHT" if g.recorded else "SAMPLE") + "  /  " + BRANCH[g.ending]
    c.mono(f"{source}   /   WATCH  0{index + 1}", 90, 24, TEAL, 14, tracking=2)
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


def _list(ui: "Interface", saved: Game | None, nine: bool) -> None:
    a, c = ui.a, ui.c
    bests = a.chair.bests
    s = WATCHES[a.selection]
    c.img(art("mara"), 137, 247)
    c.box(60, 175, 4, 144, GOLD)
    c.stripes(57, 40, ORANGE)
    c.text(TITLE.upper(), 90, 40, 33, WHITE, "display")
    fracture = a.selection == FRACTURE
    last = a.selection == LAST_LIGHT
    caption = "FLASHBACK   /   BEFORE YOU ASK" if fracture else "MARA   /   CAPTAIN OF MARIGOLD"
    if last:
        caption = "THE WEIGHT OF MEMORY"
    c.mono(caption, 890, 40, GOLD, 14, "right", 2)
    c.mono(f"{len(bests)} / {len(WATCHES)}   COMPLETE", 1212, 40, TEAL, 16, "right")
    c.mono("CHOOSE A WATCH", 82, 394, DIM, 14, tracking=2)
    ui.menu(78, 429, 328, 44)
    for i in range(len(WATCHES)):
        if i <= len(bests):
            _ratings(c, 432, 429 + 44 * i, bests[i] if i < len(bests) else 0)
        else:
            c.mono("LOCKED", 421, 429 + 44 * i, DIM, 14)
    if a.selection > len(bests):
        c.text(f"Finish {WATCHES[a.selection - 1].title} to take this watch.", 532, 489, 24)
    else:
        linked = saved and a.selection not in a.chair.standard
        if last and a.progress.endings:
            x = c.key(ui.key("left") + " / " + ui.key("right"), 535, 394, "Switch")
            c.mono(BRANCH[a.chair.branch], x, 394, TEAL, 15, tracking=2)
            if saved:
                take = f"YOUR FLIGHT   /   {saved.tick / HZ:.2f} s"
            else:
                take = "SAMPLE FLIGHT" if a.chair.branch else "60 SECONDS"
            c.mono(take, 1207, 394, WHITE, 15, "right")
        elif saved:
            x = c.key(ui.key("left") + " / " + ui.key("right"), 535, 394, "Switch")
            source = "YOUR FLIGHT" if linked else "STANDARD"
            c.mono(source, x, 394, TEAL, 15, tracking=2)
            if linked:
                take = f"{DIFFICULTIES[saved.difficulty].upper()}   /   {saved.tick / HZ:.2f} s"
                c.mono(take, 1207, 394, WHITE, 15, "right")
        else:
            c.mono("STANDARD    /    60 SECONDS", 535, 394, TEAL, 14, tracking=2)
        c.text(s.objective, 534, 433, 24, WHITE, max_w=666)
        advice = s.advice
        if linked and not fracture and not last:
            advice = (
                "When the armor opens, flash the lamp to mark the gap.",
                "Tap twice. Hold the third light through your recorded crossing.",
                "Warn the deck before impact, or flash thanks on a clean escort.",
            )[a.selection]
        c.text(advice, 535, 469, 19, GOLD, max_w=670)
        x = c.key(ui.key("left") + " / " + ui.key("right"), 535, 518, "Route power")
        x = c.key(ui.key("fire"), x, 518, "Issue order")
        if fracture:
            c.key(ui.key("focus"), x, 518, "Plot strike")
        elif last:
            c.key(ui.key("focus"), x, 518, "Shutters")
        elif a.selection == 1 or linked:
            c.key(ui.key("focus"), x, 518, "Bow lamp" if a.selection == 1 else "Signal")
        c.text(
            "Keep every circuit above zero. Losing all three safety bars ends the watch.",
            535,
            560,
            17,
            DIM,
            max_w=673,
        )
        route = ("Split Gate", "Blackout", "The Convoy", "Fracture", "Last Light")[a.selection]
        detail = f"Clear {route} in the campaign to signal your own flight."
        if fracture:
            if not a.progress.answered:
                detail = (
                    "In campaign Fracture, let Mara finish her question and retry to unlock Nine."
                )
            elif not a.settings.story:
                detail = "Turn on Story scenes to hear the crew."
            elif linked and not nine:
                detail = "This recording doesn’t include Nine. Switch to Standard to revisit it."
            else:
                detail = "Opens with Nine. A retry takes you straight back to the bridge."
        elif last:
            if not a.chair.branch:
                detail = "Standard ends before Kit decides. Finish Last Light in Campaign for more."
            elif not saved:
                detail = "Recording unavailable. Fly a sample battle with your chosen ending."
            elif saved.silent_copy:
                detail = "Your echoes stayed quiet during scans. No shutter orders needed."
            else:
                detail = "One tap guards the whole scan. A missed warning ends this watch."
        elif saved:
            detail = (
                "Kit’s flight stays intact. The bow lamp is required in Blackout."
                if linked
                else "Standard watches use a scripted flight. Switch to fly with your recording."
            )
        c.text(detail, 535, 588, 17, DIM, max_w=673)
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
        title = ("GATE CLEAR", "RADIO RESTORED", "KESTREL DOCKED", "COURSE CLEAR", "CABIN SAFE")[
            g.index
        ]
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
        if g.flight:
            if g.index == FRACTURE:
                assert g.answered_at is not None
                detail = (
                    f"Strike plotted at {g.answered_at / HZ:.2f} s   /   {g.course.title()} course"
                )
            elif g.index == LAST_LIGHT:
                detail = (
                    f"Scans shielded   {g.blocked}   /   Quiet   {len(g.scans) - g.blocked}"
                    if g.blocked
                    else "Quiet crossing   /   No reflected fire"
                )
            elif g.response:
                if g.answered_at is not None:
                    detail = f"{g.response.reply} at {g.answered_at / HZ:.2f} s"
                else:
                    detail = f"Optional signal missed   /   {g.response.prompt}"
            else:
                assert g.crossing is not None
                detail = f"Kit crossed in your light at {g.crossing / HZ:.2f} s"
            c.text(detail, 508, 497, 19, TEAL)
        else:
            c.text("Earn two stars with no misses. For three, also finish with", 508, 495, 18, DIM)
            c.text("at least 35% on every circuit.", 508, 524, 18, DIM)
        if line := a.chair.transmission():
            if g.index in (FRACTURE, LAST_LIGHT):
                channel = "KIT" if a.chair.result_scene()[0] else "BRIDGE"
                c.mono(f"PRIVATE   /   {channel}", 508, 547, DIM, 13, tracking=2)
            c.mono(line[0], 508, 582, TEAL if line[0] == "SOL" else GOLD, 15)
            c.text(line[1], 577, 582, 20, WHITE, max_w=620)
    _menu_footer(ui, "Resume" if paused else "Watch list")


def _live(ui: "Interface", g: Watch) -> None:
    c = ui.c
    jammed = g.jammed
    if g.flight:
        _recorder(ui, g, g.flight)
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
        objective = g.spec.objective
        if g.index == FRACTURE and g.answered:
            objective = "Strike plotted. Keep the ferry clear and bring Kit home."
        if g.index == LAST_LIGHT and g.flight and g.tick >= g.flight.tick:
            objective = "Beacon down. Bring Marigold through the debris."
        c.text(objective, 237, 383, 20, WHITE)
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
    elif g.index == FRACTURE:
        x = c.key(ui.key("focus"), x, 671, "Plot strike")
    elif g.index == LAST_LIGHT:
        x = c.key(ui.key("focus"), x, 671, "Shutters")
    elif g.response:
        x = c.key(ui.key("focus"), x, 671, "Signal")
    c.key(ui.key("pause"), x, 671, "Pause")
    if g.until > g.tick:
        c.text(g.feedback, 1225, 671, 19, GOLD, align="right")


def _recorder(ui: "Interface", g: Watch, flight: Game) -> None:
    """Keep timed actions next to the ship, clear of orders and captions."""
    c = ui.c
    color = TEAL
    cue = g.response
    if g.index == LAST_LIGHT and g.tick < flight.tick:
        scan = g.scan
        if scan and scan.first_shot and not g.guarded:
            remaining = scan.first_shot - g.tick
            c.shade(245, (75, 18, 24), 200, 85, 390, 36)
            c.box(200, 85, 5, 36, ORANGE)
            c.text(ui.key("focus") + "   CLOSE SHUTTERS", 216, 103, 18, WHITE, "mono", max_w=261)
            c.mono(f"{ceil(remaining * 10 / HZ) / 10:.1f} s", 573, 103, WHITE, 17, "right")
            c.box(200, 121, 390 * remaining / WARNING, 4, ORANGE)
            return
        if scan:
            label = "CABIN SHIELDED" if g.guarded else "QUIET SCAN"
        else:
            upcoming = next((s for s in g.scans if s.start > g.tick), None)
            label = f"SCAN IN {(upcoming.start - g.tick) / HZ:.1f} s" if upcoming else "SCANS CLEAR"
        c.shade(235, DARK, 200, 85, 264, 34)
        c.box(200, 85, 4, 34, MINT)
        c.mono(label, 216, 102, MINT, 17)
        return
    if (at := g.next_lock) is not None:
        attempt = LOCKS.index(at) + 1
        charging = g.tick >= at
        color = GOLD if charging else WHITE
        label = (
            ui.key("focus") + "   PLOT NOW"
            if charging
            else f"RING IN {ceil((at - g.tick) * 10 / HZ) / 10:.1f} s"
        )
        c.shade(235, DARK, 200, 85, 332, 34)
        c.box(200, 85, 4, 34, color)
        c.text(label, 216, 102, 17, color, "mono", tracking=1, max_w=207)
        c.mono(f"{attempt} / 3", 513, 102, color, 16, "right", 2)
        if charging:
            c.box(200, 119, 332 * (at + HUNTER_WINDUP - g.tick) / HUNTER_WINDUP, 3, GOLD)
        return
    if cue and cue.start - 2 * HZ <= g.tick < cue.end + HZ:
        if g.answered:
            label = cue.reply
        elif g.can_respond:
            label = ui.key("focus") + "   " + cue.prompt
            color = GOLD
        elif g.tick < cue.start:
            label = f"Signal in {(cue.start - g.tick) / HZ:.1f} s"
        else:
            label, color = "No signal sent", DIM
    elif isinstance(flight, Convoy):
        assert ui.a.chair.cursor
        live = ui.a.chair.cursor.game
        assert isinstance(live, Convoy)
        label = "Catch armed" if not g.next_order else f"Hull   {live.hull} / {live.max_hull}"
    elif g.tick >= flight.tick:
        label = f"Clear   {flight.tick / HZ:.2f} s"
    elif g.index == FRACTURE:
        label = f"Plot   /   {g.course}"
    elif g.crossing and g.tick >= g.crossing:
        label = "Kit crossed" if g.jammed else "Contact restored"
    else:
        label = f"Echo 07   /   {g.tick / HZ:05.2f} s"
    c.shade(224, DARK, 200, 85, 260, 30)
    c.box(200, 85, 4, 30, color)
    c.text(label.upper(), 216, 100, 15, color, "mono", tracking=1, max_w=234)
    if cue and g.can_respond:
        c.box(200, 115, 260 * (cue.end - g.tick) / (cue.end - cue.start), 3, GOLD)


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
            label = (
                "Catch armed   /   Await docking"
                if g.flight and g.index == 2
                else "Clear the crossing"
            )
            start = LIMIT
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
    for i, (tick, _) in enumerate(BLACKOUT_PULSES):
        done = g.pulses > i
        x = pos(tick - TOLERANCE)
        end = pos(g.last_press if i == 2 else tick + TOLERANCE)
        c.box(x, 462, end - x, 26, MINT if done else TEAL if i == g.pulses else LINE)
        if i == 2:
            c.box(end, 469, pos(g.hold_end) - end, 12, MINT if done else DIM)
            if g.crossing is not None:
                x = pos(g.crossing)
                c.diamond(x, 475, 7, DARK)
                c.diamond(x, 475, 5, WHITE)
                c.mono("KIT", x, 498, WHITE, 13, "center")
        c.mono("HOLD" if i == 2 else "TAP", pos(tick), 439, WHITE, 14, "center")
    c.line((pos(g.tick), 454), (pos(g.tick), 490), GOLD, 4)
