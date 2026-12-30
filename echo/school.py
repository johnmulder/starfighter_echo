"""Flight Academy menus and the annotated, two-pass instructor replay."""

from math import sin
from typing import TYPE_CHECKING

from .academy import FORMATIONS
from .campaign import DIFFICULTIES, MISSIONS, ROUTES
from .drills import LESSONS
from .graphics import DARK, DIM, GOLD, LINE, ORANGE, TEAL, WHITE, Canvas
from .reports import FEEDBACK, draw_report
from .sim import HZ, OPEN, SYNC, Pose
from .training import SAVE

if TYPE_CHECKING:
    from .ui import Interface

BRIEFS = (
    (
        "Find the cockpit diamond",
        "Steer into the marked lane, then hold focused fire.",
        "The training shield protects you from every hit.",
    ),
    (
        "Leave a wingman",
        "Fire at the left relay when it opens at 16 seconds.",
        "Rewind once your shots can hold it for half a second.",
    ),
    (
        "Take the other wing",
        "Let Echo 1 handle the left relay. You take the right.",
        "Hold both relays together for half a second.",
    ),
    (
        "Two flights, one pilot",
        "Watch the instructor record left and return on the right.",
        "Pause or scrub through the link and the final attack.",
    ),
    (
        "Rehearse any encounter",
        "Bring prepared echoes or record your own squadron.",
        "Unlimited retries. Campaign progress stays safe.",
    ),
    (
        "Observe a new pilot",
        "Start a fresh guest session or review a local report.",
        "Your pilot profile stays separate. Nothing is uploaded.",
    ),
    (
        "Return to the title",
        "Continue the campaign when you’re ready.",
        "You can revisit any completed lesson.",
    ),
)
TACTICS = (
    "Hold the opposite wing. Cross to center after the link.",
    "Stay central until the long light at 14 s. Then fly right.",
    "Fire down the middle as both wing recordings overlap.",
    "Fire center for 2 s, then go right. Let the hunter hit the node.",
    "Dodge the red shots. Take the right wing at 14 s.",
)


def _formation(ui: "Interface", slots: int, mission: int = 0) -> None:
    """Show the pilot and the formation that comes with this exercise."""
    a, c = ui.a, ui.c
    t = 0.0 if a.settings.reduced else a.page_time
    a.scene.background(t, mission=mission)
    c.shade(90)
    c.shade(164, DARK, 0, 0, 486, 720)
    c.shade(198, DARK, 486, 430, 794, 290)
    for i in range(slots):
        ui.cinema.dart(706 + 226 * i, 249 + sin(t + i) * 5, 0.38, 6 - i * 3, t, i + 1)
    ui.cinema.dart(
        (1068 if slots == 2 else 922) + 12 * sin(t * 0.75),
        305 if slots else 290,
        0.59 if slots else 0.65,
        4 + 2 * sin(t * 0.8),
        t,
    )
    c.line((79, 160), (1202, 160), LINE)


