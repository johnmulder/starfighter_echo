"""Offline cutscene art. Render the Marigold and the banked interceptor."""

import math
from itertools import pairwise

import numpy as np
from models import (
    ASSETS,
    BLUE,
    GLASS,
    HOT,
    ICE,
    INK,
    IRON,
    IVORY,
    RED,
    SILVER,
    STEEL,
    Color,
    Model,
    Vertex,
    build_interceptor,
)
from PIL import Image

STORY = ASSETS / "story"


class Shot(Model):
    """Orthographic camera with adjustable azimuth, elevation and bank."""

    def __init__(
        self, w: int, h: int, scale: int, azimuth: int, elevation: int, bank: int = 0
    ) -> None:
        super().__init__(w, h, bank=bank, scale=scale)
        self.show_sides = True
        self.a, self.b = math.cos(math.radians(azimuth)), math.sin(math.radians(azimuth))
        self.c, self.d = math.cos(math.radians(elevation)), math.sin(math.radians(elevation))
        heading = -math.radians(14) - math.atan2(self.b * self.d, self.a)
        self.xc, self.xs = math.cos(heading), math.sin(heading)

    def project(self, x: float, y: float, z: float) -> Vertex:
        x *= self.side
        x, z = self.cs * x + self.sn * z, self.cs * z - self.sn * x
        span = self.a * x - self.b * y
        u, v = -self.b * x - self.a * y, self.d * span - self.c * z
        return (
            (self.ox + self.xc * u - self.xs * v) * self.scale,
            (self.oy + self.xs * u + self.xc * v) * self.scale,
            (self.c * span + self.d * z) * self.scale,
        )

    def save(self, name: str, width: int) -> None:
        image = self.render()
        pixels = np.asarray(image)
        normal = self.normal
        # Warm key on upper edges and cold planetary light underneath.
        sun = (
            np.maximum(0, -normal[:, :, 0] * 0.45 - normal[:, :, 1] * 0.83 + normal[:, :, 2] * 0.28)
            ** 4
        )
        bounce = np.maximum(0, normal[:, :, 0] * 0.65 + normal[:, :, 1] * 0.75) ** 3
        rgb = pixels[:, :, :3].astype(np.float32)
        rgb *= (1.04, 1.00, 0.93)
        rgb += sun[:, :, None] * (48, 32, 14) + bounce[:, :, None] * (6, 31, 60)
        self.rgb[:, :, :3] = np.clip(rgb, 0, 255)
        image = Image.fromarray(self.rgb)
        image.resize((width, width * self.h // self.w), Image.Resampling.LANCZOS).save(
            STORY / f"{name}.png"
        )


def battle_damage(m: Shot) -> None:
    """The blast took the starboard tip and cracked the adjacent engine casing."""
    # Work in hull coordinates on the visible surfaces before lighting. The
    # orthographic camera is a rotation, so its transpose recovers x and y.
    v, u = np.nonzero(m.z > -999)
    origin = np.array(m.project(0, 0, 0))
    points = (np.stack([u, v, m.z[v, u]], axis=1) - origin) / m.scale
    x = points @ ((m.project(1, 0, 0) - origin) / m.scale)
    y = points @ ((m.project(0, 1, 0) - origin) / m.scale)
    rng = np.random.default_rng(73)
    tear = (
        x
        - np.interp(
            y, [8, 10, 11, 12, 14, 15, 16, 18, 20, 24], [24, 25, 23, 24, 20, 22, 21, 24, 22, 24]
        )
        + 0.35 * np.sin(y * 13)
    )
    lost = tear > 0
    m.z[v[lost], u[lost]] = -1000
    # Soot blown aft from the torn spar and the ruptured engine. Disable
    # emission on the failed side of the hull, leaving the canopy untouched.
    scorch = np.maximum(
        (tear + 5) / 4,
        1.4 - np.hypot((x - 11 - 0.2 * np.sin(y)) / 6, (y - 19) / 15),
    )
    # Shrapnel scores the white ceramic. Each scar fans out behind its impact.
    for cx, cy, radius in ((10, -6, 1.2), (8, -2, 0.5), (13, 1, 0.6), (-9, -4, 0.8), (-13, 2, 0.4)):
        across = x - cx + 0.13 * (y - cy)
        along = (y - cy) / np.where(y > cy, 6, 1)
        mark = np.hypot(across, along) / radius
        scorch = np.maximum(scorch, 1.75 - mark)
    soot = np.clip(scorch * rng.uniform(0.7, 1.35, len(x)), 0, 1)[:, None]
    pigment = m.rgb[v, u, :3]
    m.rgb[v, u, :3] = pigment * (1 - soot) + soot * (29, 24, 23)
    m.rgb[v[x > 5], u[x > 5], 3] = 0

    for a, b, r in ((10, -6, 1.15), (-9, -4, 0.8)):
        m.slab([(a, b - r), (a + r, b), (a, b + 3 * r), (a - r, b + r)], 2.24, STEEL, 0.09)
        m.slab(
            [(a, b - r * 0.87), (a + r, b), (a - 0.3, b + 2.6 * r), (a - r, b + 0.7 * r)],
            2.36,
            INK,
            0.08,
        )

    # Broken spars, exposed power lines and the torn edge of the nacelle.
    for i, length in enumerate((5, 3, 6, 3)):
        spar = 9 + i * 2.3
        m.slab(
            [(19, spar), (20 + length, spar + 1), (19 + length, spar + 1.5), (19, spar + 1)],
            -1.6,
            STEEL,
            0.12,
        )
    m.slab([(17, 8), (24, 12), (19, 10)], -1.2, HOT, 0)
    m.slab([(10, 5), (15, 14), (14, 21), (9, 17)], 3.1, INK, 0.2)
    for i in range(5):
        t = 9 + i * 1.65
        m.slab([(10, t), (14, t + 3), (14, t + 4), (10, t + 1)], 3.3, STEEL, 0.15)
    m.slab([(10, 6), (12, 11), (12.3, 17), (11, 12)], 3.6, HOT, 0)
    m.slab([(10.2, 7), (11.9, 11), (12.1, 15)], 3.7, (255, 176, 49, 1), 0)
    m.slab([(13, 12), (15, 15), (15, 22)], 3.8, IRON, 0.12, (0, 0.16))
    m.slab([(14, 16), (14.4, 17), (15, 21)], 4.5, HOT, 0)


def dart(i: int, *, damaged: bool = False) -> None:
    m = Shot(80, 80, 13, 26, 45, 6 * (i - 4))
    # Fair the underside, where a pitched camera can see below the top armor.
    for m.side in (-1, 1):
        m.slab([(0, -9), (7, -6), (12, 7), (11, 21), (0, 25)], 1, BLUE, 0.7, depth=4.5)
        # Spine tapers to a point at the nose.
        tip = m.project(0, -32, 3.25)
        chine = m.project(7, -8, 1.5)
        keel = m.project(0, -9, -4.2)
        m.face([tip, chine, keel], SILVER)
        m.face([tip, chine, m.project(0, -8, 3.75)], IVORY)
        m.slab([(4, -7), (10, -8), (15, 3), (13, 23), (5, 22)], 0, STEEL, 0.6, depth=3)
        m.slab([(3, -5), (18, 3), (28, 13), (29, 21), (0, 14)], -3.1, IRON, 0.6, depth=2.5)
        m.box(5, 15, 10, 10, -2, BLUE, 0.9)
        m.box(6, 22, 8, 4, -2.8, ICE, 0.2)
    build_interceptor(m, nose_depth=0.38)
    for m.side in (-1, 1):
        for k in range(4):
            m.box(7 + k * 1.5, 19, 1, 3, 0.5, STEEL, 0.25)
        m.slab([(17, 6), (19, 7), (24, 14), (22, 13)], -2.1, STEEL, 0.12)
        m.slab([(17, 10), (18, 10), (21, 15), (20, 15)], -2.2, RED, 0.08)
        m.slab([(27, 14), (30, 15), (30, 16), (28, 16)], 0.15, RED, 0.1)
        m.slab([(5, 4), (7, 1), (7, 5), (5, 8)], 3.8, IVORY, 0.27)
        m.box(9, -7, 1, 2, 2.1, RED, 0.15)
        m.slab([(4, 2), (4, 9), (3, 8), (3, 4)], 4.3, RED, 0.15)
        m.slab([(0, -15), (3, -6), (3, 4), (0, 8)], 6.7, GLASS, 0.4, (-0.33, 0))
    m.side = 1
    m.slab([(0, -12), (2, -6), (1, 3), (0.3, 4)], 6.8, ICE, 0.1, (-0.28, 0))
    if damaged:
        battle_damage(m)
    m.save("damaged" if damaged else f"dart{i}", 512)


YELLOW = (255, 184, 38, 0)
NAVY = (23, 42, 73, 0)
AMBER = (241, 122, 8, 0)
LAMPS = (255, 187, 93, 1)
WARM = (255, 131, 44, 1)


class Ferry(Shot):
    def deck(
        self,
        w: float,
        stern: float,
        bow: float,
        z: float,
        depth: float,
        color: Color,
        bevel: float = 1.7,
        windows: int = 0,
    ) -> None:
        """A rounded bow tapering to a straight-sided passenger deck."""
        poly = [
            (w, stern - 15),
            (w, -bow + w),
            (w * 0.81, -bow + w * 0.47),
            (w * 0.48, -bow + w * 0.16),
            (w * 0.16, -bow),
            (-w * 0.16, -bow),
            (-w * 0.48, -bow + w * 0.16),
            (-w * 0.81, -bow + w * 0.47),
            (-w, -bow + w),
            (-w, stern - 15),
            (-w + 12, stern),
            (w - 12, stern),
        ]
        self.slab(poly, z, color, bevel, depth=depth)
        if not windows:
            return
        for (x, y), (u, v) in pairwise(poly[:6]):
            length = math.hypot(x - u, y - v)
            count = max(1, round(length / windows))
            for i in range(count):
                c = self.random.choice((WARM, LAMPS, LAMPS, WARM, (225, 112, 39, 1), GLASS))
                if windows > 12:
                    c = LAMPS if i % 3 else WARM
                a, b = (i + 0.14) / count, (i + 0.86) / count
                self.face(
                    [
                        self.project(x + (u - x) * t + 0.15, y + (v - y) * t - 0.15, z - h * depth)
                        for t, h in [(a, 0.24), (b, 0.24), (b, 0.78), (a, 0.78)]
                    ],
                    c,
                )

    def engines(self) -> None:
        for z in (27, -12):
            self.box(46, 181, 38, 103, z, IRON, 2.5)
            self.slab(
                [(46, 195), (65, 164), (85, 176), (90, 209), (87, 267), (74, 283), (46, 263)],
                z + 16,
                IVORY,
                4,
                depth=26,
            )
            self.slab(
                [(84, 205), (88, 207), (91, 215), (89, 264), (85, 268), (80, 250)],
                z + 13,
                NAVY,
                1.5,
                depth=23,
            )
            for j in range(7):
                t = 213 + j * 6
                self.slab(
                    [(84, t), (92, t + 4), (92, t + 7), (84, t + 3)],
                    z + 12 - j * 0.2,
                    STEEL if j % 3 else YELLOW,
                    0.7,
                    depth=19,
                )
            self.slab([(76, 195), (87, 200), (91, 208), (78, 205)], z + 15, RED, 0.9, depth=25)
            self.box(53, 212, 36, 22, z + 16.4, YELLOW, 1)
            self.box(57, 214, 28, 13, z + 17, AMBER, 1)
            self.box(53, 241, 34, 4, z + 15.5, NAVY, 1)
            for i in range(4):
                self.box(51, 266 + 8 * i, 32, 8, z + 12 - i, STEEL if i % 2 else NAVY, 1.2)
                self.slab(
                    [(52, 266 + 8 * i), (82, 266 + 8 * i), (82, 272 + 8 * i), (52, 272 + 8 * i)],
                    z + 11 - i,
                    BLUE,
                    1.5,
                    depth=22 - i,
                )
            self.slab([(56, 295), (78, 295), (78, 309), (56, 309)], z + 6, GLASS, 1, depth=12)
            self.slab([(57, 302), (77, 302), (77, 310), (57, 310)], z + 7, ICE, 1, depth=13)
            self.slab([(60, 290), (74, 290), (74, 298), (60, 298)], z + 10, SILVER, 1, depth=18)

    def lifeboats(self) -> None:
        for i in range(6):
            y = -149 + 51 * i
            self.slab(
                [(66, y), (77, y + 6), (77, y + 34), (67, y + 39), (62, y + 32), (62, y + 6)],
                5,
                AMBER,
                2,
                depth=10,
            )
            self.box(65, y + 7, 10, 25, 6, YELLOW, 1)
            self.box(65, y + 15, 11, 9, 6.5, IVORY, 1)
            self.box(63, y + 42, 12, 4, 7, STEEL, 0.8)

    def funnels(self) -> None:
        for y in (80, 157):
            self.box(-27, y - 31, 54, 58, 53, NAVY, 2)
            base = [(-24, -18), (22, -18), (25, 14), (20, 19), (-21, 19), (-25, 14)]
            for dz, col in [(0, YELLOW), (25, NAVY), (33, YELLOW)]:
                start = 51 + dz
                end = start + (25 if dz == 0 else 8)
                for (x, v), (u, w) in zip(base, base[1:] + base[:1]):
                    self.face(
                        [
                            self.project(p * 0.85, y + q + (z - 51) * 0.35, z)
                            for p, q, z in [(x, v, start), (u, w, start), (u, w, end), (x, v, end)]
                        ],
                        col,
                    )
            self.box(-24, y - 5, 48, 40, 95, NAVY, 2)
            for i in range(6):
                self.box(-21, y - 1 + i * 5, 42, 2.4, 96, STEEL, 0.6)
            self.box(22, y - 4, 2, 2, 97, HOT, 0)


def marigold() -> None:
    m = Ferry(640, 320, 3, 31, 22)
    # Broad, dark keel below the raised promenade and observation decks.
    m.deck(47, 218, 297, -39, 11, IRON, 3)
    m.deck(60, 239, 311, -26, 14, NAVY, 4)
    m.deck(68, 246, 324, -18, 9, YELLOW, 1)
    m.deck(69, 251, 324, -4, 15, NAVY, 1.2, 11)
    m.deck(70, 254, 326, 8, 13, IVORY, 1)
    m.deck(74, 251, 327, 13, 6, YELLOW, 1.8)
    m.deck(66, 232, 273, 26, 14, NAVY, 1.5, 10)
    m.deck(69, 233, 278, 30, 5, IVORY, 1)
    m.deck(59, 206, 252, 41, 11, NAVY, 0.8, 9)
    m.deck(63, 210, 256, 46, 6, IVORY, 1.5)
    m.lifeboats()
    for m.side in (-1, 1):
        m.engines()
        m.box(48, -166, 7, 358, 47, YELLOW, 1)
        for j in range(4):
            m.box(47, -122 + j * 95, 9, 8, 48, NAVY, 0.5)
        for i in range(6):
            y = -167 + i * 57
            m.slab(
                [(58, y), (65, y), (70, y - 8), (70, y - 2), (65, y + 6), (58, y + 6)],
                44,
                IVORY,
                0.8,
                depth=32,
            )
            m.box(40, y, 8, 41, 47, STEEL, 1)
            for j in range(3):
                m.box(41, y + 4 + j * 12, 6, 7, 48, IVORY, 0.5)
    m.side = 1
    m.funnels()

    # The roof of the bridge carries two aerials and a glazed cupola.
    m.deck(46, -72, 211, 59, 14, IVORY, 2)
    m.deck(52, -111, 218, 74, 16, NAVY, 1, 15)
    m.deck(56, -113, 222, 80, 7, YELLOW, 2)
    m.deck(43, -120, 213, 83, 4, IVORY, 1)
    m.box(-23, -171, 46, 31, 84, BLUE, 1)
    for k in range(5):
        m.box(-20, -169 + k * 6, 40, 3, 85, SILVER, 0.5)
    m.disc(0, -186, 12, 87, STEEL, 1)
    for r in range(11, 3, -2):
        m.disc(0, -186, r, 99 - r, GLASS, 1)
    m.box(-3, -136, 7, 7, 102, STEEL, 0.6)
    m.slab([(-1, -136), (1, -136), (1, -134), (-1, -134)], 117, SILVER, 0.25, depth=30)
    m.box(-11, -137, 24, 2, 110, STEEL, 0.25)
    m.box(-1, -136, 2, 2, 118, HOT, 0)
    m.slab([(23, -144), (25, -144), (25, -142), (23, -142)], 109, STEEL, 0.3, depth=26)
    m.box(23, -144, 2, 2, 110, ICE, 0)

    # Glazed skylights and a yellow, petalled navigation emblem.
    m.box(-31, -103, 62, 138, 49, STEEL, 2)
    for i in range(10):
        m.box(-28, -98 + i * 13, 56, 11, 50, GLASS, 1)
    m.disc(0, -28, 36, 51, IVORY, 1.5)
    m.disc(0, -28, 32, 52, NAVY, 1)
    m.band(0, -28, 12, 26, 53, YELLOW, 10, 0.26, 0.4)
    m.disc(0, -28, 10, 54, YELLOW, 1)
    for i in range(5):
        m.box(-17, -316 + 7 * i, 34, 4, 14, NAVY, 1)
    m.box(-3, -327, 6, 6, 17, HOT, 0.5)
    m.save("ferry", 1280)


if __name__ == "__main__":
    STORY.mkdir(exist_ok=True)
    marigold()
    for index in range(9):
        dart(index)
    dart(4, damaged=True)
