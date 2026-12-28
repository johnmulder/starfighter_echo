"""Hand-directed poses and speech-synchronized cels aboard Marigold and Echo."""

from functools import lru_cache
from math import sin

import pygame as pg

from .graphics import ASSETS, Canvas, px
from .sound import speech_level

REST, PARTED, OPEN, BLINK, SMILE, WORRIED = range(6)


@lru_cache(maxsize=4)
def _sheet(person: str) -> pg.Surface:
    name = "kit-flight" if person == "PILOT" else f"{person.lower()}-dawn"
    return pg.image.load(ASSETS / "story" / f"{name}.png").convert_alpha()


@lru_cache(maxsize=48)
def _frame(person: str, pose: int, size: int) -> pg.Surface:
    sheet = _sheet(person)
    cell = sheet.width // 3
    rect = (pose % 3 * cell, pose // 3 * cell, cell, cell)
    return pg.transform.smoothscale(sheet.subsurface(rect), px(size, size))


def expression(sample: pg.mixer.Sound | None, t: float, rest: int, reduced: bool) -> int:
    """Resolve from scene time so seeks, silence, and muted voices stay in sync."""
    if reduced or rest == BLINK:
        return rest
    if sample and t < sample.get_length():
        # Hold each cel for a film frame pair. Avoid chatter during a soft breath.
        level = speech_level(sample, int(t * 12) / 12 + 0.04)
        if level >= 2:
            return OPEN if level >= 4 else PARTED
        if t < 0.2 or t + 0.24 < sample.get_length():
            return REST
    return rest


def actor(
    c: Canvas,
    person: str,
    x: float,
    y: float,
    size: int,
    t: float,
    *,
    rest: int = REST,
    sample: pg.mixer.Sound | None = None,
    reduced: bool = False,
) -> None:
    """Block a portrait by its top center, independently of the camera."""
    pose = expression(sample, t, rest, reduced)
    if not reduced:
        # A listener can blink over a word. A speaker blinks between syllables.
        phase = {"MARA": 1.72, "SOL": 1.04, "KIT": 2.18, "PILOT": 2.18}[person]
        if pose in (REST, SMILE) and (t - phase) % 4.1 < 0.12:
            pose = BLINK
        y += 1.5 * sin(2.47 * t + phase)
    c.img(_frame(person, pose, size), x, y + size / 2)
