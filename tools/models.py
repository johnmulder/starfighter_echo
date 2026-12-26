"""Offline orthographic renderer and hull models. Run with numpy and Pillow.

Coordinates are in game pixels, +z toward the viewer. The turned interceptor
is projected about the cockpit before hidden surfaces and lighting resolve.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ASSETS = Path(__file__).resolve().parents[1] / "echo" / "assets"
SCALE = 5
Point = tuple[float, float]
Vertex = tuple[float, float, float]

# Albedo and emission
INK = (14, 22, 37, 0)
IRON = (46, 57, 74, 0)
STEEL = (85, 99, 116, 0)
BLUE = (60, 77, 98, 0)
SILVER = (142, 154, 168, 0)
IVORY = (216, 222, 217, 0)
SNOW = (246, 252, 255, 0)
RUST = (154, 49, 31, 0)
RED = (242, 67, 28, 0)
GLASS = (13, 82, 114, 0)
HOT = (255, 71, 18, 1)
GOLD = (255, 185, 87, 1)
ICE = (88, 239, 255, 1)
Color = tuple[int, int, int, int]


def inset(poly: list[Point], amount: float) -> list[Point]:
    """Move the corners inwards to form the bevel's top edge."""
    normal = []
    area = 0.0
    for (x, y), (u, v) in zip(poly[-1:] + poly[:-1], poly):
        length = math.hypot(x - u, y - v)
        normal.append(((y - v) / length, (u - x) / length))
        area += x * v - u * y
    out = []
    for (x, y), (a, b), (c, d) in zip(poly, normal, normal[1:] + normal[:1]):
        k = math.copysign(amount, area) / max(0.24, 1 + a * c + b * d)
        out.append((x + k * (a + c), y + k * (b + d)))
    return out


