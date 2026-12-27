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
        "Manifest says eighty-six. I counted twice.",
        "Sol took the pencil away before I could start a third time.",
    ),
    (
        "One orange soda",
        "Kit thinks I let him win our radio-silence races.",
        "I could last six minutes. Then I had to know he’d landed.",
    ),
    (
        "Touch-up paint",
        "My engineer is still looking for that tin of orange paint.",
        "I used the last of it on the nose of a very small fighter.",
    ),
    (
        "Open channel",
        "I know how to tell when my brother’s scared.",
        "He starts calling me Captain.",
    ),
    (
        "The back seat",
        "I rode along on Kit’s first circuit. He thought I was there to help.",
        "Truth is, I’d never had the nerve to fly anything that small.",
    ),
    (
        "Roll call",
        "Seventy-four here. Twelve on Kestrel. I made Sol read it back.",
        "We left twelve places set in the galley.",
    ),
)

_AFTER = (
    (
        "I asked for the dawn run again. Sol laughed until she cried.",
        "I want to hear somebody complain about the coffee.",
    ),
    (
        "I borrowed every watt in the cabin for the bow light.",
        "When the radio came back, I spoke first. As usual.",
    ),
    (
        "I saw the stripe before I could make out his number.",
        "Sol came up with a fresh tin. We sat on the deck for a while.",
    ),
    (
        "He said nine before I could ask. I folded the mic away.",
        "Sol held us steady until I could take the helm again.",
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
            "Kit told me later why his hands shook."
            if progress.rescue == "burn"
            else "I can still feel the tremor in Kit’s hands.",
            "Twelve bowls came back clean. I counted those too.",
        )
    elif mission == 4:
        ending = progress.endings[-1]
        if ending == "burn":
            first = "I asked him to tell me about one flight. We’ve got time."
        else:
            losses, _, answered = progress.memories.get(
                ending, [progress.deaths, progress.rewinds, int(progress.answered)]
            )
            if answered and losses < 4:
                first = "I remember asking him now. Nine. He was so little."
            elif losses:
                first = "I felt him die. I asked him to sit with me until it passed."
            else:
                first = "I remember both sides of the radio call now."
        after = (first, "I put his name down for the window seat on my first run.")
    else:
        after = _AFTER[mission]
    return Entry(title, (*opening, *after), True)
