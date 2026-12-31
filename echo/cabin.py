"""Blackout, looking out from the row behind the passengers."""

from math import cos, sin
from typing import TYPE_CHECKING

from .fleet import ease
from .graphics import DARK, GOLD, LINE, WHITE, Canvas, Color, Point, tint
from .skies import sky

if TYPE_CHECKING:
    from .cinema import Cinema


INK = (5, 10, 20)
SLATE = (21, 35, 53)
ICE = (100, 177, 191)
AMBER = (255, 138, 53)


def _mix(a: Color, b: Color, f: float) -> Color:
    return (
        round(a[0] + f * (b[0] - a[0])),
        round(a[1] + f * (b[1] - a[1])),
        round(a[2] + f * (b[2] - a[2])),
    )


def _windows(c: Canvas, power: float) -> None:
    """Three pressure windows, with a recessed strip light above each pane."""
    c.box(0, 0, 1280, 129, DARK)
    c.box(0, 444, 1280, 276, INK)
    c.box(0, 429, 1280, 15, SLATE)
    c.box(0, 451, 1280, 3, LINE)
    edge = _mix((41, 64, 88), (146, 173, 181), power)
    for x in (98, 640, 1182):
        c.box(x - 268, 68, 536, 51, _mix(SLATE, (81, 96, 106), power))
        for y, sign in ((129, 1), (429, -1)):
            c.box(x - 208, y - sign * 3, 416, 3, edge)
            for d in (-1, 1):
                a, b = x + d * 205, x + d * 243
                c.poly([(a, y), (b, y + sign * 38), (b, y)], DARK)
                c.line((a, y), (b, y + sign * 38), edge, 3)
                c.line((a + 15 * d, y), (b, y + sign * 23), LINE)
        for d in (-1, 1):
            u = x + d * 243
            c.line((u, 118), (u, 437), INK, 5)
            c.line((u, 166), (u, 392), ICE, 1)
            c.line((u + d * 13, 57), (u + d * 13, 449), SLATE, 22)
            c.line((u + d * 7, 66), (u + d * 7, 422), edge, 2)
            c.line((u + d * 26, 58), (u + d * 26, 450), INK, 7)
            for y in (101, 150, 194, 360, 404):
                c.disc(u + d * 16, y, 4, INK)
                c.disc(u + d * 16, y - 1, 2, edge)
            c.box(u + d * 16 - 7, 238, 14, 77, INK)
            for i in range(4):
                c.box(u + d * 16 - 3, 246 + i * 17, 6, 9, LINE)
            for i in range(7):
                v = x + d * (171 + i * 8)
                c.line((v, 89), (v - d * 4, 100), DARK, 4)
        c.box(x - 154, 79, 308, 29, INK)
        c.box(x - 144, 85, 288, 14, _mix(LINE, WHITE, power))
        c.box(x - 131, 103, 262, 2, edge)
        for u in (-96, 0, 96):
            c.glow(x + u, 99, 123, tint((84, 109, 123), round(8 * power) / 8))
        for u in (-120, 120):
            c.box(x + u, 83, 5, 17, SLATE)