class Model:
    def __init__(
        self, w: int, h: int, cx: int = 0, cy: int = 0, bank: int = 0, scale: int = SCALE
    ) -> None:
        self.w, self.h = w, h
        self.ox, self.oy = w / 2 - cx, h / 2 - cy
        self.side = 1
        self.cs, self.sn = math.cos(math.radians(bank)), math.sin(math.radians(bank))
        self.show_sides = bool(self.sn)
        self.scale = scale
        shape = h * scale, w * scale
        self.z = np.full(shape, -1000, np.float32)
        self.rgb = np.zeros((*shape, 4), np.uint8)
        self.normal = np.zeros((*shape, 3), np.float32)
        self.random = random.Random(52)

    def project(self, x: float, y: float, z: float) -> Vertex:
        x *= self.side
        return (
            (self.cs * x + self.sn * z + self.ox) * self.scale,
            (y + self.oy) * self.scale,
            (z * self.cs - x * self.sn) * self.scale,
        )

    def face(self, vertices: list[Vertex], color: Color) -> None:
        # Rasterize a planar face to the depth, material and normal buffers.
        x, y, z = vertices[0]
        a, b, c = vertices[1]
        d, e, f = vertices[-1]
        a, b, c = a - x, b - y, c - z
        d, e, f = d - x, e - y, f - z
        i, j, k = b * f - c * e, c * d - a * f, a * e - b * d
        if abs(k) < 1e-6:
            return
        norm = math.copysign(math.sqrt(i * i + j * j + k * k), k)
        coords = [(round(px), round(py)) for px, py, _ in vertices]
        l, t = max(0, min(p[0] for p in coords)), max(0, min(p[1] for p in coords))
        r, bot = (
            min(self.w * self.scale, 1 + max(p[0] for p in coords)),
            min(self.h * self.scale, 1 + max(p[1] for p in coords)),
        )
        if l >= r or t >= bot:
            return
        mask = Image.new("L", (r - l, bot - t))
        ImageDraw.Draw(mask).polygon([(u - l, v - t) for u, v in coords], 1)
        depth = z - ((np.arange(l, r) - x) * i + (np.arange(t, bot)[:, None] - y) * j) / k
        saved = self.z[t:bot, l:r]
        show = (depth >= saved - 0.001) & (np.asarray(mask) > 0)
        saved[show] = depth[show]
        self.rgb[t:bot, l:r][show] = color
        self.normal[t:bot, l:r][show] = (i / norm, j / norm, k / norm)

    def slab(
        self,
        poly: list[Point],
        z: float,
        color: Color,
        bevel: float = 0.5,
        slope: Point = (0, 0),
        depth: float = 1,
    ) -> None:
        x0, y0 = poly[0]

        def ring(coords: list[Point], delta: float) -> list[Vertex]:
            return [
                self.project(x, y, z + delta + slope[0] * (x - x0) + slope[1] * (y - y0))
                for x, y in coords
            ]

        top = ring(inset(poly, bevel) if bevel else poly, 0)
        self.face(top, color)
        if not bevel and not self.show_sides:
            return
        edge = ring(poly, -bevel * 0.69)
        bottom = ring(poly, -bevel * 0.69 - depth)
        for i in range(len(poly)):
            if bevel:
                self.face([edge[i - 1], edge[i], top[i], top[i - 1]], color)
            if self.show_sides:
                self.face([bottom[i - 1], bottom[i], edge[i], edge[i - 1]], color)

    def box(
        self, x: float, y: float, w: float, h: float, z: float, color: Color, bevel: float = 0.36
    ) -> None:
        self.slab(
            [(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
            z,
            color,
            min(bevel, w * 0.44, h * 0.44),
        )

    def disc(
        self,
        x: float,
        y: float,
        r: float,
        z: float,
        color: Color,
        bevel: float = 0.6,
        count: int = 24,
    ) -> None:
        self.slab(
            [
                (x + r * math.cos(i * math.tau / count), y + r * math.sin(i * math.tau / count))
                for i in range(count)
            ],
            z,
            color,
            bevel,
        )

    def band(
        self,
        x: float,
        y: float,
        inner: float,
        outer: float,
        z: float,
        color: Color,
        segments: int,
        gap: float,
        bevel: float = 0.35,
        start: float = 0,
    ) -> None:
        for i in range(segments):
            a, b = (
                (i + gap * 0.5 + start) * math.tau / segments,
                (i + 1 - gap * 0.5 + start) * math.tau / segments,
            )
            self.slab(
                [
                    (x + r * math.cos(t), y + r * math.sin(t))
                    for r, t in ((inner, a), (outer, a), (outer, b), (inner, b))
                ],
                z,
                color,
                bevel,
            )

    def machinery(self, x: float, y: float, w: float, h: float, z: float) -> None:
        self.box(x, y, w, h, z, INK)
        for _ in range(round(w * h / 22)):
            rw = self.random.uniform(1, min(15, w * 0.67))
            rh = self.random.uniform(1, min(6, h * 0.8))
            color = self.random.choice((INK, IRON, BLUE, STEEL))
            self.box(
                x + self.random.uniform(0, w - rw),
                y + self.random.uniform(0, h - rh),
                rw,
                rh,
                z + self.random.uniform(0.1, 2),
                color,
            )

    def render(self) -> Image.Image:
        # March projected depth toward the sun, then estimate occlusion from
        # adjacent surfaces. Directional specular reflects off the bevels.
        depth = self.z
        rows, _ = depth.shape
        ao = np.ones_like(depth)
        sun = np.ones_like(depth)
        for step in [2, 4, 7, 11, 16, 23, 31, 40, 50, 62, 76, 92, 110, 130, 152]:
            offset = int(step * 0.72)
            diff = depth[:-offset, :-step] - depth[offset:, step:]
            sun[offset:, step:] *= np.where(diff > step * 0.85 + 1.4, 0, 1)
            if step <= 23:
                ao[offset:, step:] -= (diff > step * 0.38) * 0.025
                ao[:-offset, :-step] -= (diff < -step * 0.38) * 0.025
                diff = depth[:-offset, step:] - depth[offset:, :-step]
                ao[offset:, :-step] -= (diff > step * 0.38) * 0.025
                ao[:-offset, step:] -= (diff < -step * 0.38) * 0.025
        direct = (
            np.asarray(
                Image.fromarray((sun * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.5)),
                dtype=np.float32,
            )
            / 255
        )
        u, v, w = self.normal.transpose(2, 0, 1)
        key = np.maximum(0, -0.67 * u - 0.48 * v + 0.565 * w)
        shine = np.maximum(0, -0.38 * u - 0.27 * v + 0.884 * w) ** 38
        bounce = np.maximum(0, 0.44 * u + 0.86 * v + 0.23 * w) ** 4
        rng = np.random.default_rng(4)
        grain = rng.normal(0, 0.022, depth.shape).astype(np.float32) + rng.normal(
            0, 0.029, (rows, 1)
        ).astype(np.float32)
        visible = depth > -999
        glow = np.where(self.rgb[:, :, 3] == 1, 255, 0).astype("uint8")
        bloom = np.asarray(
            Image.fromarray(glow).filter(ImageFilter.GaussianBlur(self.scale * 1.5)),
            dtype=np.float32,
        )
        for c, (ambient, tint, rim) in enumerate(
            ((0.19, 1.3, 0.28), (0.27, 1.23, 0.52), (0.4, 1.13, 0.82))
        ):
            base = self.rgb[:, :, c].astype(np.float32)
            value = ao * (
                base * (ambient + direct * key * tint + grain + bounce * rim)
                + direct * shine * tint * 112
                + bounce * rim * 80
            )
            value = np.where(glow > 0, base * 1.12, value) + bloom * base * 0.003
            self.rgb[:, :, c] = np.clip(value, 0, 255)
        self.rgb[:, :, 3] = visible * 255
        return Image.fromarray(self.rgb)

    def export(self, name: str) -> None:
        image = self.render()
        image.resize((3 * self.w, 3 * self.h), Image.Resampling.LANCZOS).save(
            ASSETS / f"{name}.png"
        )


def interceptor(index: int, scale: int = SCALE) -> Model:
    m = Model(68, 68, bank=(index - 3) * 12, scale=scale)
    build_interceptor(m)
    return m


def build_interceptor(m: Model, nose_depth: float = 6) -> None:
    for m.side in (-1, 1):
        # Cranked delta wing, with a vermilion flash across its leading edge.
        m.slab([(4, -9), (16, -2), (30, 18), (30, 24), (9, 17), (4, 24)], -4, IRON, 0.7)
        m.slab(
            [(5, -10), (17, 0), (29, 16), (29, 21), (12, 16), (5, 18)], -3, IVORY, 0.85, (0.03, 0)
        )
        m.slab([(14, -2), (16, -1), (27, 17), (23, 16)], -2, RED, 0.3)
        m.slab([(13, 2), (20, 14), (14, 13)], -1, BLUE, 0.24)
        m.slab([(26, 10), (30, 12), (30, 23), (26, 19)], -1, STEEL, 0.3)
        m.slab([(28, 0), (30, 0), (31, 19), (28, 16)], 0, IVORY, 0.4)
        m.box(28, 2, 2, 3, 0.22, RED, 0.14)

        # Engine fairings with radiator slots and paired ion exhausts.
        m.box(6, 7, 8, 18, -1, IRON)
        m.box(6, 21, 8, 5, 0, STEEL)
        m.box(7, 24, 6, 2, 1, ICE, 0.1)
        m.slab([(6, -8), (9, -13), (14, -5), (14, 18), (12, 22), (5, 21)], 1, IVORY, 0.9)
        m.slab([(6, -7), (9, -13), (12, 3), (10, 15), (6, 18)], 2, SNOW, 0.42)
        m.slab([(7, 8), (11, 5), (13, 15), (9, 23), (7, 22)], 2.5, IRON, 0.35)
        for y in (9, 11, 13):
            m.box(8, y, 4, 0.8, 2.8, STEEL, 0.12)
        m.slab([(10, 4), (13, 6), (17, 23), (15, 23), (11, 15)], 3, RED, 0.45)
        m.slab([(0, -32), (6, -9), (8, 9), (4, 18), (0, 26)], 4, SNOW, 0.65, (-0.3, 0), nose_depth)
        m.slab([(1, -18), (5, -10), (5, 1), (2, -6)], 4, IVORY, 0.15)
        m.slab([(1, 8), (5, 6), (3, 18), (0, 22)], 4, BLUE, 0.25)
        m.slab([(1, 10), (4, 8), (2, 17)], 4.25, RED, 0.25)
    # Canopy and its reflected edge.
    m.side = 1
    m.slab([(0, -16), (4, -7), (5, 3), (0, 10), (-5, 3), (-4, -7)], 5, INK, 0.66)
    m.slab([(0, -13), (3, -6), (3, 3), (0, 8), (-3, 3), (-3, -6)], 5.5, GLASS, 0.55)
    m.slab([(-0.7, -12), (-1, -3), (-2, 0), (-2.4, -7)], 5.7, ICE, 0)


def fighter() -> None:
    m = Model(48, 48)
    for m.side in (-1, 1):
        m.slab([(0, -10), (11, -16), (21, -6), (20, 6), (15, 19), (11, 1), (0, 8)], 0, IRON, 1.3)
        m.slab([(3, -7), (10, -16), (21, -4), (20, 4), (11, 1)], 1, RED, 1.2, (0.06, 0))
        m.slab([(11, -6), (20, -2), (16, 16), (14, 6)], 3, RUST, 0.65)
        m.slab([(9, -4), (16, 0), (14, 15), (10, 9)], 4, SILVER, 1)
        m.slab([(10, -9), (15, -6), (9, -4), (1, -1)], 5, INK, 0.3)
        m.slab([(2, -3), (10, -7), (11, -5), (4, -2)], 6, HOT, 0)
        m.slab([(0, -17), (6, -13), (9, 3), (1, 20), (0, 18)], 7, STEEL, 0.85, (-0.35, 0))
        m.slab([(0, -12), (6, -6), (4, 4), (0, 13)], 8, INK, 0.6)
        m.slab([(0, -5), (5, -4), (0, 7)], 9, HOT, 0.5)
    m.disc(0, -2, 2, 10, GOLD, 0.2)
    m.export("fighter")


def wing(side: int) -> None:
    y: float
    m = Model(440, 188, side * 293, 6)
    m.side = side
    # The wing spar carries a descending row of individual blast shields.
    m.slab(
        [
            (89, -48),
            (232, -63),
            (368, -18),
            (461, -21),
            (489, 31),
            (486, 75),
            (410, 85),
            (364, 51),
            (224, 7),
            (110, 34),
        ],
        0,
        INK,
        3,
    )
    m.slab(
        [(95, -57), (225, -67), (385, -20), (480, -6), (475, 56), (395, 58), (237, 8), (97, 18)],
        2,
        IRON,
        2,
    )
    for i in range(6):
        x, y = 153 + i * 34, -56 + i * 8
        m.machinery(x, y, 65, 62, 3)
        m.box(x, y - 4, 45, 4, 6, STEEL)
        m.box(x + 5, y - 8, 28, 4, 6, IRON)
        m.box(x + 8, y - 6, 10, 1, 7, HOT, 0)
        # Exposed bundles along the lower edge.
        for j in range(3):
            v = y + 53 + j * 4
            m.slab(
                [(x, v), (x + 60, v + 14), (x + 60, v + 17), (x, v + 3)],
                7,
                STEEL if j == 0 else IRON,
                1.2,
            )
        m.box(x + 16, y + 53, 6, 16, 8, STEEL)
        m.box(x + 25, y + 55, 2, 15, 8, RED)
    # Long ventral gantry, open cooling louvers and hazard markings.
    m.slab([(131, -13), (216, -10), (357, 22), (345, 49), (213, 17), (153, 27)], 9, IRON, 2)
    m.slab([(150, 8), (209, 4), (347, 36), (344, 45), (207, 13), (152, 20)], 10, BLUE, 1.5)
    m.slab([(150, 12), (209, 8), (346, 39), (345, 41), (208, 10), (150, 14)], 11, HOT, 0.28)
    for i in range(22):
        x, y = 201 + i * 6, -4 + i * 1.41
        m.slab([(x, y), (x + 5, y + 1), (x + 1, y + 14), (x - 4, y + 13)], 12, STEEL, 1)
    # Thin raised radiation fins, then individually chamfered armored ribs.
    for i in range(6):
        x, y = 161 + i * 34, -60 + i * 8
        m.slab(
            [
                (x, y + 4),
                (x + 25, y - 8),
                (x + 41, y - 8),
                (x + 27, y + 2),
                (x + 28, y + 29),
                (x, y + 26),
            ],
            9,
            STEEL,
            1.5,
        )
        m.box(x + 17, y - 5, 22, 1.1, 9.5, RED)
    for i in range(6):
        x, y = 155 + i * 33, -57 + i * 8
        drop = (5, 4, 4, 3, 4, 5)[i]
        m.slab(
            [
                (x, y),
                (x + 28, y + 7),
                (x + 48, y + 32),
                (x + 37, y + 60),
                (x + 32, y + 73 + drop),
                (x + 25, y + 73 + drop),
                (x + 20, y + 60),
                (x + 23, y + 31),
            ],
            13,
            BLUE,
            1.9,
        )
        m.slab(
            [
                (x, y),
                (x + 26, y + 6),
                (x + 42, y + 27),
                (x + 31, y + 51),
                (x + 19, y + 49),
                (x + 20, y + 29),
            ],
            17,
            STEEL if i in (0, 3, 5) else SILVER,
            1.6,
            (-0.06, -0.02),
        )
        m.slab(
            [
                (x + 1, y + 3),
                (x + 8, y + 5),
                (x + 26, y + 29),
                (x + 24, y + 47),
                (x + 17, y + 41),
                (x + 19, y + 30),
            ],
            17.8,
            IVORY if i in (1, 4) else SILVER,
            0.9,
        )
        m.slab(
            [
                (x + 16, y + 10),
                (x + 25, y + 12),
                (x + 36, y + 27),
                (x + 29, y + 40),
                (x + 26, y + 40),
                (x + 30, y + 28),
            ],
            17,
            IRON,
            0.55,
        )
        m.slab(
            [(x + 21, y + 54), (x + 34, y + 56), (x + 32, y + 70 + drop), (x + 26, y + 70 + drop)],
            15,
            SILVER,
            0.85,
        )
        m.box(x + 27, y + 61, 4, 6, 15.5, INK, 0.2)
        m.box(x + 28, y + 62, 1.5, 4, 15.9, HOT, 0)
        for j in range(2):
            m.box(x + 8 + j * 4, y + 7, 1.5, 1, 18, INK, 0)
        if i in (1, 4):
            m.slab(
                [(x + 10, y + 18), (x + 30, y + 22), (x + 35, y + 29), (x + 16, y + 26)],
                18.2,
                RED,
                0.25,
            )
    # The end of the spar is a forward claw enclosing a relay socket.
    m.machinery(386, -17, 73, 48, 6)
    m.slab(
        [(423, -18), (448, -32), (459, -30), (480, -15), (499, 50), (464, 66), (430, 28)],
        8,
        IRON,
        2,
    )
    for i in range(4):
        x, y = 461 + i * 5, -21 + 12 * i
        m.box(x, y, 25, 8, 10, BLUE)
        m.box(x, y, 23, 1.8, 11, SILVER)
        m.box(x + 5, y + 3, 17, 1, 11, RED)
    m.slab(
        [
            (462, -30),
            (473, -29),
            (482, -18),
            (508, 38),
            (503, 67),
            (489, 85),
            (479, 87),
            (469, 53),
            (466, 16),
        ],
        12,
        BLUE,
        2,
    )
    m.slab(
        [(463, -28), (474, -23), (501, 36), (493, 53), (486, 55), (473, 25)],
        14,
        SILVER,
        2,
        (-0.04, 0),
    )
    m.slab([(475, 1), (482, 4), (498, 39), (493, 46), (488, 36)], 15, RED, 0.6)
    m.slab(
        [(448, 13), (460, 5), (481, 23), (489, 66), (480, 90), (465, 78), (456, 50)], 17, STEEL, 2
    )
    m.slab([(455, 12), (475, 24), (478, 51), (474, 72), (465, 59)], 18, IRON, 1)
    m.slab([(462, 19), (471, 26), (475, 45), (468, 41)], 19, RED, 0.8)
    for j in range(4):
        m.box(467 + j * 0.9, 44 + j * 4, 6, 1, 19, GOLD if j == 0 else IRON, 0)
    m.slab(
        [(341, 18), (363, 8), (392, 31), (399, 71), (380, 82), (373, 88), (351, 61)], 11, BLUE, 2
    )
    m.slab([(340, 19), (351, 18), (366, 39), (378, 81), (368, 72)], 14, SILVER, 1.4)
    m.slab([(358, 32), (376, 27), (386, 70), (379, 77)], 14, IRON, 1.1)
    # Raised locking collar.
    m.disc(417, 39, 50, 13, INK, 1.5, 16)
    m.disc(417, 39, 47, 14, STEEL, 1.5, 16)
    m.band(417, 39, 37, 46, 16, IRON, 24, 0.09, 0.9)
    m.band(417, 39, 43, 49, 17, SILVER, 8, 0.42, 1.1, 0.5)
    m.band(417, 39, 38.5, 43, 17, RED, 8, 0.26, 0.65, 0.5)
    m.band(417, 39, 36.5, 38, 17, HOT, 24, 0.23, 0)
    m.disc(417, 39, 36, 15, INK, 1.4)
    m.disc(417, 39, 33, 16, IRON, 0.9)
    m.band(417, 39, 14, 31, 18, BLUE, 12, 0.04, 0.7)
    m.disc(417, 39, 14, 18, INK, 1.2, 12)
    m.disc(417, 39, 10, 19, RUST, 1, 12)
    m.disc(417, 39, 5, 20, HOT, 0.6, 8)
    m.export("wing_l" if side < 0 else "wing_r")


def carrier() -> None:
    m = Model(380, 224, 0, 9)
    for m.side in (-1, 1):
        m.slab(
            [
                (0, -90),
                (74, -81),
                (119, -66),
                (167, -75),
                (181, -28),
                (156, 32),
                (104, 55),
                (62, 47),
                (27, 108),
                (0, 104),
            ],
            0,
            INK,
            3,
        )
        m.machinery(0, -84, 96, 143, 2)
        m.machinery(88, -60, 70, 102, 2)
        # Vertical channels behind the central plating and beam turret.
        m.slab([(0, 30), (89, -13), (64, 55), (31, 101), (0, 113)], 5, IRON, 2)
        m.slab([(0, 34), (41, 32), (39, 73), (21, 97), (0, 105)], 6, STEEL, 1.4)
        for j in range(5):
            m.box(5, 49 + 6 * j, 39 - 2 * j, 3, 7, IRON)
            m.box(8, 49 + 6 * j, 21, 1, 7.1, HOT, 0)
        m.slab([(58, 8), (76, 12), (67, 51), (26, 99), (25, 83)], 9, BLUE, 1.9)
        m.slab([(65, 22), (69, 23), (60, 52), (31, 84), (34, 69)], 10, RED, 0.8)
        m.slab([(30, 58), (60, 22), (46, 57), (32, 73)], 12, SILVER, 1)
        # Pivot cylinders joining the articulated wings.
        m.slab(
            [(71, -66), (153, -81), (177, -63), (185, -21), (170, 34), (119, 42), (99, 24)],
            7,
            BLUE,
            2,
        )
        m.disc(140, -24, 44, 10, IRON, 1.5, 12)
        m.band(140, -24, 33, 44, 12, STEEL, 24, 0.05, 1)
        m.disc(140, -24, 34, 12, BLUE, 2, 12)
        m.band(140, -24, 27, 30, 13, INK, 12, 0.1)
        m.disc(140, -24, 24, 14, STEEL, 1.3, 12)
        m.disc(140, -24, 17, 15, IRON, 1, 8)
        m.disc(140, -24, 11, 16, BLUE, 1, 8)
        m.box(135, -26, 10, 3, 17, HOT, 0)
        m.slab(
            [(100, -76), (151, -83), (167, -72), (171, -54), (132, -63), (103, -45)],
            15,
            SILVER,
            2.1,
            (-0.045, 0),
        )
        m.slab([(106, -71), (141, -78), (150, -74), (112, -65)], 16, RED, 0.28)
        m.slab(
            [
                (168, -68),
                (180, -50),
                (187, -17),
                (178, 21),
                (153, 37),
                (148, 13),
                (164, -6),
                (174, -31),
            ],
            16,
            SILVER,
            1.6,
            (-0.08, 0),
        )
        m.slab([(165, 1), (183, -22), (177, 15), (160, 27)], 18, BLUE, 0.9)
        for j in range(3):
            m.box(166, j * 4, 7, 1.4, 19, INK, 0)
        m.slab([(97, -32), (127, 7), (148, 14), (150, 41), (118, 53), (76, 25)], 17, STEEL, 2.2)
        m.slab([(89, -18), (121, 13), (140, 18), (143, 35), (121, 44), (92, 22)], 18, IRON, 1.35)
        for j in range(5):
            x, y = 103 + 6 * j, 5 + 3.9 * j
            m.slab([(x, y), (x + 4, y + 1.9), (x + 2, y + 14), (x - 2, y + 12)], 19, SILVER, 0.8)
        m.box(138, 22, 2, 10, 19, HOT, 0)
        # Upper bridge with a recessed strip of lit viewports.
        m.slab([(0, -92), (68, -87), (91, -74), (66, -45), (0, -36)], 11, STEEL, 2.2)
        m.slab([(0, -80), (53, -80), (68, -70), (41, -62), (0, -60)], 12, INK, 1)
        for i in range(9):
            m.box(3 + i * 6, -75, 4, 3, 13, GOLD if i in (1, 7) else HOT, 0.1)
            m.box(3 + i * 6, -71, 3, 1.2, 13, RED, 0)
        m.slab([(0, -90), (56, -85), (58, -79), (0, -81)], 14, SILVER, 1.4)
        m.slab([(0, -70), (42, -66), (62, -59), (47, -46), (0, -50)], 14, BLUE, 2)
        # Face armor, mandibles, slotted flanks.
        m.slab(
            [
                (56, -84),
                (100, -82),
                (119, -51),
                (108, -22),
                (107, 16),
                (85, 65),
                (73, 70),
                (58, 36),
                (44, -37),
            ],
            18,
            IRON,
            2,
        )
        m.slab(
            [(60, -81), (96, -80), (114, -52), (98, -23), (74, -12), (49, -41)],
            21,
            STEEL,
            2,
            (0.035, 0),
        )
        m.slab([(69, -76), (93, -74), (104, -56), (87, -40), (62, -57)], 24, SILVER, 1.6)
        m.slab([(71, -72), (84, -71), (94, -53), (85, -46)], 25, RED, 0.6)
        m.slab(
            [(108, -43), (116, -16), (113, 20), (93, 55), (78, 63), (85, 33), (99, 2)],
            21,
            SILVER,
            1.9,
        )
        m.slab([(101, -20), (104, 1), (90, 27), (84, 49), (69, 43), (83, 6)], 22, INK, 1)
        for i in range(6):
            x, y = 91 - i * 3, -4 + i * 7
            m.slab(
                [(x, y), (x + 9, y - 4), (x + 7, y + 1), (x - 2, y + 4)],
                23,
                HOT if i < 3 else RUST,
                0.3,
            )
        m.slab(
            [(47, -54), (77, -41), (79, -10), (69, 40), (58, 72), (46, 59), (54, 18), (46, -16)],
            24,
            STEEL,
            2,
        )
        m.slab([(52, -39), (61, -29), (70, -9), (62, 29), (52, 52)], 25, SILVER, 1.4)
        m.slab([(57, 42), (69, 23), (60, 61), (52, 54)], 26, RED, 0.5)

    m.disc(0, 0, 64, 25, INK, 2.5, 24)
    m.band(0, 0, 53, 63, 26, STEEL, 32, 0.075, 0.85)
    m.band(0, 0, 57, 64, 27, SILVER, 8, 0.4, 1, 0.5)
    m.band(0, 0, 55, 58, 28, INK, 8, 0.52, 0.5, 0.5)
    m.band(0, 0, 51, 53, 28, HOT, 16, 0.11, 0)
    m.band(0, 0, 46, 50, 29, IRON, 24, 0.13)
    m.disc(0, 0, 46, 26, INK, 1)
    m.band(0, 0, 35, 44, 28, RUST, 24, 0.09, 0.7)
    m.band(0, 0, 29, 43, 29, HOT, 32, 0.38, 0.35)
    m.export("body")


def door(side: int) -> None:
    m = Model(52, 104, 26 * side)
    m.side = side
    m.slab(
        [(0, -48), (18, -46), (38, -32), (49, -11), (49, 11), (38, 32), (18, 46), (0, 48)],
        1,
        BLUE,
        2,
    )
    m.slab(
        [(0, -46), (15, -43), (35, -30), (43, -13), (43, 14), (33, 31), (16, 42), (0, 45)],
        3,
        STEEL,
        1.9,
        (0.03, 0),
    )
    m.slab([(2, -39), (11, -37), (29, -23), (21, -16), (1, -28)], 6, SILVER, 0.95)
    m.slab([(2, 39), (11, 37), (29, 23), (21, 16), (1, 28)], 6, BLUE, 0.95)
    m.slab(
        [
            (0, -24),
            (13, -22),
            (24, -16),
            (39, -21),
            (46, -8),
            (46, 9),
            (38, 21),
            (23, 16),
            (12, 22),
            (0, 24),
        ],
        6,
        IRON,
        1.4,
    )
    m.slab([(0, -16), (11, -13), (22, 0), (10, 14), (0, 17)], 8, RUST, 1.1)
    m.slab([(0, -12), (9, -10), (17, 0), (9, 10), (0, 12)], 10, INK, 0.8)
    m.slab([(0, -5), (6, 0), (0, 5)], 11, HOT, 0.1)
    for y in (-10, 0, 10):
        m.box(24, y - 3, 18, 6, 8, BLUE, 0.7)
        m.box(29, y - 1.5, 10, 3, 9, RED, 0.35)
    m.box(0.5, -41, 1.8, 82, 12, INK, 0)
    m.export("door_l" if side < 0 else "door_r")


def turret() -> None:
    m = Model(72, 72)
    m.disc(0, -3, 30, 0, INK, 2, 12)
    m.band(0, -3, 23, 31, 1, STEEL, 12, 0.08, 1)
    m.disc(0, -3, 24, 2, BLUE, 1.5, 12)
    m.band(0, -3, 17, 23, 3, RUST, 12, 0.1, 0.8)
    for m.side in (-1, 1):
        m.slab([(0, -21), (12, -18), (25, -8), (26, 8), (17, 17), (0, 21)], 4, IRON, 1.6)
        m.slab([(11, -10), (22, -7), (25, 0), (23, 19), (12, 30), (9, 15)], 6, SILVER, 1.3)
        m.box(3, 6, 13, 27, 7, INK, 1)
        m.box(5, 7, 9, 26, 8, STEEL, 1)
        m.box(7, 9, 4, 23, 9, HOT, 0.25)
        m.box(6, 29, 7, 4, 10, GOLD, 0.2)
        m.slab([(0, -21), (12, -15), (17, -3), (14, 16), (4, 20), (0, 18)], 10, RED, 1.2)
        m.box(11, 7, 3, 6, 11, INK, 0.3)
    m.disc(0, -3, 15, 11, INK, 1.3, 12)
    m.disc(0, -3, 11, 12, HOT, 1, 12)
    m.disc(0, -3, 7, 13, GOLD, 0.5)
    m.export("turret")


if __name__ == "__main__":
    for side in (-1, 1):
        wing(side)
        door(side)
    carrier()
    turret()
    fighter()
    for index in range(7):
        interceptor(index).export(f"pilot{index}")
