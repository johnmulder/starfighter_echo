"""Marigold’s captain writes about events she has actually lived through."""

from typing import NamedTuple

from .campaign import Progress
from .convoy import CONVOY


class Entry(NamedTuple):
    title: str
    lines: tuple[str, ...]
    complete: bool


_OPENING = (
    (
        "The dawn run",
        "Manifest says eighty-six. I make it eighty-six.",
        "Sol’s put a second pencil by my elbow. I broke the first.",
    ),
    (
        "One orange soda",
        "Kit thinks I let him win those races.",
        "Six minutes was my limit. Then I had to know he’d landed.",
    ),
    (
        "Touch-up paint",
        "Sol’s looking for the orange paint we use on the lifeboats.",
        "I may owe the company a tin.",
    ),
    (
        "Open channel",
        "I know how to tell when my brother’s scared.",
        "He starts calling me Captain.",
    ),
    (
        "The back seat",
        "Kit asked me up for one last circuit before his solo.",
        "I sat on my hands so he wouldn’t see them shake.",
    ),
    (
        "Roll call",
        "Seventy-four here. Twelve on Kestrel. I made Sol read it back.",
        "The cook’s laid out all eighty-six bowls anyway.",
    ),
)

_AFTER = (
    (
        "I asked for the dawn run again. Four in the morning.",
        "I want to hear somebody complain about the coffee.",
    ),
    (
        "We ran the bow lamp off the cabin lights.",
        "I spoke first. There’s a cold one waiting for him in the galley.",
    ),
    (
        "I saw the stripe before I could make out his number.",
        "I told Sol where the paint went. She brought me another tin.",
    ),
    (
        "He said nine. I had the question right there on my tongue.",
        "Sol took the helm. Didn’t ask me why. Bless her.",
    ),
)


def entry(mission: int, progress: Progress) -> Entry:
    """Anchor the rescue to its saved ending even if Last Light is played again."""
    title, *opening = _OPENING[mission]
    complete = progress.cleared > mission
    if mission == 3:
        complete = progress.answered
    if mission == CONVOY:
        complete = bool(progress.rescue)
    if not complete:
        return Entry(title, tuple(opening), False)

    if mission == CONVOY:
        after = (
            "Kit told me when the shaking started. After the count."
            if progress.rescue == "burn"
            else "I can still feel the tremor in Kit’s hands.",
            "Eighty-six bowls came back clean. I counted those too.",
        )
    elif mission == 4:
        ending = progress.endings[-1]
        if ending == "burn":
            first = "He sat down to tell me about one flight. Our coffee went cold."
        else:
            losses, _, answered = progress.memories.get(
                ending, [progress.deaths, progress.rewinds, int(progress.answered)]
            )
            if answered and losses < 4:
                first = "I remember asking him. Nine. He had to stand on a crate."
            elif losses:
                first = "I felt him die. I held his wrist until I could feel his pulse."
            else:
                first = "I heard my own voice on his radio. He knew I was scared."
        after = (first, "He slept the whole way. Never once looked out the window.")
    else:
        after = _AFTER[mission]
    return Entry(title, (*opening, *after), True)