def _passenger(
    c: Canvas, x: float, y: float, scale: float, side: int, time: float, power: float, bloom: float
) -> None:
    """The child in the middle goes first. Each neighbour looks up and follows."""
    child = side == 0
    face = -1 if side > 0 else 1
    lift = ease(time / 1.12)
    light = ease((time - 0.16) / 0.28)
    look = ease((time + 0.22) / 1.2)
    reflected = light * (0.5 + 0.5 * lift)
    rim = _mix(_mix(ICE, WHITE, power), (255, 196, 108), reflected)
    skin = _mix(_mix((48, 44, 58), (113, 85, 81), power), (128, 68, 50), reflected)
    cheek = _mix(_mix((87, 103, 116), (186, 150, 129), power), (235, 142, 79), reflected)
    coat = _mix((25, 38, 58), (49, 77, 94), power)
    band = _mix((143, 76, 53) if child else (54, 101, 117), AMBER, 0.33 * light)

    def p(u: float, v: float) -> Point:
        return x + u * face * scale, y + v * scale

    def fill(color: Color, *points: Point) -> None:
        c.poly([p(*pt) for pt in points], color)

    def dot(u: float, v: float, r: float, color: Color) -> None:
        c.disc(*p(u, v), r * scale, color)

    # Pivot at the nape, keeping the chin clear of the collar.
    angle = 0.09 - look * (0.45 if child else 0.31)
    co, si = cos(angle), sin(angle)

    def h(u: float, v: float) -> Point:
        return u * co - (v - 54) * si, 54 + u * si + (v - 54) * co

    def head(color: Color, *points: Point) -> None:
        fill(color, *(h(*pt) for pt in points))

    fill(skin, (-37, 11), (13, 28), (22, 92), (-52, 96))
    head(
        skin,
        (-39, -16),
        (-14, -42),
        (27, -44),
        (43, -30),
        (47, -10),
        (45, -4),
        (55, 10),
        (48, 13),
        (49, 21),
        (45, 23),
        (47, 27),
        (43, 37),
        (37, 40),
        (14, 40),
        (-8, 59),
        (-40, 41),
    )
    head(
        cheek,
        (42, -31),
        (47, -10),
        (45, -4),
        (55, 10),
        (47, 9),
        (40, 4),
        (24, 11),
        (40, 22),
        (46, 27),
        (44, 36),
        (37, 40),
        (35, 30),
        (11, 12),
        (23, -32),
    )
    head(rim, (32, -41), (44, -29), (48, -10), (44, -10), (41, -25))
    head(rim, (44, -4), (56, 10), (49, 10))
    head(rim, (45, 27), (44, 38), (39, 40))
    head(INK, (21, -16), (37, -18 - look), (45, -15), (36, -15))
    head(INK, (25, -4), (34, -10), (44, -9), (41, -7), (40, -2), (35, -1))
    head(rim, (29, -5), (35, -8), (34, -3))
    dot(*h(39, -4 - 2 * look), 1.2, WHITE)
    head(INK, (34, 22 - 4 * lift), (41, 20), (49, 19), (46, 22), (39, 22))
    # A silver crop, unruly fringe and pinned curls give each profile its own silhouette.
    hair = _mix((42, 61, 78) if side < 0 else (18, 21, 35), (81, 86, 99), 0.45 * power)
    if side > 0:
        dot(*h(-53, -39), 28, rim)
        dot(*h(-55, -38), 28, INK)
        for dx, dy in ((-74, -29), (-59, -51), (-41, -47)):
            dot(*h(dx, dy), 13, hair)
        head(band, (-64, -19), (-34, -51), (-30, -44), (-60, -14))
    head(
        rim,
        (-61, -14),
        (-54, -36),
        (-37, -54),
        (-19, -62),
        (5, -63),
        (29, -54),
        (42, -42),
        (43, -28),
        (15, -36),
    )
    head(
        hair,
        (-61, -15),
        (-50, -38),
        (-30, -54),
        (-8, -61),
        (15, -57),
        (35, -47),
        (43, -31),
        (34, -34),
        (18, -25),
        (15, -6),
        (18, 14),
        (6, 9),
        (-12, 29),
        (-38, 49),
        (-54, 25),
    )
    head(INK, (-61, -16), (-43, 2), (-16, -7), (7, -27), (-4, 16), (-34, 47), (-44, 49), (-58, 25))
    head(INK, (-45, -21), (-18, -34), (7, -46), (-27, -26))
    if child:
        head(
            hair,
            (-52, -27),
            (-51, -55),
            (-39, -46),
            (-19, -69),
            (-16, -54),
            (10, -66),
            (6, -55),
            (30, -52),
            (52, -27),
            (33, -32),
            (41, -18),
            (25, -26),
            (19, -8),
            (8, -20),
            (-32, -18),
        )
        head(rim, (9, -57), (31, -53), (52, -27), (32, -45))
    if side < 0:
        head(LINE, (-55, -21), (-28, -50), (0, -54), (-28, -41))
        head(INK, (1, -1), (51, -13), (50, 4), (37, 6), (30, -4), (1, 2))
        head(LINE, (33, -7), (49, -11), (48, 2), (37, 3))
        head(rim, (39, -8), (49, -11), (48, 2))
        head(hair, (8, 20), (30, 33), (42, 31), (46, 24), (45, 42), (41, 49), (22, 44))
        head(LINE, (25, 34), (38, 39), (44, 33), (41, 44))
    head(skin, (-9, 3), (-5, -3), (5, -3), (10, 4), (5, 17), (-1, 19), (-7, 11))
    head(INK, (-6, 5), (-4, 0), (2, 1), (5, 8), (2, 8), (0, 14))
    head(cheek, (0, -3), (6, -1), (9, 11), (10, 4), (7, -3))

    # Coat and folded hood.
    fill(INK, (-117, 230), (-106, 113), (-54, 67), (26, 66), (70, 89), (82, 230))
    fill(coat, (-108, 139), (-93, 104), (-63, 76), (22, 69), (51, 86), (3, 101), (-56, 112))
    fill(rim, (-77, 49), (-30, 56), (15, 50), (31, 55), (42, 79), (-69, 96))
    fill(band, (-73, 51), (-28, 60), (18, 52), (30, 59), (45, 87), (1, 77), (-62, 92), (-84, 79))
    fill(INK, (-88, 63), (-47, 78), (6, 69), (-56, 103), (-83, 92))

    # Each sleeve rotates with its joint. The lamp stays upright throughout the reach.
    def sleeve(start: Point, theta: float, width: int) -> Point:
        def at(d: float, w: float) -> Point:
            u, v = start
            return u + d * cos(theta) - w * sin(theta), v + d * sin(theta) + w * cos(theta)

        dot(*start, width, coat)
        fill(coat, at(0, -width), at(96, -width + 6), at(96, width - 5), at(0, width))
        fill(INK, at(-12, width), at(56, 3), at(36, width - 3), at(91, 9), at(96, width - 5))
        fill(LINE, at(-11, -width + 7), at(20, -width + 3), at(52, -width + 11), at(5, -width + 10))
        for d, thickness in ((60, 3), (66, 9)):
            fill(
                band,
                at(d, -width + 5),
                at(d + thickness, -width + 5),
                at(d + thickness + 4, width - 5),
                at(d + 4, width - 5),
            )
        fill(rim, at(-4, -width), at(96, -width + 6), at(11, 3 - width))
        return at(96, 0)

    elbow = sleeve((51, 104), 1.36 - lift * (1.86 if child else 1.56 if side < 0 else 1.26), 33)
    a = -0.58 - lift * (1.01 if child else 1.4)
    wrist = sleeve(elbow, a, 24)
    u, v = wrist
    dot(u, v, 20, band)
    dot(u, v - 4, 16, skin)
    fill(
        skin, (u - 13, v - 1), (u - 18, v - 26), (u - 9, v - 38), (u + 14, v - 26), (u + 14, v + 5)
    )
    u += 4
    c.line(p(u, v - 56), p(u, v - 6), INK, scale * 20)
    c.line(p(u, v - 8), p(u + 8, v - 8), LINE, scale * 2)
    c.line(p(u, v - 53), p(u, v - 33), _mix(LINE, GOLD, light), scale * 15)
    c.line(p(u, v - 52), p(u, v - 35), _mix(ICE, WHITE, light), scale * 9)
    for i in range(3):
        z = v - 30 + 7 * i
        c.line(p(u + 12, z), p(u - 2 + i, z + 1), cheek, scale * 6)
        dot(u + 12, z, 3, cheek)
    c.line(p(u - 16, v - 15), p(u - 7, v - 29), skin, scale * 10)
    dot(u - 8, v - 29, 5, cheek)
    c.line(p(u - 10, v - 56), p(u + 10, v - 56), rim, scale * 2)
    strength = round(light * bloom * 8) / 8
    c.glow(*p(u, v - 44), 132, tint((157, 60, 9), strength))
    c.glow(*p(u, v - 44), 46, tint((239, 143, 48), strength))


def draw(camera: "Cinema", t: float) -> None:
    """Lose power, then raise steady lights one by one. Hold for the return shot."""
    c = camera.c
    if camera.settings.reduced:
        t = 4.8
    power = 1 - ease((t - 0.18) / 0.84)
    sky(c, 1, t)
    for x in (150, 640, 1110):
        c.glow(x, 320, 327, (24, 53, 78))
    _windows(c, power)
    bloom = 0.5 + min(camera.settings.flashes, 4) / 8
    _passenger(c, 532, 346, 1.06, 0, t - 1.84, power, bloom)
    _passenger(c, 1160, 270, 1.58, 1, t - 2.65, power, bloom)
    _passenger(c, 87, 295, 1.76, -1, t - 3.43, power, bloom)