def _hub(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    i = a.selection
    lessons = a.settings.lessons
    _formation(ui, int(i in (1, 2, 3, 4)))
    c.heading("ECHO 07   /   TRAINING", "FLIGHT ACADEMY")
    c.mono(f"{len(lessons)} / 3   LESSONS COMPLETE", 1195, 104, TEAL, 15, "right")
    ui.menu(80, 209, 390, 61)
    for k in range(3):
        c.diamond(57, 209 + k * 61, 7, TEAL if k in lessons else DIM, 0 if k in lessons else 2)
    title, one, two = BRIEFS[i]
    if i == 2:
        source = "YOUR RECORDING" if a.academy.recording else "INSTRUCTOR ECHO"
    elif i == 5 and a.report:
        source = "GUEST SESSION"
        title, one, two = (
            "End playtest",
            "Keep the local report and restore the usual pilot profile.",
            "The guest’s campaign and settings will be cleared.",
        )
    elif i < 3:
        source = "LESSON COMPLETE" if i in lessons else "TRAINING SHIELD"
    else:
        source = ("INSTRUCTOR REPLAY", "ALL FIVE MISSIONS", "LOCAL ONLY", "CAMPAIGN")[i - 3]
        if i == 6 and a.academy.brief_mission is not None:
            title = "Return to the flight plan"
    c.stripes(534, 462, ORANGE)
    c.mono(source, 565, 462, TEAL, 14, tracking=2)
    c.text(title.upper(), 534, 504, 28, WHITE, "display", max_w=652)
    c.text(one, 534, 551, 21, WHITE, max_w=652)
    c.text(two, 534, 583, 19, DIM, max_w=652)
    ui.footer(True)


def _practice(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    academy = a.academy
    m = a.selection if a.selection < 5 else academy.encounter
    formation = academy.formation if m == 4 or academy.formation != 2 else 0
    slots = 0 if formation == 1 else 2 if m == 2 else 1
    _formation(ui, slots, m)
    c.heading("FLIGHT ACADEMY   /   UNLIMITED RETRIES", "PRACTICE SIMULATOR")
    ui.menu(80, 222, 390, 68)
    c.mono("CAMPAIGN SAVES UNCHANGED", 1195, 104, TEAL, 14, "right")
    c.mono("DIFFICULTY", 535, 466, DIM, 14)
    c.text(DIFFICULTIES[academy.difficulty].upper(), 535, 504, 26, WHITE, "display")
    c.mono("FORMATION", 800, 466, DIM, 14)
    desc = ("BOTH WINGS" if slots == 2 else "LEFT WING", "NO ECHOES", "LEFT WING")[formation]
    c.text(
        f"{FORMATIONS[formation].upper()}   /   {desc}", 800, 504, 21, TEAL, "display", max_w=408
    )
    tip = TACTICS[m]
    if not slots:
        tip = MISSIONS[m].steps[0][1]
    elif formation == 2:
        tip = "The echo withheld fire during scans. Fly right immediately."
    c.text(tip, 535, 555, 20, WHITE, max_w=660)
    c.text("Pause to reset this formation or change encounters.", 535, 587, 18, DIM)
    c.line((76, 631), (1205, 631), LINE)
    x = c.key(ui.key("up") + " / " + ui.key("down"), 79, 664, "Mission")
    x = c.key(ui.key("left") + " / " + ui.key("right"), x, 664, "Difficulty")
    x = c.key(ui.key("focus"), x, 664, "Formation")
    x = c.key(ui.key("fire"), x, 664, "Launch" if a.selection < 5 else "Select")
    c.key(ui.key("pause"), x, 664, "Back")


def _tag(c: Canvas, pose: Pose, label: str, echo: bool) -> None:
    x = pose.x - 86 if echo else pose.x + 86
    color = TEAL if echo else WHITE
    c.box(x - 44, pose.y - 13, 88, 26, DARK)
    c.line((x - 44, pose.y + 13), (x + 44, pose.y + 13), color, 2)
    c.mono(label, x, pose.y, color, 14, "center")


def _demo(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    demo = a.academy.demo
    assert demo
    g = demo.game
    a.scene.flight(g)
    if g.echoes and 0 < g.tick < SAVE:
        _tag(c, g.echoes[0].poses[g.tick - 1], "ECHO 1", True)
    _tag(c, g.pilot, "LIVE", False)
    c.box(0, 0, 1280, 78, DARK)
    c.stripes(31, 23, ORANGE)
    c.mono("02  /  LINK" if g.echoes else "01  /  RECORD", 62, 24, TEAL, 14)
    c.text(f"{g.tick / HZ:05.2f} s", 31, 53, 23, WHITE, "display")
    c.text(demo.caption, 238, 25, 20, WHITE, max_w=826)
    if g.inputs:
        current = g.inputs[-1]
        commands = []
        if current.dx:
            commands.append(ui.key("left" if current.dx < 0 else "right"))
        if current.fire:
            commands.append("AUTO FIRE" if a.settings.auto_fire else ui.key("fire"))
        if current.focus:
            commands.append(ui.key("focus"))
        if current.rewind:
            commands.append(ui.key("rewind"))
        c.mono("INSTRUCTOR    /    " + "  +  ".join(commands), 238, 55, TEAL, 14)
    if g.opened:
        status = "CLEARED" if g.outcome == "won" else "LINKED"
    elif g.tick < OPEN:
        status = "OPEN AT 16 s"
    else:
        status = f"LINK {100 * g.sync // SYNC}%" if g.echoes else "LEFT LIT"
    c.mono(status, 1245, 40, GOLD, 16, "right")
    c.box(0, 634, 1280, 86, DARK)
    c.box(48, 654, 1184, 3, LINE)
    w = 1184 / demo.duration
    c.box(48, 654, w * demo.tick, 3, TEAL)
    for t in demo.cues:
        c.box(48 + t * w, 648, 2, 14, GOLD)
    c.diamond(48 + w * demo.tick, 655, 6, WHITE)
    button = "Replay" if demo.tick == demo.duration else "Play" if demo.paused else "Pause"
    x = c.key(ui.key("fire"), 48, 689, button)
    x = c.key(ui.key("left") + " / " + ui.key("right"), x, 689, "Seek 2 s")
    x = c.key(ui.key("focus"), x, 689, "Next cue")
    x = c.key(ui.key("rewind"), x, 689, "Restart")
    x = c.key(ui.key("up"), x, 689, "Timeline")
    c.key(ui.key("pause"), x, 689, "Back")
    if x < 855:
        c.mono("PAUSED" if demo.paused else "INSTRUCTOR REPLAY", 1231, 689, TEAL, 14, "right")


def _result(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    drill = a.academy.drill
    g = a.game
    if drill:
        a.scene.flight(g)
    else:
        a.scene.aftermath(g, a.page_time)
    c.shade(215)
    if drill:
        if drill.guided:
            label = f"{ROUTES[g.mission].name.upper()}   /   GUIDED FLIGHT 0{drill.index}   /   TRAINING ONLY"
            success = "REHEARSAL COMPLETE" if g.outcome == "won" else "ECHO READY TO SAVE"
        else:
            label = f"LESSON 0{drill.index + 1}   /   {LESSONS[drill.index].upper()}"
            success = "LESSON COMPLETE"
        c.heading(label, success if drill.passed else "TRY AGAIN")
        message = drill.result
    else:
        c.heading(f"SIMULATOR   /   {MISSIONS[g.mission].name.upper()}", "PRACTICE CLEAR")
        message = "You cleared the encounter. Your campaign and best flights are unchanged."
    c.text(message, 87, 201, 24, WHITE, max_w=1090)
    ui.menu(80, 333, 410, 64)
    c.mono("FLIGHT TIME", 673, 328, TEAL, 15)
    c.text(f"{g.tick / HZ:.2f} s", 671, 393, 51, WHITE, "display")
    c.mono("ECHOES", 982, 328, TEAL, 15)
    c.text(str(len(g.echoes)), 980, 393, 51, WHITE, "display")
    c.line((673, 446), (1170, 446), LINE)
    c.mono(
        "LINKED" if g.opened else "RECORDING" if g.track.relay_windows else "TRAINING",
        673,
        475,
        GOLD,
        15,
    )
    ui.footer(True)
    if not drill:
        c.key(ui.key("rewind"), 928, 664, "Review flight")


def _playtests(ui: "Interface") -> None:
    a, c = ui.a, ui.c
    leaving = a.page == "leave_test"
    a.scene.background(a.page_time)
    c.shade(200)
    c.heading("FLIGHT ACADEMY   /   LOCAL ONLY", "END PLAYTEST?" if leaving else "PLAYTESTS")
    c.line((79, 160), (1202, 160), LINE)
    if leaving:
        c.text("End the session and restore the usual pilot profile?", 87, 210, 26)
        c.text(
            "The local report stays. Guest progress, replays and settings will be cleared.",
            87,
            254,
            21,
            DIM,
        )
        c.mono("OPTIONAL   /   WHAT WAS HARDEST?", 87, 318, TEAL, 16)
        c.text(FEEDBACK[a.academy.feedback], 87, 358, 23, WHITE, "display")
        c.key(ui.key("left") + " / " + ui.key("right"), 470, 358, "Change answer")
        c.text("Your answer is saved only when you finish.", 87, 578, 18, DIM)
    else:
        c.text(
            "Arcade is the default difficulty. Choose Launch sortie on the title screen.",
            87,
            207,
            26,
        )
        c.text("Start only with the pilot’s consent. The report stays on this device.", 87, 255, 21)
        c.text(
            "We record game version, system, training, assist use, flights, timing and results.",
            87,
            291,
            19,
            DIM,
        )
        c.text(
            "The final question is optional. No names or key presses go in the report.",
            87,
            324,
            19,
            DIM,
        )
        c.text(
            "Choose End playtest on the title screen to restore your usual profile.",
            87,
            357,
            19,
            DIM,
        )
        c.mono(f"{len(a.academy.paths)} LOCAL REPORTS", 1193, 106, TEAL, 14, "right")
    ui.menu(82, 437, 423, 60)
    ui.cinema.dart(922, 489, 0.65, 5, 0 if a.settings.reduced else a.page_time)
    ui.footer(True)


def draw(ui: "Interface") -> None:
    a = ui.a
    if a.page == "academy":
        _hub(ui)
    elif a.page == "practice":
        _practice(ui)
    elif a.page == "demo":
        _demo(ui)
    elif a.page == "reports":
        school = a.academy
        draw_report(ui, school.view, school.report_index + 1, len(school.paths))
    elif a.page in ("playtests", "leave_test"):
        _playtests(ui)
    else:
        _result(ui)
