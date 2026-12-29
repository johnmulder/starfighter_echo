"""Render the desktop icon from the interceptor model."""

import math
import random

import models
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def icon() -> Image.Image:
    ship = models.interceptor(4, scale=20).render()
    scale, angle, cx, cy = 11.32, math.radians(26), 539, 486
    sn, cs = math.sin(angle), math.cos(angle)
    y, x = np.mgrid[-512:512, -512:512].astype(np.float32)
    # A continuous corner radius leaves a little space for the dock shadow.
    qx = np.maximum(abs(x) - 210, 0)
    qy = np.maximum(abs(y) - 210, 0)
    edge = 217 - (qx**2.42 + qy**2.42) ** (1 / 2.42)
    mask = Image.fromarray((np.clip(edge + 0.5, 0, 1) * 255).astype("uint8"))

    # World-space coordinates aligned with the ship's nozzles.
    u = ((x + 512 - cx) * cs + (y + 512 - cy) * sn) / scale
    v = (-(x + 512 - cx) * sn + (y + 512 - cy) * cs) / scale
    base = np.zeros((1024, 1024, 3), np.float32)
    base[:] = (3, 9, 24)

    def add(
        values: np.ndarray[tuple[int, int], np.dtype[np.float32]], color: tuple[int, int, int]
    ) -> None:
        base[:] += values[:, :, None] * np.asarray(color, dtype=np.float32)

    add(np.exp(-((x + 250) ** 2 + (y + 310) ** 2) / 145000), (13, 41, 79))
    add(np.exp(-((x - 170) ** 2 + (y - 410) ** 2) / 81000), (22, 46, 71))
    add(np.exp(-abs(edge) / 3) * (1 - y / 512), (24, 38, 49))
    add(np.exp(-((u + 24) ** 2 + (v + 19) ** 2) / 14), (215, 80, 5))
    add(np.exp(-((u + 24) ** 2 + (v + 19) ** 2) / 100), (135, 24, 3))
    add(np.exp(-abs(v + 19) * 6) * np.exp(-abs(u + 24) * 0.062), (255, 89, 27))
    add(np.exp(-abs(v + 19) * 1.2 - abs(u + 24) * 0.8), (255, 255, 240))

    for side in (1, -1):
        plume = np.abs(u - 9.78 * side)
        fade = np.exp(-np.maximum(24 - v, 0))
        add(np.exp(-plume * 0.12) * fade, (2, 76, 178))
        add(np.exp(-plume * 0.65) * fade, (8, 177, 244))
        add(np.exp(-(plume**4) * (0.032 + 0.01 * np.maximum(v - 25, 0))) * fade, (194, 231, 255))
        add(np.exp(-abs(u - side * 28.5) * 2) * fade, (69, 142, 202))

    art = Image.fromarray(np.clip(base, 0, 255).astype("uint8"))
    stars = ImageDraw.Draw(art, "RGBA")
    rng = random.Random(17)
    for i in range(170):
        a, b = rng.randint(90, 930), rng.randint(90, 930)
        length = rng.randrange(2, 18)
        stars.line(
            (a, b, a + sn * length, b - cs * length),
            (210, 235, 255, rng.randrange(20, 163)),
            1 + i % 2,
        )

    ship = ship.resize((round(scale * 68),) * 2, Image.Resampling.LANCZOS)
    ship = ship.rotate(-26, Image.Resampling.BICUBIC, expand=True)
    at = cx - ship.width // 2, cy - ship.height // 2
    art.paste(ship, at, ship)
    art.putalpha(mask)
    shadow = Image.new("RGBA", mask.size)
    shadow.paste((0, 0, 0, 117), (0, 13, 1024, 1037), mask.filter(ImageFilter.GaussianBlur(12)))
    return Image.alpha_composite(shadow, art)


if __name__ == "__main__":
    artwork = icon()
    artwork.save(models.ASSETS / "icon.icns")
    artwork.resize((256, 256)).save(models.ASSETS / "icon.png")
