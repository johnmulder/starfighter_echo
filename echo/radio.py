"""Short transmissions tied to live flights. Only Kit remembers earlier attempts."""

from .dialogue import SCRIPT
from .sim import HZ, SYNC, Game, Track, paired_relays, sustained_relay

type Line = tuple[str, str]
_QUIET = ("KIT", "")
_CALL_TICKS = 3 * HZ


class Radio:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self._heard: set[str] = set()
        self._lines: list[tuple[int, str, Line]] = []
        self._endings: list[tuple[Track, str]] = []
        self._retries: set[Line] = set()
        self._deaths = 0
        self.loss: Line = _QUIET

    def launch(self, game: Game, *, shock: bool = False) -> None:
        self._lines.clear()
        self.loss = _QUIET
        # Only saved tracks survive a relaunch. Identical inputs can end in different ways.
        self._endings = [
            (track, cause)
            for track, cause in self._endings
            if any(track is echo for echo in game.echoes)
        ]
        if shock:
            self._say(game, "shock", SCRIPT["kit_alive"])
        elif game.mission == 2 and paired_relays(game.echoes):
            self._say(game, "middle", SCRIPT["kit_middle"])
        elif len(game.echoes) == 3:
            self._say(game, "formation", SCRIPT["kit_formation"])

    def _say(self, game: Game, event: str, line: Line) -> None:
        if event in self._heard or any(name == event for _, name, _ in self._lines):
            return
        # The core can open on the very tick that a recording runs out. Its
        # tactical call takes precedence regardless of the order of the events.
        if event == "sync":
            self._lines.clear()
        elif self._lines and self._lines[0][1] in ("sync", "shock"):
            return
        start = max(game.tick, self._lines[-1][0]) if self._lines else game.tick
        # Shots can land after their echo fades. If a sync is underway, wait
        # out its half-second window to avoid cutting Kit off mid-word.
        if game.sync and not game.opened and "sync" not in self._heard:
            start = max(start, game.tick + SYNC - game.sync)
        self._lines.append((start + _CALL_TICKS, event, line))

    def message(self, game: Game) -> Line | None:
        if game.outcome != "flying" or not self._lines:
            return None
        end, _, line = self._lines[0]
        return line if end - _CALL_TICKS <= game.tick < end else None

    def step(self, game: Game, *, enabled: bool = True, rewinds: int | None = None) -> None:
        if game.outcome != "flying":
            if game.outcome != "won":
                self._endings.append((game.track, game.outcome))
                if enabled:
                    self.loss = self._loss(game, rewinds)
            return
        if not enabled:
            self._lines.clear()
            return
        # A death or rewind can interrupt a call before it is heard. Leave
        # interrupted and preempted calls eligible on the next flight.
        if self._lines and game.tick >= self._lines[0][0]:
            _, name, _ = self._lines.pop(0)
            self._heard.add(name)
            if name == "beam":
                self._heard.add("fade")
        if game.jammed and game.tick == 4 * HZ:
            self._say(game, "blind", SCRIPT["kit_blind"])
        for event in game.events:
            if event.kind == "unlock":
                self._say(game, "sync", SCRIPT["mara_back" if game.mission == 1 else "kit_opening"])
            elif event.kind == "hunter":
                self._say(game, "mark", SCRIPT["kit_mark"])
            elif event.kind == "mirror":
                self._say(game, "copies", SCRIPT["kit_copies"])
            elif event.kind == "fade":
                echo = game.echoes[event.owner - 1]
                cause = next((why for track, why in self._endings if track is echo), None)
                if cause == "beam" and not game.turret_hp:
                    self._say(game, "beam", SCRIPT["kit_beam"])
                elif cause == "rewind":
                    self._say(game, "fade", SCRIPT["kit_rewound"])
                elif cause in ("beam", "hit", "strike"):
                    self._say(game, "fade", SCRIPT["kit_death"])
                else:
                    self._say(game, "fade", SCRIPT["kit_fade"])

    def _loss(self, game: Game, rewinds: int | None) -> Line:
        if game.outcome == "timeout":
            return _QUIET if game.jammed else SCRIPT["mara_timeout"]
        if rewinds == 0:
            return _QUIET
        if rewinds == 1 and not game.jammed:
            line = SCRIPT["mara_few"]
        elif game.outcome == "rewind":
            if not game.track.volleys:
                line = SCRIPT["kit_unarmed"]
            elif game.opened:
                line = SCRIPT["kit_ready"]
            elif route := sustained_relay(game.track):
                if game.mission == 1 and route[1] == "right":
                    return _QUIET
                if game.mission == 2 and any(sustained_relay(tr) for tr in game.echoes):
                    return _QUIET
                line = SCRIPT["kit_keep"]
            elif game.stats[0].left or game.stats[0].right:
                line = SCRIPT["kit_short"]
            else:
                line = SCRIPT["kit_alone"]
        else:
            self._deaths += 1
            if self._deaths == 1 and not game.mission:
                return SCRIPT["kit_alive"]
            if game.jammed:
                line = SCRIPT["kit_think"]
            elif game.outcome == "beam":
                line = SCRIPT["mara_sweep"]
            elif game.opened:
                line = SCRIPT["mara_lost"]
            else:
                line = SCRIPT["mara_dark"]
            # Mara can only react to this flight. Kit remembers the others.
            if line in self._retries:
                if self._deaths >= 3 and SCRIPT["kit_again"] not in self._retries:
                    line = SCRIPT["kit_again"]
                elif self._deaths >= 5:
                    line = SCRIPT["kit_think"]
        if line in self._retries:
            return _QUIET
        self._retries.add(line)
        return line
